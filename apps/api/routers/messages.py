from fastapi import APIRouter, HTTPException

from agent.adapters import get_marketplace
from agent.graphs.conversation_graph import run_conversation
from apps.api.auth import CurrentUser
from apps.api.db import new_id, save_run
from apps.api.schemas.models import ApprovalRequest, MessageReplyRequest

router = APIRouter(prefix="/messages", tags=["messages"])


@router.get("")
async def list_messages(job_id: str | None = None, user=CurrentUser):
    import os

    import httpx

    base = os.getenv("GIGSIM_BASE_URL", "http://localhost:8081")
    token = os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
    params = {}
    if job_id:
        params["job_id"] = job_id
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(
            f"{base}/v1/messages",
            params=params,
            headers={"Authorization": f"Bearer {token}"},
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=502, detail=resp.text)
        return resp.json()


@router.post("/draft-reply")
async def draft_reply(body: MessageReplyRequest, user=CurrentUser):
    inbound = {
        "job_id": body.job_id,
        "thread_id": body.thread_id or f"thread-{body.job_id}",
        "body": body.inbound_body or body.body or "Can you share more on timeline?",
    }
    mp = get_marketplace()
    try:
        detail = await mp.get_job(body.job_id)
        job = detail.get("job") or detail
    except Exception:  # noqa: BLE001
        job = {"job_id": body.job_id}

    result = await run_conversation(inbound, job=job)
    run_id = new_id("msgrun")
    save_run(
        run_id,
        result.get("_thread_id") or run_id,
        body.job_id,
        user["persona"],
        result.get("approval_status") or "awaiting_approval",
        result,
    )
    return {"run_id": run_id, "thread_id": result.get("_thread_id"), "result": result}


@router.post("/approve-reply")
async def approve_reply(body: ApprovalRequest, user=CurrentUser):
    result = await run_conversation(
        {},
        thread_id=body.thread_id,
        approval={"approved": body.approved, "notes": body.notes},
    )
    sent = None
    if body.approved and body.notes != "dry_run_only":
        draft = result.get("outbound_draft") or {}
        if draft.get("job_id") and draft.get("body"):
            mp = get_marketplace()
            sent = await mp.send_message(
                {
                    "job_id": draft["job_id"],
                    "thread_id": draft.get("thread_id"),
                    "body": draft["body"],
                    "sender": "freelancer",
                },
                dry_run=False,
            )
    return {"result": result, "sent": sent}
