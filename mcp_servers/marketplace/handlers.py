from __future__ import annotations

from typing import Any

from agent.adapters import get_marketplace
from mcp_servers.common import IDEMPOTENCY, audit


async def search_jobs(query: str, limit: int = 20, skill: str | None = None) -> dict[str, Any]:
    mp = get_marketplace()
    jobs = await mp.search_jobs(query, limit=limit, skill=skill)
    return {"jobs": jobs, "count": len(jobs)}


async def get_job(job_id: str) -> dict[str, Any]:
    mp = get_marketplace()
    return await mp.get_job(job_id)


async def get_connects(freelancer_id: str = "fl-ai-ml") -> dict[str, Any]:
    mp = get_marketplace()
    return await mp.get_connects_balance(freelancer_id)


async def create_proposal_draft(
    job_id: str,
    cover_letter: str,
    bid_amount: float,
    freelancer_id: str = "fl-ai-ml",
    screening_answers: list[str] | None = None,
    idempotency_key: str | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    key = idempotency_key or f"mcp-{job_id}-{freelancer_id}-{int(bid_amount)}"
    if key in IDEMPOTENCY and not dry_run:
        return {**IDEMPOTENCY[key], "idempotent_replay": True}

    mp = get_marketplace()
    result = await mp.create_proposal(
        {
            "job_id": job_id,
            "freelancer_id": freelancer_id,
            "cover_letter": cover_letter,
            "bid_amount": bid_amount,
            "screening_answers": screening_answers or [],
        },
        idempotency_key=key,
        dry_run=dry_run,
    )
    if not dry_run:
        IDEMPOTENCY[key] = result
    return result


async def send_message(
    job_id: str,
    body: str,
    thread_id: str | None = None,
    dry_run: bool = True,
) -> dict[str, Any]:
    mp = get_marketplace()
    return await mp.send_message(
        {"job_id": job_id, "body": body, "thread_id": thread_id, "sender": "freelancer"},
        dry_run=dry_run,
    )


async def dispatch(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        fn = {
            "search_jobs": search_jobs,
            "get_job": get_job,
            "get_connects": get_connects,
            "create_proposal_draft": create_proposal_draft,
            "send_message": send_message,
        }.get(tool)
        if not fn:
            result = {"error": f"unknown tool {tool}"}
        else:
            result = await fn(**arguments)
        audit("marketplace", tool, arguments, result if isinstance(result, dict) else {"value": result})
        return result if isinstance(result, dict) else {"result": result}
    except Exception as exc:  # noqa: BLE001
        audit("marketplace", tool, arguments, error=str(exc))
        return {"error": str(exc)}
