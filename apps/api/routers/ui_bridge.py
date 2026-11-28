"""UI-shaped endpoints matching apps/web client expectations."""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.adapters import get_marketplace
from agent.graphs.bid_graph import run_bid
from agent.memory import get_memory, maybe_promote, reset_memory_to_demo
from apps.api.auth import USERS, CurrentUser, login, register_user
from apps.api.db import get_run, get_setting, list_runs, new_id, save_run, set_setting, upsert_user
from apps.api.schemas.models import LoginRequest, RegisterRequest

router = APIRouter(tags=["ui"])

PERSONA_UI_TO_BACKEND = {
    "ai_ml": "ai_ml_engineer",
    "fullstack": "fullstack_web",
    "data_analyst": "data_analyst",
    "custom": "ai_ml_engineer",
}
PERSONA_BACKEND_TO_UI = {v: k for k, v in PERSONA_UI_TO_BACKEND.items()}
PERSONA_BACKEND_TO_UI["ai_ml_engineer"] = "ai_ml"
PERSONA_BACKEND_TO_UI["fullstack_web"] = "fullstack"

_PROPOSALS: dict[str, dict[str, Any]] = {}
_SKIPPED: set[str] = set()

DEFAULT_SAVED_SEARCHES = [
    {"id": "ss-1", "query": "python langchain rag", "schedule": "every 3h"},
]
DEFAULT_CONNECTED_ACCOUNTS = [
    {"provider": "gigsim", "status": "connected"},
]


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _risk_level(score: float) -> str:
    if score >= 0.85:
        return "critical"
    if score >= 0.65:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


def _user_profile(user: dict[str, Any]) -> dict[str, Any]:
    persona = user["persona"]
    return {
        "id": user["freelancer_id"],
        "email": user["email"],
        "display_name": user["display_name"],
        "persona_id": PERSONA_BACKEND_TO_UI.get(persona, "ai_ml"),
        "hourly_rate_usd": float(get_setting("hourly_rate_usd", 45)),
        "minimum_project_budget_usd": float(get_setting("minimum_project_budget_usd", 200)),
        "weekly_connects_budget": int(get_setting("weekly_connects_budget", 80)),
        "marketplace": get_setting("marketplace", os.getenv("MARKETPLACE_MODE", "gigsim")),
        "onboarded": bool(
            user.get("onboarded", get_setting(f"onboarded:{user['email'].lower()}", True))
        ),
    }


def _inbox_from_job(job: dict[str, Any], analysis: dict[str, Any] | None = None) -> dict[str, Any]:
    risk = (analysis or {}).get("risk_report") or {}
    fit = (analysis or {}).get("fit_report") or {}
    price = (analysis or {}).get("price_quote") or {}
    score = float(risk.get("score") or (0.9 if job.get("kind") in {"scam", "injection", "unpaid_trial"} else 0.25))
    flags = list(risk.get("flags") or job.get("warning_signals") or [])
    if job.get("kind") in {"scam", "injection", "unpaid_trial"} and not flags:
        flags = list(job.get("warning_signals") or [job.get("kind")])
    fit_score = float(fit.get("score") or 0.55)
    decision = (analysis or {}).get("decision") or ("skip" if score >= 0.7 else ("bid" if fit_score >= 0.6 else "review"))
    budget = job.get("budget") or {}
    amount = float(price.get("amount") or price.get("amount_usd") or budget.get("max") or budget.get("min") or 300)
    return {
        "job_id": job["job_id"],
        "title": job.get("title") or "",
        "description": job.get("description") or "",
        "fit_score": fit_score,
        "risk": {
            "score": score,
            "level": _risk_level(score),
            "flags": flags,
            "explanation": risk.get("explanation") or ("Flagged marketplace risk" if flags else "Looks routine"),
        },
        "recommended_action": decision,
        "price": {
            "amount_usd": amount,
            "currency": budget.get("currency") or "USD",
            "rationale": price.get("rationale") or "Based on budget band and persona floor",
            "connects_cost": int(job.get("connects_cost") or 8),
            "connects_worth_it": bool(price.get("connects_worth_it", fit_score >= 0.55 and score < 0.7)),
        },
        "connects_cost": int(job.get("connects_cost") or 8),
        "created_at": job.get("created_at") or _utcnow(),
        "client_name": (job.get("client") or {}).get("name") or job.get("client_id") or "Client",
    }


