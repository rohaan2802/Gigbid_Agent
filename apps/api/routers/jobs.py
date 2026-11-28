from fastapi import APIRouter, HTTPException, Query

from agent.adapters import get_marketplace
from apps.api.auth import CurrentUser

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
async def list_jobs(
    q: str = "",
    skill: str | None = None,
    limit: int = Query(default=25, le=100),
    user=CurrentUser,
):
    mp = get_marketplace()
    try:
        jobs = await mp.search_jobs(q or "python", limit=limit, skill=skill)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=502, detail=f"GigSim unavailable: {exc}") from exc
    return {"jobs": jobs, "count": len(jobs)}


@router.get("/{job_id}")
async def job_detail(job_id: str, user=CurrentUser):
    mp = get_marketplace()
    try:
        return await mp.get_job(job_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=404, detail=str(exc)) from exc
