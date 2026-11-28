from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
WEB_DIST = ROOT / "apps" / "web" / "dist"
load_dotenv(ROOT / ".env")

from apps.api.db import init_db  # noqa: E402
from apps.api.routers import analytics, approvals, auth, jobs, messages, proposals, runs, settings  # noqa: E402
from apps.api.routers import ui_bridge  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    # warm persona index for default reviewer
    try:
        from rag.ingest.loaders import ingest_persona

        ingest_persona(os.getenv("DEFAULT_PERSONA", "ai_ml_engineer"))
    except Exception:  # noqa: BLE001
        pass
    # Ensure GigSim STORE matches local demo depth (jobs + messages) on Render too
    try:
        from gigsim.bootstrap import ensure_gigsim_ready

        ensure_gigsim_ready(min_jobs=200, min_messages=20)
    except Exception:  # noqa: BLE001
        pass
    yield


app = FastAPI(
    title="GigBid API",
    version="0.1.0",
    description="AI-assisted freelance bidding agent — AI-4016 portfolio demo",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# UI-shaped routes first (apps/web client contract)
app.include_router(ui_bridge.router)
app.include_router(auth.router, prefix="/api")
app.include_router(jobs.router, prefix="/api")
app.include_router(proposals.router, prefix="/api")
app.include_router(approvals.router, prefix="/api")
app.include_router(messages.router, prefix="/api")
app.include_router(runs.router, prefix="/api")
app.include_router(analytics.router, prefix="/api")
app.include_router(settings.router, prefix="/api")

# Embed GigSim in the same process for single-service Render deploys
try:
    from gigsim.app import app as gigsim_app

    app.mount("/gigsim", gigsim_app)
except Exception:  # noqa: BLE001
    pass


@app.get("/health")
async def health():
    payload: dict = {"status": "ok", "service": "gigbid-api"}
    try:
        from gigsim.bootstrap import ensure_gigsim_ready
        from gigsim.store import STORE

        ready = ensure_gigsim_ready(min_jobs=200, min_messages=20)
        payload["gigsim"] = {
            "jobs": len(STORE.jobs),
            "messages": len(STORE.messages),
            "clients": len(STORE.clients),
            "ready": ready,
        }
    except Exception as exc:  # noqa: BLE001
        payload["gigsim"] = {"error": str(exc)}
    return payload


@app.get("/api")
async def api_root():
    return {
        "service": "GigBid",
        "docs": "/docs",
        "health": "/health",
        "gigsim": "/gigsim/docs",
        "reviewer": "reviewer@gigbid.local",
    }


# Serve built React app when present (Render / production)
if WEB_DIST.exists():
    assets = WEB_DIST / "assets"
    if assets.exists():
        app.mount("/assets", StaticFiles(directory=assets), name="web-assets")

    @app.get("/{full_path:path}")
    async def spa(full_path: str):
        # Never swallow API / GigSim / docs with the SPA shell
        first = (full_path or "").split("/", 1)[0].lower()
        if first in {"api", "gigsim", "docs", "redoc", "openapi.json", "health"}:
            from fastapi import HTTPException

            raise HTTPException(status_code=404, detail="Not found")
        candidate = WEB_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        # Always serve login shell for client routes (auth is client-side)
        return FileResponse(WEB_DIST / "index.html")
else:

    @app.get("/")
    async def root():
        return {
            "service": "GigBid",
            "docs": "/docs",
            "health": "/health",
            "gigsim": "/gigsim/docs",
            "reviewer": "reviewer@gigbid.local",
            "hint": "Build apps/web (npm run build) to serve the UI from this process.",
        }


def run() -> None:
    import uvicorn

    uvicorn.run(
        "apps.api.main:app",
        host=os.getenv("APP_HOST", "0.0.0.0"),
        port=int(os.getenv("APP_PORT", "8000")),
        reload=os.getenv("APP_ENV", "development") == "development",
    )


if __name__ == "__main__":
    run()