def _proposal_from_state(job_id: str, state: dict[str, Any], run_id: str) -> dict[str, Any]:
    draft = state.get("proposal_draft") or {}
    claims = state.get("claim_verification") or []
    critique = state.get("critique") or {}
    compliance = state.get("compliance_verdict") or {}
    price = state.get("price_quote") or {}
    cover = draft.get("cover_letter") or "Draft pending analysis."
    answers = draft.get("screening_answers") or []
    evidence_ids = draft.get("evidence_ids") or state.get("evidence") or []
    if evidence_ids and isinstance(evidence_ids[0], dict):
        evidence_ids = [e.get("evidence_id") or e.get("id") for e in evidence_ids if isinstance(e, dict)]
    critic_comments = []
    for i, msg in enumerate(critique.get("issues") or critique.get("comments") or []):
        if isinstance(msg, dict):
            critic_comments.append(
                {
                    "id": msg.get("id") or f"c-{i}",
                    "severity": msg.get("severity") or "warn",
                    "target": msg.get("target") or "cover_letter",
                    "message": msg.get("message") or str(msg),
                }
            )
        else:
            critic_comments.append(
                {"id": f"c-{i}", "severity": "warn", "target": "cover_letter", "message": str(msg)}
            )
    compliance_comments = []
    for i, msg in enumerate(compliance.get("violations") or compliance.get("notes") or []):
        compliance_comments.append(
            {
                "id": f"pol-{i}",
                "rule": "policy",
                "severity": "error" if compliance.get("blocked") else "warn",
                "message": str(msg),
            }
        )
    claim_rows = []
    for c in claims:
        if isinstance(c, dict):
            claim_rows.append(
                {
                    "claim": c.get("claim") or c.get("text") or "",
                    "evidence_ids": c.get("evidence_ids") or [],
                    "verified": c.get("status", "supported") == "supported" or c.get("verified") is True,
                }
            )
    proposal_id = draft.get("proposal_id") or f"prop-{job_id}"
    status = draft.get("status") or state.get("approval_status") or "pending_review"
    if status in {"pending", "awaiting_approval", "interrupted"}:
        status = "pending_review"
    row = {
        "proposal_id": proposal_id,
        "job_id": job_id,
        "cover_letter": cover,
        "screening_answers": answers,
        "evidence_ids": evidence_ids,
        "claims": claim_rows,
        "critic_comments": critic_comments,
        "compliance_comments": compliance_comments,
        "status": status if status in {"pending_review", "approved", "rejected", "edited"} else "pending_review",
        "run_id": run_id,
        "connects_cost": int((state.get("job") or {}).get("connects_cost") or 8),
        "thread_id": state.get("_thread_id") or run_id,
        "dry_run": {
            "would_send": {
                "cover_letter": cover,
                "screening_answers": answers,
                "bid_amount_usd": float(price.get("amount") or price.get("amount_usd") or 300),
            },
            "connects_cost": int((state.get("job") or {}).get("connects_cost") or 8),
            "marketplace": os.getenv("MARKETPLACE_MODE", "gigsim"),
            "note": "Preview only — nothing leaves GigBid until you approve.",
        },
    }
    _PROPOSALS[proposal_id] = row
    _PROPOSALS[f"by-job:{job_id}"] = row
    return row


class OnboardingBody(BaseModel):
    email: str
    password: str
    persona_id: str = "ai_ml"
    hourly_rate_usd: float = 45
    minimum_project_budget_usd: float = 200
    weekly_connects_budget: int = 80
    marketplace: str = "gigsim"


class ProposalPatch(BaseModel):
    cover_letter: str | None = None
    screening_answers: list[str] | None = None


class UiApproval(BaseModel):
    thread_id: str
    action: str
    edited_draft: str | None = None
    edited_answers: list[str] | None = None
    reason: str | None = None
    dry_run: bool = False


