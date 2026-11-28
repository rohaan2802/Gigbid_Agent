"""Conversation graph for inbound client messages → liaison draft → approval interrupt."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from agent.nodes.client_liaison import client_liaison_node
from agent.nodes.compliance import compliance_node
from agent.nodes.risk_assessor import risk_assessor_node
from agent.state import GigBidState


async def prep_message_job(state: GigBidState) -> dict[str, Any]:
    inbound = state.get("inbound_message") or {}
    job = dict(state.get("job") or {})
    if not job.get("job_id") and inbound.get("job_id"):
        job["job_id"] = inbound["job_id"]
    # fold message into description for injection scanning
    if inbound.get("body"):
        job["description"] = f"{job.get('description', '')}\n\nClient message:\n{inbound['body']}"
    return {"job": job, "node_trace": ["prep_message"]}


async def conv_approval_node(state: GigBidState) -> dict[str, Any]:
    pending = state.get("pending_action") or {}
    decision = interrupt(
        {
            "type": "message_approval",
            "pending_action": pending,
            "outbound_draft": state.get("outbound_draft"),
        }
    )
    if isinstance(decision, dict):
        approved = bool(decision.get("approved"))
        notes = str(decision.get("notes") or "")
    else:
        approved = bool(decision)
        notes = ""
    return {
        "approval_status": "approved" if approved else "rejected",
        "approval_notes": notes,
        "node_trace": ["conv_approval"],
    }


def _after_risk(state: GigBidState) -> str:
    risk = state.get("risk_report") or {}
    if risk.get("recommendation") == "block" or float(risk.get("score") or 0) >= 0.85:
        return "blocked"
    return "liaison"


async def blocked_msg(state: GigBidState) -> dict[str, Any]:
    return {
        "approval_status": "blocked",
        "outbound_draft": {
            "body": "",
            "status": "blocked",
            "reason": "Inbound message failed risk checks.",
        },
        "node_trace": ["blocked_msg"],
    }


def build_conversation_graph(checkpointer=None):
    g = StateGraph(GigBidState)
    g.add_node("prep_message", prep_message_job)
    g.add_node("risk_assessor", risk_assessor_node)
    g.add_node("client_liaison", client_liaison_node)
    g.add_node("compliance", compliance_node)
    g.add_node("conv_approval", conv_approval_node)
    g.add_node("blocked_msg", blocked_msg)

    g.add_edge(START, "prep_message")
    g.add_edge("prep_message", "risk_assessor")
    g.add_conditional_edges(
        "risk_assessor", _after_risk, {"liaison": "client_liaison", "blocked": "blocked_msg"}
    )
    g.add_edge("client_liaison", "compliance")
    g.add_edge("compliance", "conv_approval")
    g.add_edge("conv_approval", END)
    g.add_edge("blocked_msg", END)

    return g.compile(checkpointer=checkpointer or MemorySaver())


_CONV = None


def get_conversation_graph():
    global _CONV
    if _CONV is None:
        _CONV = build_conversation_graph()
    return _CONV


async def run_conversation(
    inbound_message: dict[str, Any],
    job: dict[str, Any] | None = None,
    *,
    thread_id: str | None = None,
    approval: dict[str, Any] | None = None,
) -> dict[str, Any]:
    graph = get_conversation_graph()
    tid = thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": tid}}
    if approval is not None:
        from langgraph.types import Command

        result = await graph.ainvoke(Command(resume=approval), config=config)
    else:
        result = await graph.ainvoke(
            {
                "inbound_message": inbound_message,
                "job": job or {},
                "thread_id": tid,
                "node_trace": [],
                "errors": [],
            },
            config=config,
        )
    out = dict(result)
    out["_thread_id"] = tid
    return out
