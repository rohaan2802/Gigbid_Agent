from fastapi import APIRouter, HTTPException

from agent.adapters import get_marketplace
from agent.graphs.bid_graph import run_bid
from apps.api.auth import CurrentUser
from apps.api.db import get_run, list_runs, save_run
from apps.api.schemas.models import ApprovalRequest

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.get("/pending")
async def pending(user=CurrentUser):
    runs = list_runs(100)
    pending_runs = [
        r
        for r in runs
        if r.get("status") in {"awaiting_approval", "interrupted"}
        or (r.get("state") or {}).get("approval_status") == "pending"
    ]
    return {"pending": pending_runs}


@router.post("/decide")
async def decide(body: ApprovalRequest, user=CurrentUser):
    # find run by thread_id
    runs = [r for r in list_runs(200) if r.get("thread_id") == body.thread_id]
    if not runs:
        raise HTTPException(status_code=404, detail="Unknown thread_id")
    run = runs[0]
    result = await run_bid(
        run.get("state", {}).get("job") or {"job_id": run.get("job_id")},
        persona=run.get("persona") or user["persona"],
        freelancer_id=user["freelancer_id"],
        thread_id=body.thread_id,
        approval={"approved": body.approved, "notes": body.notes},
    )
    status = result.get("approval_status") or ("approved" if body.approved else "rejected")
    save_run(run["run_id"], body.thread_id, run.get("job_id") or "", run.get("persona") or "", status, result)

    submitted = None
    if body.approved and body.submit:
        pending = result.get("pending_action") or run.get("state", {}).get("pending_action") or {}
        payload = pending.get("payload") or {}
        if payload.get("job_id"):
            mp = get_marketplace()
            submitted = await mp.create_proposal(
                payload,
                idempotency_key=f"api-{body.thread_id}",
                dry_run=False,
            )
    return {"run": result, "submitted": submitted}
