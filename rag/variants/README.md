# Retrieval variants

| ID | Idea |
|----|------|
| `v0_naive` | Dense-only |
| `v1_decompose` | Query decomposition + merge |
| `v2_hybrid` | BM25 + dense (default) |
| `v3_rerank` | Hybrid + skill/title rerank |
| `v4_outcome` | Boost won-proposal linked cases |
| `v8_corrective` / `v9_corrective` | Rewrite & retry when weak |

Set `RAG_VARIANT` or `POST /api/settings`.
