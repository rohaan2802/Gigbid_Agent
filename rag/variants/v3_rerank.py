"""V3: hybrid retrieve then heuristic rerank on skill overlap + title match."""

from __future__ import annotations

from typing import Any

from rag.index.vector_store import HybridIndex, _tokenize


class V3Rerank:
    name = "v3_rerank"

    def __init__(self, index: HybridIndex):
        self.index = index

    def search(self, query: str, k: int = 6) -> list[dict[str, Any]]:
        hits = self.index.hybrid_search(query, k=max(k * 3, 12))
        qtoks = set(_tokenize(query))
        for doc in hits:
            skills = {s.lower() for s in (doc.get("skills") or [])}
            title_toks = set(_tokenize(doc.get("title") or ""))
            overlap = len(qtoks & (skills | title_toks | set(_tokenize(doc.get("snippet") or ""))))
            doc["score"] = round(float(doc.get("score") or 0) + 0.05 * overlap, 4)
            if doc.get("doc_type") == "case_study":
                doc["score"] = round(doc["score"] + 0.08, 4)
        hits.sort(key=lambda d: d.get("score", 0), reverse=True)
        return hits[:k]
