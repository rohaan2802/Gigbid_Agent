"""V8 corrective: if top hit weak, rewrite query with missing skills and retry."""

from __future__ import annotations

from typing import Any

from rag.index.vector_store import HybridIndex


class V8Corrective:
    name = "v8_corrective"

    def __init__(self, index: HybridIndex):
        self.index = index

    def search(self, query: str, k: int = 6, required_skills: list[str] | None = None) -> list[dict[str, Any]]:
        hits = self.index.hybrid_search(query, k=k)
        top = hits[0]["score"] if hits else 0.0
        if top >= 0.35 and hits:
            return hits

        skills = required_skills or []
        # infer skills from query tokens that appear in corpus skill lists
        corpus_skills = set()
        for d in self.index.docs:
            corpus_skills.update(s.lower() for s in (d.get("skills") or []))
        missing = [s for s in skills if s.lower() not in (hits[0].get("snippet") or "").lower()] if hits else skills
        if not missing:
            missing = [s for s in corpus_skills if s in query.lower()]
        rewrite = query + " " + " ".join(missing[:6]) + " case study impact"
        retry = self.index.hybrid_search(rewrite, k=k)
        for d in retry:
            d["corrected_query"] = rewrite
        return retry or hits
