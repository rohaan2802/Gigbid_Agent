from __future__ import annotations

from typing import Any

from agent.adapters import get_marketplace
from agent.state import GigBidState


async def scout_node(state: GigBidState) -> dict[str, Any]:
    """Fetch / refresh job details from marketplace if only an id is present."""
    job = dict(state.get("job") or {})
    job_id = job.get("job_id")
    if job_id and (not job.get("description") or not job.get("required_skills")):
        try:
            mp = get_marketplace()
            detail = await mp.get_job(job_id)
            job = {**job, **(detail.get("job") or detail)}
            if detail.get("client"):
                job["client"] = detail["client"]
        except Exception as exc:  # noqa: BLE001 — keep graph alive offline
            return {"job": job, "errors": [f"scout:{exc}"], "node_trace": ["scout"]}
    return {"job": job, "node_trace": ["scout"]}