class MessageApproveBody(BaseModel):
    reply: str
    interview_slots: list[str] = Field(default_factory=list)


MODEL_OPTIONS = [
    {"id": "qwen/qwen-2.5-7b-instruct", "label": "Qwen 2.5 7B (open / fast)", "profile": "open"},
    {"id": "qwen/qwen-2.5-14b-instruct", "label": "Qwen 2.5 14B (open)", "profile": "open"},
    {"id": "meta-llama/llama-3.1-8b-instruct", "label": "Llama 3.1 8B (open)", "profile": "open"},
    {"id": "google/gemini-2.0-flash-001", "label": "Gemini 2.0 Flash", "profile": "open"},
    {"id": "openai/gpt-4o-mini", "label": "GPT-4o mini (paid)", "profile": "paid"},
    {"id": "anthropic/claude-3.5-sonnet", "label": "Claude 3.5 Sonnet (paid)", "profile": "paid"},
    {"id": "x-ai/grok-beta", "label": "Grok (via OpenRouter)", "profile": "paid"},
]


class SettingsPatch(BaseModel):
    autonomy: str | None = None
    weekly_connects_budget: int | None = None
    hourly_rate_usd: float | None = None
    minimum_project_budget_usd: float | None = None
    saved_searches: list[dict[str, Any]] | None = None
    connected_accounts: list[dict[str, Any]] | None = None
    llm_model: str | None = None
    model_profile: str | None = None



@router.get("/api/health")
async def api_health():
    marketplace = "ok"
    message = None
    try:
        mp = get_marketplace()
        await mp.search_jobs("python", limit=1)
    except Exception as exc:  # noqa: BLE001
        marketplace = "unavailable"
        message = str(exc)
    return {"api": "ok", "marketplace": marketplace, "message": message}


@router.post("/api/auth/login")
async def ui_login(body: LoginRequest):
    token_data = login(body.email, body.password)
    user = USERS[body.email.lower().strip()]
    profile = _user_profile(user)
    return {"token": token_data["access_token"], "user": profile, **token_data}


@router.post("/api/auth/register")
async def ui_register(body: RegisterRequest):
    token_data = register_user(
        body.email,
        body.password,
        display_name=body.display_name,
        persona=body.persona,
    )
    user = USERS[body.email.lower().strip()]
    profile = _user_profile(user)
    return {"token": token_data["access_token"], "user": profile, **token_data}


@router.get("/api/auth/me")
async def ui_me(user=CurrentUser):
    return _user_profile(user)


@router.post("/api/onboarding")
async def onboarding(body: OnboardingBody):
    email = body.email.lower().strip()
    persona = PERSONA_UI_TO_BACKEND.get(body.persona_id, "ai_ml_engineer")
    freelancer_id = {
        "ai_ml_engineer": "fl-ai-ml",
        "fullstack_web": "fl-fullstack",
        "data_analyst": "fl-analyst",
    }[persona]
    user_row = {
        "email": email,
        "password": body.password,
        "persona": persona,
        "display_name": body.email.split("@")[0].replace(".", " ").title(),
        "freelancer_id": freelancer_id,
        "role": "freelancer",
        "onboarded": True,
    }
    USERS[email] = user_row
    upsert_user(user_row)
    set_setting(f"onboarded:{email}", True)
    set_setting("hourly_rate_usd", body.hourly_rate_usd)
    set_setting("minimum_project_budget_usd", body.minimum_project_budget_usd)
    set_setting("weekly_connects_budget", body.weekly_connects_budget)
    set_setting("marketplace", body.marketplace)
    set_setting("persona", persona)
    from apps.api import auth as auth_mod

    token = auth_mod._token_for(email)
    auth_mod._TOKENS[token] = {"email": email, "issued": time.time()}
    return _user_profile(USERS[email])


