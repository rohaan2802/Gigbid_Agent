"""V0: dense-only top-k retrieval."""

from __future__ import annotations

from typing import Any

from rag.index.vector_store import HybridIndex


class V0Naive:
    name = "v0_naive"

    def __init__(self, index: HybridIndex):
        self.index = index

    def search(self, query: str, k: int = 6) -> list[dict[str, Any]]:
        hits = self.index.dense_search(query, k=k)
        out = []
        for i, score in hits:
            doc = dict(self.index.docs[i])
            doc["score"] = round(score, 4)
            doc["snippet"] = (doc.get("text") or "")[:280]
            if doc.get("case_id"):
                doc["id"] = doc["case_id"]
            out.append(doc)
        return out
