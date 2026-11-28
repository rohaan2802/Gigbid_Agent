from __future__ import annotations

from typing import Any

from agent.handoffs import ProposalDraft
from agent.state import GigBidState


def _heuristic_letter(state: GigBidState) -> str:
    job = state.get("job") or {}
    fit = state.get("fit_report") or {}
    evidence = state.get("evidence") or []
    price = state.get("price_quote") or {}
    matched = fit.get("matched_skills") or []
    cases = []
    for ev in evidence[:3]:
        title = ev.get("title") or ev.get("id")
        if title:
            cases.append(f"- {title}: {(ev.get('snippet') or '')[:120]}")
    case_block = "\n".join(cases) if cases else "- Relevant portfolio cases available on request."

    return (
        f"Hi — I'm interested in **{job.get('title', 'this project')}**.\n\n"
        f"I've shipped similar work involving {', '.join(matched[:4]) or 'the listed stack'}. "
        f"A few relevant case studies:\n{case_block}\n\n"
        f"Proposed approach: clarify success metrics, deliver a thin vertical slice first, "
        f"then harden evaluation/docs for handoff.\n\n"
        f"Estimate: {price.get('amount', '?')} {price.get('currency', 'USD')}. "
        f"Happy to adjust scope after a short kickoff.\n\n"
        f"Best regards"
    )


def _answer_screening(questions: list[str], state: GigBidState) -> list[str]:
    fit = state.get("fit_report") or {}
    evidence = state.get("evidence") or []
    answers = []
    for q in questions:
        ql = q.lower()
        if "similar" in ql or "project" in ql:
            ids = ", ".join(e.get("id", "") for e in evidence[:2]) or "portfolio cases"
            answers.append(f"Yes — see {ids}. Matched skills: {', '.join(fit.get('matched_skills') or [])}.")
        elif "start" in ql or "available" in ql:
            answers.append("I can start within 2 business days.")
        elif "timezone" in ql:
            answers.append("Yes — I keep overlapping hours with UTC+0 to UTC+5.")
        elif "approach" in ql:
            answers.append("Kickoff → thin slice → eval/docs → handoff call.")
        else:
            answers.append("Happy to clarify on a short call; I can share a scoped plan within 24h.")
    return answers


async def writer_node(state: GigBidState) -> dict[str, Any]:
    job = state.get("job") or {}
    critique = state.get("critique") or {}
    letter = _heuristic_letter(state)

    # If critic asked for revisions, tighten the letter a bit
    if critique and not critique.get("accept") and state.get("revision_count", 0) > 0:
        issues = "; ".join(critique.get("issues") or [])
        letter += f"\n\n(Revised for: {issues[:180]})" if issues else "\n\n(Revised draft)"

    # Optional LLM polish when key present
    try:
        from agent.llm import chat, has_llm_key, load_prompt

        if has_llm_key():
            prompt = load_prompt("writer")
            content = await chat(
                [
                    {"role": "system", "content": prompt},
                    {
                        "role": "user",
                        "content": f"Job: {job.get('title')}\nDraft to improve:\n{letter}\nEvidence ids: {[e.get('id') for e in (state.get('evidence') or [])]}",
                    },
                ]
            )
            if content and len(content) > 80:
                letter = content.strip()
    except Exception:  # noqa: BLE001
        pass

    draft = ProposalDraft(
        job_id=str(job.get("job_id", "")),
        cover_letter=letter,
        screening_answers=_answer_screening(list(job.get("screening_questions") or []), state),
        evidence_ids=[e.get("id", "") for e in (state.get("evidence") or []) if e.get("id")],
        bid_amount=float((state.get("price_quote") or {}).get("amount") or 0),
        status="pending_review",
    )
    return {"proposal_draft": draft.model_dump(), "node_trace": ["writer"]}
