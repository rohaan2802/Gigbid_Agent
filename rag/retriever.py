from __future__ import annotations

import os
from typing import Any

from rag.variants.factory import get_variant

_CACHE: dict[str, Any] = {}


def get_retriever(persona: str = "ai_ml_engineer", variant: str | None = None):
    variant = variant or os.getenv("RAG_VARIANT", "v2_hybrid")
    key = f"{persona}:{variant}"
    if key not in _CACHE:
        _CACHE[key] = get_variant(variant, persona=persona)
    return _CACHE[key]
