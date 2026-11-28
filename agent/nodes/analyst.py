from __future__ import annotations

import re
from typing import Any

from agent.handoffs import Budget, JobSpec
from agent.state import GigBidState


def _deliverables_from_text(text: str) -> list[str]:
    bullets = re.findall(r"(?:^|\n)\s*[-*]\s+(.+)", text)
    if bullets:
        return [b.strip() for b in bullets[:8]]
    sentences = [s.strip() for s in re.split(r"[.!?]\s+", text) if len(s.strip()) > 20]
    return sentences[:4]


async def analyst_node(state: GigBidState) -> dict[str, Any]:
    job = state.get("job") or {}
    budget_raw = job.get("budget") or {}
    if isinstance(budget_raw, dict):
        budget = Budget(
            min=budget_raw.get("min"),
            max=budget_raw.get("max"),
            currency=budget_raw.get("currency", "USD"),
            type=budget_raw.get("type", "fixed"),
        )
    else:
        budget = Budget()

    spec = JobSpec(
        job_id=str(job.get("job_id", "unknown")),
        title=str(job.get("title", "")),
        summary=(job.get("description") or "")[:400],
        deliverables=_deliverables_from_text(job.get("description") or ""),
        required_skills=list(job.get("required_skills") or []),
        preferred_skills=list(job.get("preferred_skills") or []),
        budget=budget,
        duration_days=job.get("duration_days"),
        screening_questions=list(job.get("screening_questions") or []),
        connects_cost=int(job.get("connects_cost") or 0),
        client_id=job.get("client_id"),
        warning_signals=list(job.get("warning_signals") or []),
    )
    return {"job_spec": spec.model_dump(), "node_trace": ["analyst"]}
