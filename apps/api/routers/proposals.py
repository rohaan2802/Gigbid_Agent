from fastapi import APIRouter

from agent.adapters import get_marketplace
from apps.api.auth import CurrentUser
from apps.api.db import _conn

router = APIRouter(prefix="/proposals", tags=["proposals"])


@router.get("")
async def list_proposals(user=CurrentUser):
    mp = get_marketplace()
    try:
        # GigSim list via httpx directly through adapter search isn't enough —
        # use marketplace MCP handler style
        import httpx
        import os

        base = os.getenv("GIGSIM_BASE_URL", "http://localhost:8081")
        token = os.getenv("GIGSIM_API_TOKEN", "gigsim-demo-token")
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.get(
                f"{base}/v1/proposals",
                params={"freelancer_id": user["freelancer_id"]},
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code == 200:
                return resp.json()
    except Exception:  # noqa: BLE001
        pass
    conn = _conn()
    rows = conn.execute("SELECT * FROM proposals ORDER BY created_at DESC LIMIT 100").fetchall()
    conn.close()
    return {"proposals": [dict(r) for r in rows]}