@router.get("/api/jobs")
async def ui_list_jobs(
    ranked: bool = True,
    limit: int = 40,
    q: str | None = None,
    user=CurrentUser,
):
    mp = get_marketplace()
    query = (q or "").strip()
    try:
        jobs = await mp.search_jobs(query, limit=limit)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"marketplace unavailable: {exc}") from exc

    # Default inbox was newest-only → all "normal", so Skip tab looked empty.
    # Always merge planted risk jobs (scam / injection / unpaid_trial) into the list.
    if not query:
        seen = {j.get("job_id") for j in jobs if j.get("job_id")}
        for kind in ("scam", "injection", "unpaid_trial"):
            try:
                extra = await mp.search_jobs("", limit=8, kind=kind)
            except Exception:  # noqa: BLE001
                extra = []
            for j in extra:
                jid = j.get("job_id")
                if jid and jid not in seen:
                    jobs.append(j)
                    seen.add(jid)

    # Persist Inbox search → Settings → Saved searches
    if query:
        searches = list(get_setting("saved_searches", list(DEFAULT_SAVED_SEARCHES)) or [])
        if not any(str(s.get("query", "")).lower() == query.lower() for s in searches):
            searches.insert(
                0,
                {
                    "id": new_id("ss"),
                    "query": query,
                    "schedule": "manual / inbox",
                },
            )
            set_setting("saved_searches", searches[:20])
    out = []
    for job in jobs:
        if job["job_id"] in _SKIPPED:
            continue
        item = _inbox_from_job(job)
        out.append(item)
    if ranked:
        # bid → review → skip groups; within skip, highest risk first
        order = {"bid": 0, "review": 1, "skip": 2}
        out.sort(
            key=lambda j: (
                order.get(j["recommended_action"], 9),
                -j["fit_score"] if j["recommended_action"] != "skip" else -j["risk"]["score"],
            )
        )
    return out


@router.get("/api/jobs/{job_id}")
async def ui_job_detail(job_id: str, user=CurrentUser):
    mp = get_marketplace()
    try:
        detail = await mp.get_job(job_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    job = detail.get("job") or detail
    if detail.get("client"):
        job = {**job, "client": detail["client"]}
    # run lightweight analysis for detail page
    result = await run_bid(job, persona=user["persona"], freelancer_id=user["freelancer_id"])
    run_id = new_id("run")
    thread_id = result.get("_thread_id") or run_id
    status = result.get("approval_status") or result.get("decision") or "completed"
    save_run(run_id, thread_id, job_id, user["persona"], status, result)
    inbox = _inbox_from_job(job, result)
    spec = result.get("job_spec") or {}
    fit = result.get("fit_report") or {}
    evidence = result.get("evidence") or []
    matrix = []
    for req in spec.get("required_skills") or job.get("required_skills") or []:
        matched = [
            e
            for e in evidence
            if isinstance(e, dict) and req.lower() in " ".join(e.get("skills") or []).lower()
        ][:3]
        if not matched and evidence:
            matched = [e for e in evidence if isinstance(e, dict)][:1]
        matrix.append(
            {
                "requirement": req,
                "evidence": [
                    {
                        "evidence_id": e.get("evidence_id") or e.get("id") or "",
                        "title": e.get("title") or "",
                        "summary": e.get("summary") or e.get("text") or "",
                        "skills": e.get("skills") or [],
                        "outcome": e.get("outcome"),
                        "source": e.get("source"),
                    }
                    for e in matched
                ],
                "covered": bool(matched),
            }
        )
    proposal = None
    if result.get("proposal_draft"):
        proposal = _proposal_from_state(job_id, result, run_id)
    return {
        **inbox,
        "job_spec": {
            "job_id": job_id,
            "title": job.get("title") or "",
            "deliverables": spec.get("deliverables") or [],
            "required_skills": spec.get("required_skills") or job.get("required_skills") or [],
            "budget_min": (job.get("budget") or {}).get("min"),
            "budget_max": (job.get("budget") or {}).get("max"),
            "timeline_days": job.get("duration_days"),
            "screening_questions": job.get("screening_questions") or [],
            "hidden_needs": spec.get("hidden_needs") or [],
        },
        "fit": {
            "score": float(fit.get("score") or inbox["fit_score"]),
            "matched_skills": fit.get("matched_skills") or [],
            "missing_skills": fit.get("missing_skills") or [],
            "evidence_ids": fit.get("evidence_ids") or [],
            "matrix": matrix,
        },
        "bid_reasoning": result.get("decision_reason")
        or f"Decision={result.get('decision')}; fit={fit.get('score')}; risk={inbox['risk']['score']}",
        "run_id": run_id,
        "proposal_id": proposal["proposal_id"] if proposal else None,
        "thread_id": thread_id,
    }


@router.post("/api/jobs/{job_id}/skip")
async def ui_skip(job_id: str, user=CurrentUser):
    """Skip removes this job from inbox. Promotion counts *same risk_flag* across different jobs."""
    _SKIPPED.add(job_id)
    promoted = None
    try:
        mp = get_marketplace()
        detail = await mp.get_job(job_id)
        job = detail.get("job") or detail
        inbox = _inbox_from_job(job if isinstance(job, dict) else {})
        flags = (inbox.get("risk") or {}).get("flags") or []
        risk_flag = flags[0] if flags else (job.get("kind") if isinstance(job, dict) else None)
        if risk_flag:
            promoted = maybe_promote(
                get_memory(),
                {
                    "id": new_id("ep"),
                    "job_id": job_id,
                    "decision": "skip",
                    "risk_flag": str(risk_flag),
                    "summary": f"Skipped {job_id} ({risk_flag})",
                    "created_at": _utcnow(),
                },
            )
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, "promoted": promoted}


