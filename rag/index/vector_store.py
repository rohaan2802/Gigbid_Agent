"""BM25 + dense (hash or sentence-transformers) hybrid index."""

from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parents[2]


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_+#.-]+", text.lower())


def hash_embed(text: str, dim: int = 256) -> np.ndarray:
    vec = np.zeros(dim, dtype=np.float32)
    for tok in _tokenize(text):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        vec[h % dim] += 1.0
        vec[(h // dim) % dim] += 0.5
    norm = np.linalg.norm(vec) or 1.0
    return vec / norm


def embed_texts(texts: list[str], backend: str | None = None) -> np.ndarray:
    import os

    backend = backend or os.getenv("EMBEDDING_BACKEND", "hash")
    if backend == "sentence-transformers":
        try:
            from sentence_transformers import SentenceTransformer

            model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
            model = SentenceTransformer(model_name)
            return np.asarray(model.encode(texts, normalize_embeddings=True), dtype=np.float32)
        except Exception:  # noqa: BLE001
            pass
    return np.vstack([hash_embed(t) for t in texts])


class HybridIndex:
    def __init__(self, docs: list[dict[str, Any]] | None = None):
        self.docs: list[dict[str, Any]] = docs or []
        self.bm25: BM25Okapi | None = None
        self.vectors: np.ndarray | None = None
        if self.docs:
            self.build(self.docs)

    def build(self, docs: list[dict[str, Any]]) -> None:
        self.docs = docs
        corpus = [_tokenize(d.get("text") or "") for d in docs]
        self.bm25 = BM25Okapi(corpus) if corpus else None
        texts = [d.get("text") or "" for d in docs]
        self.vectors = embed_texts(texts) if texts else None

    @classmethod
    def load_persona(cls, persona: str) -> "HybridIndex":
        path = ROOT / "data" / "index" / persona / "documents.json"
        if not path.exists():
            from rag.ingest.loaders import ingest_persona

            docs = ingest_persona(persona)
        else:
            docs = json.loads(path.read_text(encoding="utf-8"))
        return cls(docs)

    def bm25_search(self, query: str, k: int = 8) -> list[tuple[int, float]]:
        if not self.bm25 or not self.docs:
            return []
        scores = self.bm25.get_scores(_tokenize(query))
        idxs = np.argsort(scores)[::-1][:k]
        return [(int(i), float(scores[i])) for i in idxs if scores[i] > 0]

    def dense_search(self, query: str, k: int = 8) -> list[tuple[int, float]]:
        if self.vectors is None or not len(self.docs):
            return []
        q = embed_texts([query])[0]
        sims = self.vectors @ q
        idxs = np.argsort(sims)[::-1][:k]
        return [(int(i), float(sims[i])) for i in idxs]

    def hybrid_search(self, query: str, k: int = 6, alpha: float = 0.55) -> list[dict[str, Any]]:
        """alpha weights dense; (1-alpha) BM25 after min-max norm."""
        bm = dict(self.bm25_search(query, k=k * 3))
        de = dict(self.dense_search(query, k=k * 3))
        keys = set(bm) | set(de)

        def norm(d: dict[int, float]) -> dict[int, float]:
            if not d:
                return {}
            vals = list(d.values())
            lo, hi = min(vals), max(vals)
            if hi - lo < 1e-9:
                return {i: 1.0 for i in d}
            return {i: (v - lo) / (hi - lo) for i, v in d.items()}

        bm_n, de_n = norm(bm), norm(de)
        scored = []
        for i in keys:
            score = alpha * de_n.get(i, 0.0) + (1 - alpha) * bm_n.get(i, 0.0)
            scored.append((i, score))
        scored.sort(key=lambda x: x[1], reverse=True)
        out = []
        for i, score in scored[:k]:
            doc = dict(self.docs[i])
            doc["score"] = round(score, 4)
            doc["snippet"] = (doc.get("text") or "")[:280]
            # normalize id for evidence to case id when present
            if doc.get("case_id"):
                doc["id"] = doc["case_id"]
            out.append(doc)
        return out
