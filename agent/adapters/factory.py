from __future__ import annotations

import os

from agent.adapters.gigsim_adapter import GigSimAdapter
from agent.adapters.upwork_stub import UpworkStubAdapter


def get_marketplace(mode: str | None = None):
    mode = (mode or os.getenv("MARKETPLACE_MODE", "gigsim")).lower()
    if mode == "upwork":
        return UpworkStubAdapter()
    return GigSimAdapter()
