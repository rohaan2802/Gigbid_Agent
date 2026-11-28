from fastapi import APIRouter

from apps.api.auth import CurrentUser
from apps.api.db import list_runs
from gigsim.store import STORE

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/summary")
async def summary(user=CurrentUser):
    runs = list_runs(200)
    by_status: dict[str, int] = {}
    for r in runs:
        by_status[r.get("status") or "unknown"] = by_status.get(r.get("status") or "unknown", 0) + 1

    decisions = {"bid": 0, "skip": 0, "review": 0}
    risk_blocks = 0
    for r in runs:
        st = r.get("state") or {}
        d = st.get("decision")
        if d in decisions:
            decisions[d] += 1
        if st.get("approval_status") == "blocked":
            risk_blocks += 1

    return {
        "runs": len(runs),
        "by_status": by_status,
        "decisions": decisions,
        "risk_blocks": risk_blocks,
        "gigsim_jobs": len(STORE.jobs) if STORE.jobs else None,
        "persona": user["persona"],
    }
