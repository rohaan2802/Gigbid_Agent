"""Bid graph: scout → parallel analyst/risk/fit → decision → pricing → writer → verify → critic loop → compliance → interrupt."""

from __future__ import annotations

import os
import uuid
from typing import Any, Literal

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Send, interrupt

from agent.nodes.analyst import analyst_node
from agent.nodes.approval import prepare_approval_node
from agent.nodes.compliance import compliance_node
from agent.nodes.critic import critic_node
from agent.nodes.decision import decision_node
from agent.nodes.fit_matcher import fit_matcher_node
from agent.nodes.pricing import pricing_node
from agent.nodes.risk_assessor import risk_assessor_node
from agent.nodes.scout import scout_node
from agent.nodes.verify_claims import verify_claims_node
from agent.nodes.writer import writer_node
from agent.state import GigBidState


def _fanout_analysis(state: GigBidState) -> list[Send]:
    """Parallel Send to analyst, risk, and fit — required multi-branch design."""
    payload = {"job": state.get("job"), "persona": state.get("persona"), "freelancer_id": state.get("freelancer_id")}
    return [
        Send("analyst", payload),
        Send("risk_assessor", payload),
        Send("fit_matcher", payload),
    ]


def _after_decision(state: GigBidState) -> Literal["pricing", "skip_end"]:
    if state.get("decision") == "bid":
        return "pricing"
    if state.get("decision") == "review":
        # still draft for human review, but mark review path via meta
        return "pricing"
    return "skip_end"


def _after_critic(state: GigBidState) -> Literal["writer", "compliance"]:
    critique = state.get("critique") or {}
    revisions = int(state.get("revision_count") or 0)
    if critique.get("accept") or revisions >= 2:
        return "compliance"
    return "writer"


def _after_compliance(state: GigBidState) -> Literal["prepare_approval", "blocked_end"]:
    verdict = (state.get("compliance_verdict") or {}).get("verdict")
    if verdict == "block":
        return "blocked_end"
    return "prepare_approval"


async def human_approval_node(state: GigBidState) -> dict[str, Any]:
    """LangGraph interrupt — reviewer must approve before external write."""
    pending = state.get("pending_action") or {}
    decision = interrupt(
        {
            "type": "approval_required",
            "pending_action": pending,
            "proposal_draft": state.get("proposal_draft"),
            "compliance": state.get("compliance_verdict"),
            "risk": state.get("risk_report"),
        }
    )
    # decision expected: {"approved": bool, "notes": str}
    if isinstance(decision, dict):
        approved = bool(decision.get("approved"))
        notes = str(decision.get("notes") or "")
    else:
        approved = bool(decision)
        notes = ""
    status = "approved" if approved else "rejected"
    return {"approval_status": status, "approval_notes": notes, "node_trace": ["human_approval"]}


async def skip_end_node(state: GigBidState) -> dict[str, Any]:
    return {
        "approval_status": "skipped",
        "meta": {"skip_reason": state.get("decision_reason")},
        "node_trace": ["skip_end"],
    }


async def blocked_end_node(state: GigBidState) -> dict[str, Any]:
    return {
        "approval_status": "blocked",
        "meta": {"blocked_by": state.get("compliance_verdict")},
        "node_trace": ["blocked_end"],
    }


def _build_checkpointer():
    backend = os.getenv("CHECKPOINT_BACKEND", "memory").lower()
    if backend == "sqlite":
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver

            path = os.getenv("CHECKPOINT_DB", "./data/checkpoints.db")
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            import sqlite3

            conn = sqlite3.connect(path, check_same_thread=False)
            return SqliteSaver(conn)
        except Exception:  # noqa: BLE001
            return MemorySaver()
    return MemorySaver()


def build_bid_graph(checkpointer=None):
    g = StateGraph(GigBidState)

    g.add_node("scout", scout_node)
    g.add_node("analyst", analyst_node)
    g.add_node("risk_assessor", risk_assessor_node)
    g.add_node("fit_matcher", fit_matcher_node)
    # node name cannot collide with state keys (e.g. "decision")
    g.add_node("route", decision_node)
    g.add_node("pricing", pricing_node)
    g.add_node("writer", writer_node)
    g.add_node("verify_claims", verify_claims_node)
    g.add_node("critic", critic_node)
    g.add_node("compliance", compliance_node)
    g.add_node("prepare_approval", prepare_approval_node)
    g.add_node("human_approval", human_approval_node)
    g.add_node("skip_end", skip_end_node)
    g.add_node("blocked_end", blocked_end_node)

    g.add_edge(START, "scout")
    g.add_conditional_edges("scout", _fanout_analysis, ["analyst", "risk_assessor", "fit_matcher"])
    # join: each parallel branch → route (LangGraph waits for all Sends to same target)
    g.add_edge("analyst", "route")
    g.add_edge("risk_assessor", "route")
    g.add_edge("fit_matcher", "route")

    g.add_conditional_edges("route", _after_decision, {"pricing": "pricing", "skip_end": "skip_end"})
    g.add_edge("pricing", "writer")
    g.add_edge("writer", "verify_claims")
    g.add_edge("verify_claims", "critic")
    g.add_conditional_edges("critic", _after_critic, {"writer": "writer", "compliance": "compliance"})
    g.add_conditional_edges(
        "compliance",
        _after_compliance,
        {"prepare_approval": "prepare_approval", "blocked_end": "blocked_end"},
    )
    g.add_edge("prepare_approval", "human_approval")
    g.add_edge("human_approval", END)
    g.add_edge("skip_end", END)
    g.add_edge("blocked_end", END)

    return g.compile(checkpointer=checkpointer or _build_checkpointer())


_GRAPH = None


def get_bid_graph():
    global _GRAPH
    if _GRAPH is None:
        _GRAPH = build_bid_graph()
    return _GRAPH


async def run_bid(
    job: dict[str, Any],
    *,
    persona: str = "ai_ml_engineer",
    freelancer_id: str = "fl-ai-ml",
    thread_id: str | None = None,
    approval: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Convenience runner. Pass approval to resume after interrupt."""
    graph = get_bid_graph()
    tid = thread_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": tid}}
    try:
        if approval is not None:
            from langgraph.types import Command

            result = await graph.ainvoke(Command(resume=approval), config=config)
        else:
            result = await graph.ainvoke(
                {
                    "job": job,
                    "persona": persona,
                    "freelancer_id": freelancer_id,
                    "thread_id": tid,
                    "run_id": str(uuid.uuid4()),
                    "revision_count": 0,
                    "evidence": [],
                    "errors": [],
                    "node_trace": [],
                },
                config=config,
            )
        result = dict(result or {})
    except Exception as exc:  # noqa: BLE001 — GraphInterrupt / empty channel variants
        # Pull checkpointed state so API can still show the draft + pending action
        snap = await graph.aget_state(config)
        result = dict(snap.values or {})
        result["approval_status"] = result.get("approval_status") or "pending"
        result["interrupt_error"] = str(exc)

    # If graph paused on interrupt, next nodes are non-empty
    try:
        snap = await graph.aget_state(config)
        if snap.next:
            result = {**(snap.values or {}), **result}
            result["approval_status"] = result.get("approval_status") or "pending"
            result["__interrupt__"] = True
            if snap.tasks:
                for t in snap.tasks:
                    if getattr(t, "interrupts", None):
                        result["interrupt_payload"] = [
                            getattr(i, "value", i) for i in t.interrupts
                        ]
    except Exception:  # noqa: BLE001
        pass

    result["_thread_id"] = tid
    return result