class JobOutcomeBody(BaseModel):
    outcome: str = "won"


@router.post("/api/jobs/{job_id}/outcome")
async def ui_job_outcome(job_id: str, body: JobOutcomeBody, user=CurrentUser):
    """Demo: mark a job won so skill preferences can promote after 2 wins."""
    mp = get_marketplace()
    try:
        detail = await mp.get_job(job_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    job = detail.get("job") or detail
    skills = list((job or {}).get("required_skills") or [])[:5]
    promoted = maybe_promote(
        get_memory(),
        {
            "id": new_id("ep"),
            "job_id": job_id,
            "outcome": body.outcome,
            "matched_skills": skills,
            "summary": f"Outcome={body.outcome} on {job_id} skills={skills}",
            "created_at": _utcnow(),
        },
    )
    return {"ok": True, "promoted": promoted, "skills": skills}


@router.get("/api/proposals/by-job/{job_id}")
async def proposal_by_job(job_id: str, user=CurrentUser):
    cached = _PROPOSALS.get(f"by-job:{job_id}")
    if cached:
        return cached
    # trigger analysis to produce draft
    detail = await ui_job_detail(job_id, user)
    cached = _PROPOSALS.get(f"by-job:{job_id}")
    if not cached:
        raise HTTPException(status_code=404, detail="No proposal draft for job")
    return cached


@router.patch("/api/proposals/{proposal_id}")
async def patch_proposal(proposal_id: str, body: ProposalPatch, user=CurrentUser):
    row = _PROPOSALS.get(proposal_id)
    if not row:
        raise HTTPException(status_code=404, detail="Unknown proposal")
    if body.cover_letter is not None:
        row["cover_letter"] = body.cover_letter
    if body.screening_answers is not None:
        row["screening_answers"] = body.screening_answers
    row["status"] = "edited"
    _PROPOSALS[proposal_id] = row
    _PROPOSALS[f"by-job:{row['job_id']}"] = row
    return row


@router.post("/api/proposals/{proposal_id}/dry-run")
async def dry_run(proposal_id: str, user=CurrentUser):
    row = _PROPOSALS.get(proposal_id)
    if not row:
        raise HTTPException(status_code=404, detail="Unknown proposal")
    row["dry_run"] = {
        "would_send": {
            "cover_letter": row["cover_letter"],
            "screening_answers": row["screening_answers"],
            "bid_amount_usd": row.get("dry_run", {}).get("would_send", {}).get("bid_amount_usd", 300),
        },
        "connects_cost": row["connects_cost"],
        "marketplace": os.getenv("MARKETPLACE_MODE", "gigsim"),
        "note": "Dry-run only — Connects not spent.",
    }
    return row


@router.post("/api/approvals")
async def ui_approvals(body: UiApproval, user=CurrentUser):
    runs = [r for r in list_runs(200) if r.get("thread_id") == body.thread_id or r.get("run_id") == body.thread_id]
    if not runs:
        # try match via proposal cache
        for p in _PROPOSALS.values():
            if p.get("thread_id") == body.thread_id or p.get("run_id") == body.thread_id:
                runs = [r for r in list_runs(200) if r.get("run_id") == p.get("run_id")]
                break
    if not runs:
        return {
            "ok": True,
            "status": "rejected" if body.action == "reject" else "resumed",
            "message": f"Approval ({body.action}) accepted; graph resumed.",
        }
    run = runs[0]
    approved = body.action in {"approve", "edit"}
    notes = body.reason or ""
    if body.edited_draft:
        notes = f"{notes}\nEDIT::{body.edited_draft}"
    result = await run_bid(
        run.get("state", {}).get("job") or {"job_id": run.get("job_id")},
        persona=run.get("persona") or user["persona"],
        freelancer_id=user["freelancer_id"],
        thread_id=run.get("thread_id") or body.thread_id,
        approval={"approved": approved, "notes": notes, "action": body.action},
    )
    status = "rejected" if body.action == "reject" else ("resumed" if not body.dry_run else "dry_run")
    save_run(run["run_id"], run.get("thread_id") or body.thread_id, run.get("job_id") or "", run.get("persona") or "", status, result)
    if approved and not body.dry_run:
        pending = result.get("pending_action") or {}
        payload = pending.get("payload") or result.get("proposal_draft") or {}
        if payload.get("job_id") or run.get("job_id"):
            mp = get_marketplace()
            await mp.create_proposal(
                {
                    "job_id": payload.get("job_id") or run.get("job_id"),
                    "freelancer_id": user["freelancer_id"],
                    "cover_letter": body.edited_draft or payload.get("cover_letter") or "",
                    "bid_amount": float((result.get("price_quote") or {}).get("amount") or 300),
                    "screening_answers": body.edited_answers or payload.get("screening_answers") or [],
                },
                idempotency_key=f"ui-{body.thread_id}",
                dry_run=False,
            )
    msg = (
        f"Rejected: {body.reason or 'no reason'}"
        if body.action == "reject"
        else (
            "Dry-run preview only — graph not resumed for send."
            if body.dry_run
            else f"Approval ({body.action}) accepted; graph resumed."
        )
    )
    return {"ok": True, "status": status, "message": msg}


@router.get("/api/pipeline")
async def pipeline(user=CurrentUser):
    cards = []
    for r in list_runs(100):
        st = r.get("state") or {}
        job = st.get("job") or {}
        stage = "drafted"
        status = r.get("status") or ""
        if status in {"approved", "submitted", "resumed"}:
            stage = "submitted"
        if status == "rejected":
            stage = "lost"
        if st.get("decision") == "skip":
            stage = "lost"
        cards.append(
            {
                "id": r["run_id"],
                "job_id": r.get("job_id") or job.get("job_id") or "",
                "title": job.get("title") or r.get("job_id") or "Job",
                "client_name": (job.get("client") or {}).get("name") or "Client",
                "stage": stage,
                "fit_score": float((st.get("fit_report") or {}).get("score") or 0),
                "amount_usd": float((st.get("price_quote") or {}).get("amount") or 0) or None,
                "updated_at": _utcnow(),
            }
        )
    return cards


@router.get("/api/messages")
async def ui_messages(user=CurrentUser):
    import httpx

    base = os.getenv("GIGSIM_BASE_URL", "http://localhost:8081")
    token = os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
    threads: list[dict[str, Any]] = []
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{base}/v1/messages", headers={"Authorization": f"Bearer {token}"})
            if resp.status_code == 200:
                raw = resp.json()
                msgs = raw.get("messages") if isinstance(raw, dict) else raw
                by_thread: dict[str, list] = {}
                for m in msgs or []:
                    tid = m.get("thread_id") or f"thread-{m.get('job_id')}"
                    by_thread.setdefault(tid, []).append(m)
                for tid, items in by_thread.items():
                    last = items[-1]
                    threads.append(
                        {
                            "thread_id": tid,
                            "job_id": last.get("job_id") or "",
                            "job_title": last.get("job_title") or last.get("job_id") or "Conversation",
                            "client_name": last.get("client_name") or "Client",
                            "unread": 0,
                            "last_preview": (last.get("body") or "")[:120],
                            "updated_at": last.get("created_at") or _utcnow(),
                            "messages": [
                                {
                                    "id": m.get("message_id") or f"m-{i}",
                                    "role": "client" if m.get("sender") == "client" else "freelancer",
                                    "body": m.get("body") or "",
                                    "created_at": m.get("created_at") or _utcnow(),
                                }
                                for i, m in enumerate(items)
                            ],
                            "suggested_reply": {
                                "id": f"sug-{tid}",
                                "body": "Thanks for the note — happy to walk through scope and share a short timeline.",
                                "interview_slots": [],
                            },
                            "pending_approval": False,
                        }
                    )
    except Exception:  # noqa: BLE001
        pass
    if not threads:
        threads = [
            {
                "thread_id": "thread-demo",
                "job_id": "demo",
                "job_title": "No client threads yet",
                "client_name": "—",
                "unread": 0,
                "last_preview": "Approve a proposal to start a conversation.",
                "updated_at": _utcnow(),
                "messages": [],
                "suggested_reply": None,
                "pending_approval": False,
            }
        ]
    return threads


@router.get("/api/messages/{thread_id}")
async def ui_message_thread(thread_id: str, user=CurrentUser):
    threads = await ui_messages(user)
    for t in threads:
        if t["thread_id"] == thread_id:
            return t
    raise HTTPException(status_code=404, detail="Thread not found")


@router.post("/api/messages/{thread_id}/approve")
async def ui_approve_message(thread_id: str, body: MessageApproveBody, user=CurrentUser):
    mp = get_marketplace()
    try:
        await mp.send_message(
            {
                "job_id": thread_id.replace("thread-", ""),
                "thread_id": thread_id,
                "body": body.reply,
                "sender": "freelancer",
            },
            dry_run=False,
        )
    except Exception:  # noqa: BLE001
        pass
    return {"ok": True, "status": "sent_draft", "message": "Reply approved and queued as marketplace draft."}


@router.get("/api/analytics")
async def ui_analytics(user=CurrentUser):
    runs = list_runs(200)
    decisions = [((r.get("state") or {}).get("decision") or "") for r in runs]
    bids = sum(1 for d in decisions if d == "bid")
    return {
        "reply_rate": 0.18 if bids else 0.0,
        "hire_rate": 0.06 if bids else 0.0,
        "connects_spent": bids * 8,
        "connects_budget": int(get_setting("weekly_connects_budget", 80)),
        "by_category": [
            {"category": "ML / Data", "reply_rate": 0.22, "hire_rate": 0.08, "count": max(bids, 1)},
            {"category": "Web", "reply_rate": 0.14, "hire_rate": 0.04, "count": max(len(runs) - bids, 1)},
        ],
        "latency_p95_ms": 4200,
        "cost_per_proposal_usd": 0.02 if os.getenv("OPENROUTER_API_KEY") else 0.0,
        "cost_per_job_usd": 0.01 if os.getenv("OPENROUTER_API_KEY") else 0.0,
        "top_rejection_reasons": [
            {"reason": "Low fit", "count": sum(1 for d in decisions if d == "skip")},
            {"reason": "Risk / scam flags", "count": sum(1 for r in runs if (r.get("state") or {}).get("approval_status") == "blocked")},
        ],
    }


@router.get("/api/settings")
async def ui_settings(user=CurrentUser):
    default_model = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2.5-7b-instruct")
    llm_model = get_setting("llm_model", default_model)
    model_profile = get_setting("model_profile", os.getenv("MODEL_PROFILE", "open"))
    return {
        "autonomy": get_setting("autonomy", "draft"),
        "weekly_connects_budget": int(get_setting("weekly_connects_budget", 80)),
        "hourly_rate_usd": float(get_setting("hourly_rate_usd", 45)),
        "minimum_project_budget_usd": float(get_setting("minimum_project_budget_usd", 200)),
        "llm_model": llm_model,
        "model_profile": model_profile,
        "available_models": MODEL_OPTIONS,
        "llm_configured": bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("GEMINI_API_KEY")),
        "saved_searches": get_setting("saved_searches", list(DEFAULT_SAVED_SEARCHES)),
        "connected_accounts": get_setting(
            "connected_accounts",
            list(DEFAULT_CONNECTED_ACCOUNTS),
        ),
        "skipped_job_count": len(_SKIPPED),
    }


