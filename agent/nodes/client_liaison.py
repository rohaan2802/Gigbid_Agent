from __future__ import annotations

from typing import Any

from agent.handoffs import OutboundMessageDraft
from agent.state import GigBidState


async def client_liaison_node(state: GigBidState) -> dict[str, Any]:
    inbound = state.get("inbound_message") or {}
    job = state.get("job") or {}
    body_in = (inbound.get("body") or "").strip()

    reply = (
        f"Thanks for the note on '{job.get('title', 'the project')}'. "
        f"I can clarify timeline and approach — typically a kickoff, thin slice, then handoff docs. "
    )
    if "?" in body_in:
        reply += "Regarding your question: I can share a scoped plan within one business day. "
    reply += "Happy to continue here on-platform."

    draft = OutboundMessageDraft(
        job_id=str(job.get("job_id") or inbound.get("job_id") or ""),
        thread_id=str(inbound.get("thread_id") or state.get("thread_id") or ""),
        body=reply,
        status="pending_review",
    )
    pending = {
        "action": "send_message",
        "payload": draft.model_dump(),
        "cost_connects": 0,
        "summary": "Send client reply (requires approval)",
    }
    return {
        "outbound_draft": draft.model_dump(),
        "pending_action": pending,
        "approval_status": "pending",
        "node_trace": ["client_liaison"],
    }
