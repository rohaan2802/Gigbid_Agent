"""Ensure GigSim STORE is populated the same way locally and on Render."""

from __future__ import annotations

from typing import Any


def ensure_gigsim_ready(
    *,
    min_jobs: int = 200,
    min_messages: int = 20,
    force: bool = False,
) -> dict[str, Any]:
    """Load snapshot or reseed so Inbox / Messages / Jobs match demo expectations.

    Local `run.py` often talks to a live GigSim on :8081 that already has a fat
    snapshot. Render is single-process and frequently has an empty STORE until
    this runs — without it the UI falls back to thin demo-only lists.
    """
    from gigsim.seed import run_seed
    from gigsim.store import STORE

    if force:
        info = run_seed(force=True)
        return {
            "ok": True,
            "forced": True,
            "jobs": len(STORE.jobs),
            "messages": len(STORE.messages),
            "seed": info,
        }

    if not STORE.jobs:
        STORE.load()

    needs = (
        len(STORE.jobs) < min_jobs
        or len(STORE.messages) < min_messages
        or not STORE.jobs
    )
    if needs:
        info = run_seed(force=True)
        return {
            "ok": True,
            "forced": True,
            "jobs": len(STORE.jobs),
            "messages": len(STORE.messages),
            "seed": info,
        }

    return {
        "ok": True,
        "forced": False,
        "jobs": len(STORE.jobs),
        "messages": len(STORE.messages),
        "clients": len(STORE.clients),
    }
