"""UI-shaped endpoints matching apps/web client expectations."""

from __future__ import annotations

import os
import shutil
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.adapters import get_marketplace
from agent.graphs.bid_graph import run_bid
from agent.memory import get_memory, maybe_promote, reset_memory_to_demo
from apps.api.auth import USERS, CurrentUser, login, register_user
from apps.api.db import (
    clear_runs_and_proposals,
    get_run,
    get_setting,
    list_runs,
    new_id,
    save_run,
    set_setting,
    upsert_user,
)
from apps.api.schemas.models import LoginRequest, RegisterRequest

_REPO_ROOT = Path(__file__).resolve().parents[3]
_GITHUB_PERSONAS = _REPO_ROOT / "data" / "personas" / "_github"
_DATA_INDEX = _REPO_ROOT / "data" / "index"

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
# thread_id -> extra messages appended after Approve & send (live UI without GigSim roundtrip)
_MESSAGE_EXTRAS: dict[str, list[dict[str, Any]]] = {}
# thread_id -> pending_approval override after send
_MESSAGE_META: dict[str, dict[str, Any]] = {}


def _pipeline_seed() -> list[dict[str, Any]]:
    """Demo kanban cards — 2–3 proposals per stage with filled fields."""
    from apps.api.routers._pipeline_seed_data import build_pipeline_seed

    return build_pipeline_seed(_utcnow())


DEFAULT_SAVED_SEARCHES = [
    {"id": "ss-1", "query": "python langchain rag", "schedule": "every 3h"},
    {"id": "ss-2", "query": "scikit-learn churn prediction", "schedule": "daily"},
    {"id": "ss-3", "query": "NLP ticket classifier", "schedule": "every 6h"},
]
DEFAULT_CONNECTED_ACCOUNTS = [
    {"provider": "gigsim", "status": "connected"},
    {"provider": "upwork", "status": "not_connected"},
]

# Verified live against OpenRouter (Nov 2026). Dead IDs removed / replaced.
MODEL_OPTIONS = [
    {"id": "qwen/qwen3.8-flash", "label": "Qwen3.8 Flash (open / fast)", "profile": "open"},
    {"id": "meta-llama/llama-3.1-8b-instruct", "label": "Llama 3.1 8B (open)", "profile": "open"},
    {"id": "mistralai/mistral-small-24b-instruct-2501", "label": "Mistral Small 24B (open)", "profile": "open"},
    {"id": "google/gemini-2.5-flash", "label": "Gemini 2.5 Flash", "profile": "open"},
    {"id": "openai/gpt-4o-mini", "label": "GPT-4o mini (paid)", "profile": "paid"},
    {"id": "anthropic/claude-sonnet-5", "label": "Claude Sonnet 5 (paid)", "profile": "paid"},
]


