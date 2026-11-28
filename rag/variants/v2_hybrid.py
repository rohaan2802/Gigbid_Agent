"""V2: BM25 + dense hybrid (default)."""

from __future__ import annotations

from typing import Any

from rag.index.vector_store import HybridIndex


class V2Hybrid:
    name = "v2_hybrid"

    def __init__(self, index: HybridIndex):
        self.index = index

    def search(self, query: str, k: int = 6) -> list[dict[str, Any]]:
        return self.index.hybrid_search(query, k=k)
