from __future__ import annotations

import os

from agent.adapters.gigsim_adapter import GigSimAdapter
from agent.adapters.upwork_stub import UpworkDemoAdapter, UpworkStubAdapter


def get_marketplace(mode: str | None = None):
    """Resolve marketplace adapter.

    Modes:
      - gigsim (default): local GigSim simulator
      - upwork_demo / upwork: GigSim-backed Upwork-labeled demo connector
        (safe dry-run; no live Upwork OAuth)
      - upwork_live: hard stub until OAuth client credentials exist
    """
    if mode is None:
        try:
            from apps.api.db import get_setting

            mode = get_setting("marketplace", None)
        except Exception:  # noqa: BLE001
            mode = None
    mode = (mode or os.getenv("MARKETPLACE_MODE", "gigsim")).lower().strip()
    if mode in {"upwork", "upwork_demo"}:
        return UpworkDemoAdapter()
    if mode in {"upwork_live", "upwork_oauth"}:
        return UpworkStubAdapter()
    return GigSimAdapter()
