from __future__ import annotations

from typing import Any

from agent.state import GigBidState


async def prepare_approval_node(state: GigBidState) -> dict[str, Any]:
    """Park a pending external action for human interrupt."""
    draft = state.get("proposal_draft") or {}
    job = state.get("job") or {}
    price = state.get("price_quote") or {}
    pending = {
        "action": "submit_proposal",
        "payload": {
            "job_id": job.get("job_id"),
            "freelancer_id": state.get("freelancer_id") or "fl-ai-ml",
            "cover_letter": draft.get("cover_letter"),
            "bid_amount": draft.get("bid_amount") or price.get("amount"),
            "screening_answers": draft.get("screening_answers") or [],
        },
        "cost_connects": int(job.get("connects_cost") or price.get("connects_cost") or 0),
        "summary": f"Submit proposal for {job.get('title', job.get('job_id'))}",
    }
    return {
        "pending_action": pending,
        "approval_status": state.get("approval_status") or "pending",
        "node_trace": ["prepare_approval"],
    }