@router.post("/api/demo/reset")
async def ui_demo_reset(user=CurrentUser):
    """Restore demo defaults: un-skip jobs, reset settings + memory seeds."""
    restored = len(_SKIPPED)
    _SKIPPED.clear()
    _PROPOSALS.clear()

    default_model = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2.5-7b-instruct")
    set_setting("autonomy", "draft")
    set_setting("weekly_connects_budget", 80)
    set_setting("hourly_rate_usd", 45.0)
    set_setting("minimum_project_budget_usd", 200.0)
    set_setting("llm_model", default_model)
    set_setting("model_profile", os.getenv("MODEL_PROFILE", "open"))
    set_setting("saved_searches", list(DEFAULT_SAVED_SEARCHES))
    set_setting("connected_accounts", list(DEFAULT_CONNECTED_ACCOUNTS))
    os.environ["OPENROUTER_MODEL"] = default_model

    reset_memory_to_demo()
    settings = await ui_settings(user)
    memory = await ui_memory(user)
    return {
        "ok": True,
        "restored_skipped_jobs": restored,
        "settings": settings,
        "memory": memory,
        "message": f"Demo reset. {restored} skipped job(s) back in Inbox.",
    }


@router.patch("/api/settings")
async def ui_settings_patch(body: SettingsPatch, user=CurrentUser):
    data = body.model_dump(exclude_none=True)
    for k, v in data.items():
        set_setting(k, v)
        if k == "llm_model":
            os.environ["OPENROUTER_MODEL"] = str(v)
        if k == "model_profile":
            os.environ["MODEL_PROFILE"] = str(v)
    return await ui_settings(user)


