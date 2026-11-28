from __future__ import annotations

import os

from rag.index.vector_store import HybridIndex
from rag.variants.v0_naive import V0Naive
from rag.variants.v1_decompose import V1Decompose
from rag.variants.v2_hybrid import V2Hybrid
from rag.variants.v3_rerank import V3Rerank
from rag.variants.v4_outcome import V4Outcome
from rag.variants.v8_corrective import V8Corrective

VARIANTS = {
    "v0_naive": V0Naive,
    "v1_decompose": V1Decompose,
    "v2_hybrid": V2Hybrid,
    "v3_rerank": V3Rerank,
    "v4_outcome": V4Outcome,
    "v8_corrective": V8Corrective,
    "v9_corrective": V8Corrective,  # alias
}


def get_variant(name: str | None = None, persona: str = "ai_ml_engineer"):
    name = name or os.getenv("RAG_VARIANT", "v2_hybrid")
    cls = VARIANTS.get(name, V2Hybrid)
    index = HybridIndex.load_persona(persona)
    return cls(index)
