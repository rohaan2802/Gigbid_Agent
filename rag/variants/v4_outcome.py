"""V4: boost evidence tied to past won proposals / strong outcomes."""

from __future__ import annotations

from typing import Any

from rag.index.vector_store import HybridIndex


class V4Outcome:
    name = "v4_outcome"

    def __init__(self, index: HybridIndex):
        self.index = index
        self._won_case_ids = set()
        for d in index.docs:
            if d.get("doc_type") == "past_proposal" and d.get("outcome") == "won":
                # extract case ids mentioned in text
                text = d.get("text") or ""
                for other in index.docs:
                    cid = other.get("case_id")
                    if cid and cid in text:
                        self._won_case_ids.add(cid)

    def search(self, query: str, k: int = 6) -> list[dict[str, Any]]:
        hits = self.index.hybrid_search(query, k=max(k * 2, 10))
        for doc in hits:
            cid = doc.get("case_id") or doc.get("id")
            if cid in self._won_case_ids:
                doc["score"] = round(float(doc.get("score") or 0) + 0.15, 4)
                doc["outcome_boost"] = True
            if doc.get("outcome") == "won":
                doc["score"] = round(float(doc.get("score") or 0) + 0.1, 4)
        hits.sort(key=lambda d: d.get("score", 0), reverse=True)
        return hits[:k]