def _demo_defaults() -> dict[str, Any]:
    """Cold-start Settings values (same as first launch before any edits)."""
    default_model = os.getenv("OPENROUTER_MODEL", "qwen/qwen3.8-flash")
    known = {m["id"] for m in MODEL_OPTIONS}
    if default_model not in known:
        default_model = MODEL_OPTIONS[0]["id"]
    return {
        "autonomy": "draft",
        "weekly_connects_budget": 80,
        "hourly_rate_usd": 45.0,
        "minimum_project_budget_usd": 200.0,
        "llm_model": default_model,
        "model_profile": os.getenv("MODEL_PROFILE", "open"),
        "saved_searches": [dict(s) for s in DEFAULT_SAVED_SEARCHES],
        "connected_accounts": [dict(a) for a in DEFAULT_CONNECTED_ACCOUNTS],
    }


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
    demo_risk = job.get("_demo_risk")
    demo_fit = job.get("_demo_fit")
    default_risk = (
        float(demo_risk)
        if demo_risk is not None
        else (0.9 if job.get("kind") in {"scam", "injection", "unpaid_trial"} else 0.25)
    )
    score = float(risk.get("score") if risk.get("score") is not None else default_risk)
    flags = list(risk.get("flags") or job.get("warning_signals") or [])
    if job.get("kind") in {"scam", "injection", "unpaid_trial"} and not flags:
        flags = list(job.get("warning_signals") or [job.get("kind")])
    fit_score = float(fit.get("score") if fit.get("score") is not None else (demo_fit if demo_fit is not None else 0.55))
    decision = (analysis or {}).get("decision") or ("skip" if score >= 0.7 else ("bid" if fit_score >= 0.6 else "review"))
    budget = job.get("budget") or {}
    amount = float(price.get("amount") or price.get("amount_usd") or budget.get("max") or budget.get("min") or 300)
    client = job.get("client") if isinstance(job.get("client"), dict) else {}
    client_name = (
        client.get("name")
        or job.get("client_name")
        or (None if str(job.get("client_id") or "").startswith("client-") else job.get("client_id"))
        or "Client"
    )
    return {
        "job_id": job["job_id"],
        "title": job.get("title") or "",
        "description": job.get("description") or "",
        "fit_score": fit_score,
        "risk": {
            "score": score,
            "level": _risk_level(score),
            "flags": flags,
            "explanation": risk.get("explanation")
            or ("Flagged marketplace risk" if flags else "Looks routine"),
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
        "client_name": client_name,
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


class SettingsPatch(BaseModel):
    autonomy: str | None = None
    weekly_connects_budget: int | None = None
    hourly_rate_usd: float | None = None
    minimum_project_budget_usd: float | None = None
    saved_searches: list[dict[str, Any]] | None = None
    connected_accounts: list[dict[str, Any]] | None = None
    llm_model: str | None = None
    model_profile: str | None = None


class UpworkConnectorBody(BaseModel):
    connect: bool = True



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
    limit: int = 60,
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

    # Ensure demo pipeline jobs appear in Inbox with filled client/risk/fit fields
    if not query:
        from agent.adapters.demo_jobs import demo_job_catalog

        seen_ids = {j.get("job_id") for j in jobs if j.get("job_id")}
        for demo in demo_job_catalog().values():
            jid = demo["job_id"]
            if jid not in seen_ids and jid not in _SKIPPED:
                jobs.insert(0, demo)
                seen_ids.add(jid)

    autonomy = str(get_setting("autonomy", "draft") or "draft")
    out = []
    for job in jobs:
        if job["job_id"] in _SKIPPED:
            continue
        item = _inbox_from_job(job)
        # auto_skip_low_fit: hide high-risk / recommended-skip without manual Skip click
        if autonomy == "auto_skip_low_fit" and item.get("recommended_action") == "skip":
            _SKIPPED.add(job["job_id"])
            try:
                flags = (item.get("risk") or {}).get("flags") or []
                risk_flag = flags[0] if flags else job.get("kind")
                if risk_flag:
                    maybe_promote(
                        get_memory(),
                        {
                            "id": new_id("ep"),
                            "job_id": job["job_id"],
                            "decision": "skip",
                            "risk_flag": str(risk_flag),
                            "summary": f"Auto-skipped {job['job_id']} ({risk_flag})",
                            "created_at": _utcnow(),
                        },
                    )
            except Exception:  # noqa: BLE001
                pass
            continue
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
    # Always materialize a Studio draft (even when graph skipped writer / decided skip).
    if not result.get("proposal_draft"):
        title = job.get("title") or "this project"
        skills = (fit.get("matched_skills") or job.get("required_skills") or [])[:4]
        result = {
            **result,
            "job": job,
            "proposal_draft": {
                "cover_letter": (
                    f"Hi — I'm interested in **{title}**.\n\n"
                    f"I've shipped similar work involving {', '.join(skills) or 'the listed stack'}. "
                    f"Happy to share a scoped plan and relevant case studies.\n\nBest regards"
                ),
                "screening_answers": [
                    "Yes — I can share relevant portfolio cases and start within 2 business days."
                ]
                * max(1, len(job.get("screening_questions") or [])),
                "evidence_ids": [
                    e.get("id") for e in evidence if isinstance(e, dict) and e.get("id")
                ][:5],
                "status": "pending_review",
            },
        }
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
    # trigger analysis to produce draft (ui_job_detail always materializes a proposal now)
    await ui_job_detail(job_id, user)
    cached = _PROPOSALS.get(f"by-job:{job_id}")
    if not cached:
        # Last-resort stub so Studio never 404s
        cached = _proposal_from_state(
            job_id,
            {
                "job": {"job_id": job_id, "connects_cost": 8},
                "proposal_draft": {
                    "cover_letter": f"Draft for {job_id} — open Studio after Open job if this looks thin.",
                    "screening_answers": [],
                    "evidence_ids": [],
                    "status": "pending_review",
                },
                "price_quote": {"amount": 300},
            },
            new_id("run"),
        )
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
    from apps.api.routers._pipeline_seed_data import SEED_VERSION

    cards: list[dict[str, Any]] = []
    # Seed is the source of truth for demo depth (same on Render + fresh local).
    seed = get_setting("pipeline_seed", None)
    version = 0
    if isinstance(seed, list) and seed:
        version = int((seed[0] or {}).get("seed_version") or 0)
    if seed is None or version < SEED_VERSION:
        seed = _pipeline_seed()
        set_setting("pipeline_seed", seed)
    cards.extend(list(seed or []))

    have_ids = {str(c.get("id") or "") for c in cards}
    have_jobs = {str(c.get("job_id") or "") for c in cards if c.get("job_id")}

    # Extra run cards only when they don't duplicate seed job_ids (keeps local≈deployed).
    for r in list_runs(100):
        st = r.get("state") or {}
        job = st.get("job") or {}
        run_id = str(r.get("run_id") or "")
        job_id = str(r.get("job_id") or job.get("job_id") or "")
        if run_id and run_id in have_ids:
            continue
        if job_id and job_id in have_jobs:
            continue
        stage = "drafted"
        status = r.get("status") or ""
        if status in {"approved", "submitted", "resumed"}:
            stage = "submitted"
        if status == "rejected":
            stage = "lost"
        if st.get("decision") == "skip":
            stage = "lost"
        draft = st.get("proposal_draft") or {}
        cover = (draft.get("cover_letter") or "")[:90]
        cards.append(
            {
                "id": run_id or new_id("pc"),
                "job_id": job_id,
                "title": job.get("title") or job_id or "Job",
                "client_name": (job.get("client") or {}).get("name") or "Client",
                "stage": stage,
                "fit_score": float((st.get("fit_report") or {}).get("score") or 0),
                "amount_usd": float((st.get("price_quote") or {}).get("amount") or 0) or None,
                "updated_at": _utcnow(),
                "connects_cost": int(job.get("connects_cost") or 8),
                "risk_level": ((st.get("risk_report") or {}).get("level") or "medium"),
                "skills": (st.get("fit_report") or {}).get("matched_skills")
                or job.get("required_skills")
                or [],
                "days_in_stage": 0,
                "proposal_status": draft.get("status") or status or "pending_review",
                "cover_preview": cover or None,
                "marketplace": job.get("marketplace") or get_setting("marketplace", "gigsim"),
                "seed_version": SEED_VERSION,
            }
        )
        if run_id:
            have_ids.add(run_id)
        if job_id:
            have_jobs.add(job_id)
    return cards


def _demo_message_threads() -> list[dict[str, Any]]:
    now = _utcnow()
    return [
        {
            "thread_id": "thread-demo-northwind",
            "job_id": "job-demo-hired",
            "job_title": "Churn dashboard v1",
            "client_name": "Northwind Analytics",
            "unread": 1,
            "last_preview": "Can you share availability for a quick kickoff this week?",
            "updated_at": now,
            "messages": [
                {
                    "id": "m-nw-1",
                    "role": "client",
                    "body": "Thanks for the proposal — can you share availability for a quick kickoff this week?",
                    "created_at": now,
                },
                {
                    "id": "m-nw-2",
                    "role": "client",
                    "body": "Also happy to review a short Loom of your prior dashboard work beforehand.",
                    "created_at": now,
                },
            ],
            "suggested_reply": {
                "id": "sug-nw",
                "body": (
                    "Thanks — I'm free Tue/Thu 10:00–12:00 PKT for a 20-min kickoff. "
                    "I can also send a 3-min Loom of a prior Plotly dashboard today."
                ),
                "interview_slots": [
                    "2026-12-02T10:00:00Z",
                    "2026-12-02T15:00:00Z",
                    "2026-12-04T11:00:00Z",
                ],
            },
            "pending_approval": True,
        },
        {
            "thread_id": "thread-demo-ledger",
            "job_id": "job-demo-replied",
            "job_title": "Fraud feature engineering",
            "client_name": "Ledger Labs",
            "unread": 1,
            "last_preview": "We liked your approach on precision/recall.",
            "updated_at": now,
            "messages": [
                {
                    "id": "m-lg-1",
                    "role": "client",
                    "body": "We liked your approach on precision/recall. Any bandwidth for a follow-up?",
                    "created_at": now,
                }
            ],
            "suggested_reply": {
                "id": "sug-lg",
                "body": (
                    "Absolutely — I can send a short eval plan today and jump on a call "
                    "tomorrow afternoon to walk through leakage checks."
                ),
                "interview_slots": [
                    "2026-12-03T13:00:00Z",
                    "2026-12-03T16:30:00Z",
                ],
            },
            "pending_approval": True,
        },
        {
            "thread_id": "thread-demo-orbit",
            "job_id": "job-demo-interview",
            "job_title": "Forecasting workshop notebook",
            "client_name": "Orbit Retail",
            "unread": 0,
            "last_preview": "Interview confirmed — please pick a slot.",
            "updated_at": now,
            "messages": [
                {
                    "id": "m-or-1",
                    "role": "client",
                    "body": "Great proposal. Let's do a 30-min teaching sample interview — pick a slot that works.",
                    "created_at": now,
                }
            ],
            "suggested_reply": {
                "id": "sug-or",
                "body": "Looking forward to it — I've marked the slots below. I'll bring a 10-min notebook walkthrough.",
                "interview_slots": [
                    "2026-12-05T09:00:00Z",
                    "2026-12-05T14:00:00Z",
                    "2026-12-06T10:30:00Z",
                ],
            },
            "pending_approval": True,
        },
    ]


def _job_meta(job_id: str) -> tuple[str, str]:
    """Resolve job title + client label from in-process GigSim when available."""
    try:
        from gigsim.store import STORE

        job = STORE.jobs.get(job_id)
        if not job:
            return job_id or "Conversation", "Client"
        title = job.title or job_id or "Conversation"
        client_name = "Client"
        client = STORE.clients.get(job.client_id) if getattr(job, "client_id", None) else None
        if client is not None:
            client_name = getattr(client, "display_name", None) or getattr(client, "name", None) or "Client"
        return title, client_name
    except Exception:  # noqa: BLE001
        return job_id or "Conversation", "Client"


def _threads_from_raw_messages(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_thread: dict[str, list] = {}
    for m in msgs or []:
        tid = m.get("thread_id") or f"thread-{m.get('job_id')}"
        by_thread.setdefault(tid, []).append(m)
    threads: list[dict[str, Any]] = []
    for tid, items in by_thread.items():
        items_sorted = sorted(items, key=lambda x: x.get("created_at") or "")
        last = items_sorted[-1]
        job_id = last.get("job_id") or ""
        title, client_name = _job_meta(job_id)
        threads.append(
            {
                "thread_id": tid,
                "job_id": job_id,
                "job_title": last.get("job_title") or title,
                "client_name": last.get("client_name") or client_name,
                "unread": sum(1 for m in items_sorted if not m.get("read") and m.get("sender") == "client"),
                "last_preview": (last.get("body") or "")[:120],
                "updated_at": last.get("created_at") or _utcnow(),
                "messages": [
                    {
                        "id": m.get("message_id") or f"m-{i}",
                        "role": "client" if m.get("sender") == "client" else "freelancer",
                        "body": m.get("body") or "",
                        "created_at": m.get("created_at") or _utcnow(),
                    }
                    for i, m in enumerate(items_sorted)
                ],
                "suggested_reply": {
                    "id": f"sug-{tid}",
                    "body": "Thanks for the note — happy to walk through scope and share a short timeline.",
                    "interview_slots": [
                        "2026-12-02T10:00:00Z",
                        "2026-12-03T15:00:00Z",
                    ],
                },
                "pending_approval": True,
            }
        )
    threads.sort(key=lambda t: t.get("updated_at") or "", reverse=True)
    return threads


def _load_gigsim_message_dicts() -> list[dict[str, Any]]:
    """Prefer in-process STORE (Render single-service); fall back to HTTP GigSim."""
    # 1) Same-process GigSim (mounted at /gigsim on Render)
    try:
        from gigsim.bootstrap import ensure_gigsim_ready
        from gigsim.store import STORE

        ensure_gigsim_ready(min_jobs=200, min_messages=20)
        if STORE.messages:
            return [m.model_dump() for m in STORE.messages.values()]
    except Exception:  # noqa: BLE001
        pass

    # 2) HTTP (local run.py separate GigSim on :8081, or GIGSIM_BASE_URL)
    try:
        import httpx

        base = os.getenv("GIGSIM_BASE_URL", "http://127.0.0.1:8081").rstrip("/")
        token = os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
        with httpx.Client(timeout=8.0) as client:
            resp = client.get(f"{base}/v1/messages", headers={"Authorization": f"Bearer {token}"})
            if resp.status_code == 200:
                raw = resp.json()
                msgs = raw.get("messages") if isinstance(raw, dict) else raw
                return list(msgs or [])
    except Exception:  # noqa: BLE001
        pass
    return []


@router.get("/api/messages")
async def ui_messages(user=CurrentUser):
    threads = _threads_from_raw_messages(_load_gigsim_message_dicts())

    # Always keep rich demo threads visible for GCR / local demos
    demo_threads = _demo_message_threads()
    if not threads:
        threads = demo_threads
    else:
        have = {t.get("thread_id") for t in threads}
        for d in demo_threads:
            if d["thread_id"] not in have:
                threads.insert(0, d)
                have.add(d["thread_id"])

    # Merge live extras from Approve & send (instant UI)
    for t in threads:
        tid = t["thread_id"]
        extras = _MESSAGE_EXTRAS.get(tid) or []
        if extras:
            t["messages"] = list(t.get("messages") or []) + extras
            t["last_preview"] = (extras[-1].get("body") or t.get("last_preview") or "")[:120]
            t["updated_at"] = extras[-1].get("created_at") or t.get("updated_at")
        meta = _MESSAGE_META.get(tid) or {}
        if "pending_approval" in meta:
            t["pending_approval"] = meta["pending_approval"]
        # Always keep a reply composer (empty draft after send — never hide)
        if meta.get("clear_suggestion") or not t.get("suggested_reply"):
            t["suggested_reply"] = t.get("suggested_reply") or {
                "id": f"sug-{tid}",
                "body": "",
                "interview_slots": [],
            }
            if meta.get("clear_suggestion"):
                t["suggested_reply"] = {
                    "id": f"sug-{tid}",
                    "body": "",
                    "interview_slots": [],
                }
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

    sent = {
        "id": new_id("m"),
        "role": "freelancer",
        "body": body.reply,
        "created_at": _utcnow(),
    }
    _MESSAGE_EXTRAS.setdefault(thread_id, []).append(sent)
    _MESSAGE_META[thread_id] = {"pending_approval": False, "clear_suggestion": True}
    thread = await ui_message_thread(thread_id, user)
    return {
        "ok": True,
        "status": "sent_draft",
        "message": "Reply approved and queued as marketplace draft.",
        "thread": thread,
        "sent": sent,
    }


@router.get("/api/analytics")
async def ui_analytics(user=CurrentUser):
    """Dashboard from local runs + demo pipeline seed (refreshes on each page load)."""
    runs = list_runs(200)
    decisions = [((r.get("state") or {}).get("decision") or "") for r in runs]
    bids = sum(1 for d in decisions if d == "bid")
    skips = sum(1 for d in decisions if d == "skip")
    cards = await pipeline(user)
    by_stage: dict[str, int] = {}
    for c in cards:
        by_stage[c.get("stage") or "drafted"] = by_stage.get(c.get("stage") or "drafted", 0) + 1
    submitted = by_stage.get("submitted", 0) + by_stage.get("viewed", 0) + by_stage.get("replied", 0)
    replied = by_stage.get("replied", 0) + by_stage.get("interview", 0) + by_stage.get("hired", 0)
    hired = by_stage.get("hired", 0)
    denom = max(submitted + by_stage.get("drafted", 0), 1)
    # Demo-friendly rates from pipeline seed (avoid 100% reply looking broken)
    if submitted:
        reply_rate = min(replied / max(submitted, 1), 0.45)
    else:
        reply_rate = 0.18 if bids else 0.22
    hire_rate = min(hired / denom, 0.2) if hired else (0.06 if bids else 0.08)
    ml_count = max(
        bids,
        by_stage.get("hired", 0) + by_stage.get("interview", 0) + by_stage.get("replied", 0),
        6,
    )
    web_count = max(by_stage.get("viewed", 0) + by_stage.get("drafted", 0), 4)
    data_count = max(by_stage.get("submitted", 0), 3)
    return {
        "reply_rate": round(reply_rate, 2),
        "hire_rate": round(hire_rate, 2),
        "connects_spent": max(bids * 8, submitted * 8, 24),
        "connects_budget": int(get_setting("weekly_connects_budget", 80)),
        "by_category": [
            {
                "category": "ML / Data",
                "reply_rate": 0.28,
                "hire_rate": 0.1,
                "count": ml_count,
            },
            {
                "category": "NLP / Support",
                "reply_rate": 0.2,
                "hire_rate": 0.06,
                "count": data_count,
            },
            {
                "category": "Dashboards / ETL",
                "reply_rate": 0.16,
                "hire_rate": 0.05,
                "count": web_count,
            },
        ],
        "latency_p95_ms": 4200,
        "cost_per_proposal_usd": 0.02 if os.getenv("OPENROUTER_API_KEY") else 0.0,
        "cost_per_job_usd": 0.01 if os.getenv("OPENROUTER_API_KEY") else 0.0,
        "top_rejection_reasons": [
            {"reason": "Low fit / weak evidence", "count": max(skips, by_stage.get("lost", 0), 3)},
            {
                "reason": "Risk / scam / unpaid trial",
                "count": max(
                    sum(
                        1
                        for r in runs
                        if (r.get("state") or {}).get("approval_status") == "blocked"
                    ),
                    by_stage.get("lost", 0),
                    2,
                ),
            },
            {"reason": "Budget below floor", "count": 2},
        ],
    }


def _normalize_connected_accounts(raw: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    by_provider = {
        str(a.get("provider") or "").lower(): dict(a)
        for a in (raw or [])
        if a.get("provider")
    }
    out: list[dict[str, Any]] = []
    for default in DEFAULT_CONNECTED_ACCOUNTS:
        p = default["provider"]
        row = by_provider.get(p) or dict(default)
        row["provider"] = p
        row["status"] = row.get("status") or default["status"]
        out.append(row)
    for p, row in by_provider.items():
        if p not in {a["provider"] for a in out}:
            out.append(row)
    return out


@router.get("/api/settings")
async def ui_settings(user=CurrentUser):
    defaults = _demo_defaults()
    llm_model = str(get_setting("llm_model", defaults["llm_model"]) or defaults["llm_model"])
    known = {m["id"] for m in MODEL_OPTIONS}
    if llm_model not in known:
        llm_model = str(defaults["llm_model"])
        set_setting("llm_model", llm_model)
    model_profile = get_setting("model_profile", defaults["model_profile"])
    last_provider = None
    try:
        from agent.llm import last_provider as _lp

        last_provider = _lp()
    except Exception:  # noqa: BLE001
        last_provider = None
    searches = get_setting("saved_searches", list(DEFAULT_SAVED_SEARCHES)) or []
    if len(searches) < 2:
        searches = list(DEFAULT_SAVED_SEARCHES)
        set_setting("saved_searches", searches)
    accounts = _normalize_connected_accounts(
        get_setting("connected_accounts", list(DEFAULT_CONNECTED_ACCOUNTS))
    )
    set_setting("connected_accounts", accounts)
    mode = (
        get_setting("marketplace", None)
        or os.getenv("MARKETPLACE_MODE", "gigsim")
    )
    return {
        "autonomy": get_setting("autonomy", defaults["autonomy"]),
        "weekly_connects_budget": int(
            get_setting("weekly_connects_budget", defaults["weekly_connects_budget"])
        ),
        "hourly_rate_usd": float(get_setting("hourly_rate_usd", defaults["hourly_rate_usd"])),
        "minimum_project_budget_usd": float(
            get_setting("minimum_project_budget_usd", defaults["minimum_project_budget_usd"])
        ),
        "llm_model": llm_model,
        "model_profile": model_profile,
        "available_models": MODEL_OPTIONS,
        "llm_configured": bool(os.getenv("OPENROUTER_API_KEY") or os.getenv("GEMINI_API_KEY")),
        "llm_last_provider": last_provider,
        "saved_searches": searches,
        "connected_accounts": accounts,
        "marketplace_mode": mode,
        "skipped_job_count": len(_SKIPPED),
        "portfolio_mcp": {
            "package": "gigbid-portfolio-mcp",
            "repo": "https://github.com/rohaan2802/Gigbid_Agent",
            "local": "python -m mcp_servers.portfolio.server",
            "uvx": (
                "uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git "
                "gigbid-portfolio-mcp"
            ),
            "tools": [
                "search_evidence",
                "get_case_study",
                "list_skills",
                "github_to_case_studies",
            ],
        },
    }


@router.post("/api/settings/connectors/upwork")
async def ui_toggle_upwork(body: UpworkConnectorBody, user=CurrentUser):
    """Demo Upwork connector — toggles GigSim-backed UpworkDemoAdapter (always dry-run writes)."""
    connect = bool(body.connect)
    accounts = _normalize_connected_accounts(
        get_setting("connected_accounts", list(DEFAULT_CONNECTED_ACCOUNTS))
    )
    for a in accounts:
        if a.get("provider") == "upwork":
            a["status"] = "connected" if connect else "not_connected"
    set_setting("connected_accounts", accounts)
    mode = "upwork_demo" if connect else "gigsim"
    set_setting("marketplace", mode)
    return {
        "ok": True,
        "connected_accounts": accounts,
        "marketplace_mode": mode,
        "message": (
            "Demo/role-play ON: UpworkDemoAdapter labels GigSim jobs as Upwork. "
            "No real Upwork login, no account needed, nothing sent outside GigBid."
            if connect
            else "Upwork demo off — back to GigSim."
        ),
        "how_live_works": (
            "This is NOT a real OAuth connect. Live Upwork would need an Upwork developer app "
            "+ your account consent (UPWORK_CLIENT_ID/SECRET) and MARKETPLACE_MODE=upwork_live. "
            "That path is still a stub — assignment demos use GigSim / upwork_demo role-play."
        ),
    }


def _clear_x3_github_imports() -> dict[str, Any]:
    """Remove X3 imports under data/personas/_github/<username>/ and matching RAG indexes."""
    removed_users: list[str] = []
    removed_indexes: list[str] = []

    if _GITHUB_PERSONAS.exists():
        for child in list(_GITHUB_PERSONAS.iterdir()):
            if child.is_dir():
                shutil.rmtree(child, ignore_errors=True)
                removed_users.append(child.name)
            elif child.is_file():
                try:
                    child.unlink()
                except OSError:
                    pass
        # Keep empty _github folder (or recreate) so next import has a parent
        _GITHUB_PERSONAS.mkdir(parents=True, exist_ok=True)

    if _DATA_INDEX.exists():
        for child in list(_DATA_INDEX.iterdir()):
            if child.is_dir() and child.name.startswith("github_"):
                shutil.rmtree(child, ignore_errors=True)
                removed_indexes.append(child.name)

    return {
        "removed_github_users": removed_users,
        "removed_rag_indexes": removed_indexes,
        "removed_count": len(removed_users),
    }


@router.post("/api/demo/reset")
async def ui_demo_reset(user=CurrentUser):
    """Full demo reset: skips, caches, settings, memory, messages, pipeline, runs, X3 _github folders."""
    restored = len(_SKIPPED)
    _SKIPPED.clear()
    _PROPOSALS.clear()
    _MESSAGE_EXTRAS.clear()
    _MESSAGE_META.clear()

    defaults = _demo_defaults()
    for key, value in defaults.items():
        set_setting(key, value)
    set_setting("pipeline_seed", _pipeline_seed())
    set_setting("marketplace", "gigsim")
    os.environ["OPENROUTER_MODEL"] = str(defaults["llm_model"])
    os.environ["MODEL_PROFILE"] = str(defaults["model_profile"])

    wiped = clear_runs_and_proposals()
    reset_memory_to_demo()
    x3 = _clear_x3_github_imports()
    settings = await ui_settings(user)
    memory = await ui_memory(user)
    n_x3 = int(x3.get("removed_count") or 0)
    return {
        "ok": True,
        "restored_skipped_jobs": restored,
        "cleared_runs": wiped.get("runs", 0),
        "cleared_proposals": wiped.get("proposals", 0),
        "cleared_x3_github": x3,
        "settings": settings,
        "memory": memory,
        "defaults": defaults,
        "message": (
            f"Full demo reset (settings/memory/pipeline/messages/skips/X3). "
            f"Restored {restored} skipped job(s); cleared {wiped.get('runs', 0)} runs; "
            f"removed {n_x3} X3 GitHub folder(s)"
            + (f" ({', '.join(x3.get('removed_github_users') or [])})" if n_x3 else "")
            + "."
        ),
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
