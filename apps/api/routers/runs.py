from __future__ import annotations

import asyncio
import json
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from agent.adapters import get_marketplace
from agent.graphs.bid_graph import get_bid_graph, run_bid
from apps.api.auth import CurrentUser
from apps.api.db import get_run, list_runs, new_id, save_run
from apps.api.schemas.models import RunBidRequest

router = APIRouter(prefix="/runs", tags=["runs"])


def _jsonable(obj: Any) -> Any:
    try:
        json.dumps(obj)
        return obj
    except TypeError:
        if isinstance(obj, dict):
            return {k: _jsonable(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [_jsonable(v) for v in obj]
        return str(obj)


@router.get("")
async def runs_list(user=CurrentUser):
    return {"runs": list_runs(50)}


@router.get("/{run_id}")
async def runs_get(run_id: str, user=CurrentUser):
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.post("/bid")
async def start_bid(body: RunBidRequest, user=CurrentUser):
    persona = body.persona or user["persona"]
    job = body.job
    if not job:
        if not body.job_id:
            raise HTTPException(status_code=400, detail="job_id or job required")
        mp = get_marketplace()
        detail = await mp.get_job(body.job_id)
        job = detail.get("job") or detail

    run_id = new_id("run")
    try:
        result = await run_bid(job, persona=persona, freelancer_id=user["freelancer_id"])
    except Exception as exc:  # noqa: BLE001 — interrupt surfaces as GraphInterrupt in some versions
        # LangGraph interrupt may raise; capture thread from message if needed
        raise HTTPException(status_code=500, detail=f"Bid run failed: {exc}") from exc

    thread_id = result.get("_thread_id")
    status = result.get("approval_status") or "completed"
    if status == "pending" or result.get("pending_action"):
        status = "awaiting_approval"
    # Interrupt leaves __interrupt__ in state depending on version
    if result.get("__interrupt__"):
        status = "awaiting_approval"
        result["approval_status"] = "pending"

    save_run(run_id, thread_id or run_id, job.get("job_id", ""), persona, status, _jsonable(result))
    return {"run_id": run_id, "thread_id": thread_id, "status": status, "result": _jsonable(result)}


@router.get("/{run_id}/stream")
async def stream_run(run_id: str, user=CurrentUser):
    """SSE: replay stored run state + heartbeat (demo-friendly)."""
    run = get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")

    async def gen():
        state = run.get("state") or {}
        trace = state.get("node_trace") or []
        for node in trace:
            payload = {"event": "node", "node": node, "run_id": run_id}
            yield f"data: {json.dumps(payload)}\n\n"
            await asyncio.sleep(0.05)
        yield f"data: {json.dumps({'event': 'status', 'status': run.get('status'), 'approval_status': state.get('approval_status')})}\n\n"
        yield f"data: {json.dumps({'event': 'done', 'run_id': run_id})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/bid/stream")
async def stream_new_bid(body: RunBidRequest, user=CurrentUser):
    """SSE while running the bid graph (node updates)."""
    persona = body.persona or user["persona"]
    job = body.job
    if not job:
        if not body.job_id:
            raise HTTPException(status_code=400, detail="job_id or job required")
        mp = get_marketplace()
        detail = await mp.get_job(body.job_id)
        job = detail.get("job") or detail

    run_id = new_id("run")
    graph = get_bid_graph()
    thread_id = new_id("thread")
    config = {"configurable": {"thread_id": thread_id}}

    async def gen():
        final = {}
        try:
            async for event in graph.astream(
                {
                    "job": job,
                    "persona": persona,
                    "freelancer_id": user["freelancer_id"],
                    "thread_id": thread_id,
                    "run_id": run_id,
                    "revision_count": 0,
                    "evidence": [],
                    "errors": [],
                    "node_trace": [],
                },
                config=config,
                stream_mode="updates",
            ):
                yield f"data: {json.dumps({'event': 'update', 'data': _jsonable(event)})}\n\n"
                if isinstance(event, dict):
                    for v in event.values():
                        if isinstance(v, dict):
                            final.update(v)
        except Exception as exc:  # noqa: BLE001
            # likely interrupt
            yield f"data: {json.dumps({'event': 'interrupt', 'detail': str(exc)})}\n\n"

        # load state snapshot
        try:
            snap = await graph.aget_state(config)
            values = dict(snap.values or {})
            final = {**final, **values}
        except Exception:  # noqa: BLE001
            pass

        status = final.get("approval_status") or "completed"
        if final.get("pending_action") and status == "pending":
            status = "awaiting_approval"
        if getattr(snap, "next", None) if "snap" in dir() else None:
            status = "awaiting_approval"

        save_run(run_id, thread_id, job.get("job_id", ""), persona, status, _jsonable(final))
        yield f"data: {json.dumps({'event': 'done', 'run_id': run_id, 'thread_id': thread_id, 'status': status})}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
