"""Simple APScheduler scout — searches GigSim and queues high-fit jobs."""

from __future__ import annotations

import asyncio
import json
import os
import time
from pathlib import Path

from apscheduler.schedulers.blocking import BlockingScheduler

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "workspace" / "scout_queue.json"


async def scout_once(query: str = "python RAG FastAPI", limit: int = 10) -> dict:
    from agent.adapters import get_marketplace
    from agent.nodes.fit_matcher import fit_matcher_node
    from agent.nodes.risk_assessor import assess_risk

    mp = get_marketplace()
    jobs = await mp.search_jobs(query, limit=limit)
    persona = os.getenv("DEFAULT_PERSONA", "ai_ml_engineer")
    kept = []
    for job in jobs:
        risk = assess_risk(job)
        if risk.recommendation == "block":
            continue
        fit_state = await fit_matcher_node({"job": job, "persona": persona})
        fit = float((fit_state.get("fit_report") or {}).get("score") or 0)
        if fit >= 0.55 and risk.score <= 0.7:
            kept.append(
                {
                    "job_id": job.get("job_id"),
                    "title": job.get("title"),
                    "fit": fit,
                    "risk": risk.score,
                    "connects_cost": job.get("connects_cost"),
                    "scouted_at": time.time(),
                }
            )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    existing = []
    if OUT.exists():
        existing = json.loads(OUT.read_text(encoding="utf-8"))
    # merge by job_id
    by_id = {e["job_id"]: e for e in existing}
    for k in kept:
        by_id[k["job_id"]] = k
    merged = list(by_id.values())[-50:]
    OUT.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    return {"queued": len(kept), "total": len(merged), "path": str(OUT)}


def job_wrapper() -> None:
    print(asyncio.run(scout_once()))


def run() -> None:
    minutes = int(os.getenv("SCOUT_INTERVAL_MINUTES", "15"))
    sched = BlockingScheduler()
    sched.add_job(job_wrapper, "interval", minutes=minutes, id="scout")
    print(f"Scout worker started (every {minutes} min). Ctrl+C to stop.")
    # run once immediately
    job_wrapper()
    sched.start()


if __name__ == "__main__":
    run()
