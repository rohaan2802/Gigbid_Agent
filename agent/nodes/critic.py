from __future__ import annotations

from typing import Any

from agent.handoffs import Critique
from agent.state import GigBidState


async def critic_node(state: GigBidState) -> dict[str, Any]:
    draft = state.get("proposal_draft") or {}
    letter = draft.get("cover_letter") or ""
    claims = state.get("claim_verification") or []
    unsupported = [c for c in claims if c.get("label") == "unsupported"]
    issues: list[str] = []
    suggestions: list[str] = []

    if len(letter) < 120:
        issues.append("Cover letter too short / generic.")
        suggestions.append("Add a concrete case study and approach.")
    if "interested in" in letter.lower() and "case" not in letter.lower():
        issues.append("Missing explicit case study reference.")
    if unsupported:
        issues.append(f"{len(unsupported)} unsupported claim(s).")
        suggestions.append("Remove or rewrite unsupported claims.")
    if not draft.get("evidence_ids"):
        issues.append("No evidence IDs attached.")
        suggestions.append("Attach at least one case study id.")

    score = 0.85
    score -= 0.15 * len(issues)
    score = max(0.0, min(1.0, score))
    revision_count = int(state.get("revision_count") or 0)
    # accept on good score OR after max revisions exhausted (bounded loop)
    accept = score >= 0.7 or revision_count >= 2

    critique = Critique(
        score=round(score, 3),
        issues=issues,
        suggestions=suggestions,
        accept=accept,
    )
    new_revision = revision_count + (0 if accept else 1)
    return {
        "critique": critique.model_dump(),
        "revision_count": new_revision,
        "node_trace": ["critic"],
    }
