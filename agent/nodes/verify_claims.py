from __future__ import annotations

from typing import Any

from agent.state import GigBidState
from rag.verify import verify_claims


async def verify_claims_node(state: GigBidState) -> dict[str, Any]:
    draft = (state.get("proposal_draft") or {}).get("cover_letter") or ""
    evidence = state.get("evidence") or []
    verdicts = verify_claims(draft, evidence)
    # scrub unsupported sentences lightly
    unsupported = {v["claim"] for v in verdicts if v.get("label") == "unsupported"}
    if unsupported and draft:
        lines = []
        for line in draft.split("\n"):
            if any(u[:40] in line for u in unsupported if len(u) > 20):
                continue
            lines.append(line)
        cleaned = "\n".join(lines).strip()
        proposal = dict(state.get("proposal_draft") or {})
        proposal["cover_letter"] = cleaned or draft
        return {
            "claim_verification": verdicts,
            "proposal_draft": proposal,
            "node_trace": ["verify_claims"],
        }
    return {"claim_verification": verdicts, "node_trace": ["verify_claims"]}
