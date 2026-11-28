"""V1: decompose query into skill + deliverable subqueries, merge hits."""

from __future__ import annotations

import re
from typing import Any

from rag.index.vector_store import HybridIndex


def decompose(query: str) -> list[str]:
    skills = re.findall(r"\b([A-Za-z][A-Za-z0-9.+#-]{1,20})\b", query)
    # keep unique-ish tokens longer than 2 chars
    toks = []
    for s in skills:
        sl = s.lower()
        if sl in {"with", "from", "that", "this", "need", "help", "build", "using", "and", "for"}:
            continue
        if len(s) > 2 and s not in toks:
            toks.append(s)
    sub = [query]
    if toks:
        sub.append(" ".join(toks[:8]))
    if len(toks) >= 2:
        sub.append(toks[0])
        sub.append(" ".join(toks[1:4]))
    return sub[:4]


class V1Decompose:
    name = "v1_decompose"

    def __init__(self, index: HybridIndex):
        self.index = index

    def search(self, query: str, k: int = 6) -> list[dict[str, Any]]:
        scores: dict[str, dict[str, Any]] = {}
        for sub in decompose(query):
            for doc in self.index.hybrid_search(sub, k=k):
                key = doc.get("id") or doc.get("source")
                prev = scores.get(key)
                if not prev or doc.get("score", 0) > prev.get("score", 0):
                    scores[key] = doc
        ranked = sorted(scores.values(), key=lambda d: d.get("score", 0), reverse=True)
        return ranked[:k]