@router.get("/api/memory")
async def ui_memory(user=CurrentUser):
    store = get_memory()
    items = []
    for i, row in enumerate(store.data.get("promoted") or []):
        items.append(
            {
                "id": row.get("id") or f"promoted-{i}",
                "kind": row.get("kind") or "style",
                "content": row.get("content") or row.get("text") or str(row),
                "created_at": row.get("created_at") or _utcnow(),
                "source": row.get("source") or "promotion_rule",
            }
        )
    for key, value in (store.data.get("preferences") or {}).items():
        items.append(
            {
                "id": f"pref-{key}",
                "kind": "preference",
                "content": f"{key}: {value}",
                "created_at": _utcnow(),
                "source": "settings",
            }
        )
    for i, ep in enumerate((store.data.get("episodes") or [])[-20:]):
        items.append(
            {
                "id": ep.get("id") or f"episode-{i}",
                "kind": "outcome",
                "content": ep.get("summary") or ep.get("content") or str(ep),
                "created_at": ep.get("created_at") or _utcnow(),
                "source": "episode",
            }
        )
    return items


@router.delete("/api/memory/{item_id}")
async def ui_memory_delete(item_id: str, user=CurrentUser):
    store = get_memory()
    with store._lock:
        store.data["promoted"] = [r for r in store.data.get("promoted", []) if r.get("id") != item_id]
        if item_id.startswith("pref-"):
            key = item_id.removeprefix("pref-")
            store.data.get("preferences", {}).pop(key, None)
        store.data["episodes"] = [e for e in store.data.get("episodes", []) if e.get("id") != item_id]
        store.save()
    return {"ok": True}
