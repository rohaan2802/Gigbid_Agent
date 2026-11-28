from __future__ import annotations

from typing import Any

from agent.handoffs import FitReport
from agent.state import GigBidState


async def fit_matcher_node(state: GigBidState) -> dict[str, Any]:
    job = state.get("job") or {}
    persona = state.get("persona") or "ai_ml_engineer"
    required = [s.lower() for s in (job.get("required_skills") or [])]

    # retrieve evidence via RAG factory (offline-safe)
    evidence: list[dict[str, Any]] = []
    try:
        from rag.retriever import get_retriever

        retriever = get_retriever(persona=persona)
        query = f"{job.get('title', '')} {' '.join(job.get('required_skills') or [])}"
        evidence = retriever.search(query, k=6)
    except Exception:  # noqa: BLE001
        evidence = []

    # skill overlap from evidence + profile skills in snippets
    skill_hits: set[str] = set()
    evidence_ids: list[str] = []
    for ev in evidence:
        evidence_ids.append(ev.get("id", ""))
        for sk in ev.get("skills") or []:
            skill_hits.add(sk.lower())
        snippet = (ev.get("snippet") or "").lower()
        for req in required:
            if req and req in snippet:
                skill_hits.add(req)

    matched = [s for s in (job.get("required_skills") or []) if s.lower() in skill_hits]
    missing = [s for s in (job.get("required_skills") or []) if s.lower() not in skill_hits]
    if not required:
        score = 0.5
    else:
        score = len(matched) / max(1, len(required))
        # slight boost when evidence retrieved
        if evidence:
            score = min(1.0, score + 0.1)

    report = FitReport(
        score=round(score, 3),
        matched_skills=matched,
        missing_skills=missing,
        evidence_ids=[e for e in evidence_ids if e],
        rationale=f"Matched {len(matched)}/{len(required) or 0} required skills via portfolio evidence.",
    )
    return {
        "fit_report": report.model_dump(),
        "evidence": evidence,
        "node_trace": ["fit_matcher"],
    }
