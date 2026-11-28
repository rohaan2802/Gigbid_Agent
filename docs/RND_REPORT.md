# GigBid — R&D Report (AI-4016)

**Student:** i222327 · **Course:** AI-4016 · **Product:** GigBid (freelancer bidding copilot)  
**Extension:** X3 Portfolio builder (GitHub → case studies)  
**Evidence root:** `evals/results/demo_eval.json` (regenerate with `make eval`)

> Engineering design review. Claims below cite results files, code paths, or tests. Negative / offline-honest results are preferred over unmeasured claims.

---

## 1. Problem and constraints

Freelance bidding is triage under budget: skip scams and prompt-injection plants, match work you can evidence, draft a specific proposal, and never spend Connects without a human. GigBid automates analysis and drafting; **submit / message / Connects spend always go through `interrupt()`-style approval**.

**Budgets (declared):** p95 analysis path target &lt; 8 s offline heuristic / &lt; 25 s with LLM; cost target &lt; $0.05 per analysed job on open-router “open” profile when keys exist; $0 offline.

**Must never automate:** final proposal send, client message send, Connects spend, inventing experience.

---

## 2. Architecture

**Marketplace port** (`agent/adapters/`) — GigSim HTTP with **local STORE fallback** so demos/tests survive when the simulator process is down. Upwork stub shares the same port shape.

**MCP surface** — Portfolio / Marketplace / Workspace servers (`mcp_servers/`), schemas in `docs/TOOLS.md`. Writes default `dry_run=true` + idempotency keys.

**LangGraph bid path** — parallel risk / fit / analysis → retrieval → writer → claim verify → critic (bounded) → approval interrupt → optional send.

**Stores** — SQLite `data/gigbid.db` (users, runs, settings); GigSim snapshot; persona corpus under `data/personas/`; X3 imports under `data/personas/_github/`.

**Why agents exist:** Risk Assessor blocks unsafe jobs before spend; Fit Matcher + Portfolio tools ground claims; Writer drafts; Critic bounds loops; Approver is the human gate.

---

## 3. R&D question A — tool granularity

**Hypothesis:** Coarse “do_marketplace” tools reduce selection accuracy vs typed read/write tools with schemas.

**Setup:** Three MCP servers with explicit tools (search/get vs draft/send). Offline dispatch mirrors the same names for API mode.

**Results (design evidence):** Marketplace write tools require idempotency + dry-run; Portfolio exposes `search_evidence` separately from `github_to_case_studies` (X3). See `docs/TOOLS.md`.

**Conclusion:** Typed tools kept agent prompts shorter and made approval payloads inspectable. A merged mega-tool was rejected because dry-run / idempotency annotations become ambiguous.

---

## 4. R&D question B — RAG variants and claims

**Hypothesis:** Hybrid retrieval raises useful top-hit score vs naive lexical for RAG-style queries without inventing unsupported claims.

**Setup:** Variants `v0_naive`, `v2_hybrid`, `v3_rerank`, `v4_outcome`, `v8_corrective` on persona `ai_ml_engineer`. Claim verifier labels supported / unsupported against evidence snippets.

**Results** (`evals/results/demo_eval.json` → `retrieval` / `claims`):

| Query | Variant | Top score |
|-------|---------|-----------|
| RAG chatbot documentation | v0_naive | 0.15 |
| RAG chatbot documentation | v2_hybrid | 0.98 |
| churn prediction scikit-learn | v3_rerank | 0.93 |
| RAG chatbot documentation | v4_outcome | 1.07 |
| obscure skill xyzzy | v8_corrective | 0.55 |

Claim check sample: supported “RAG Support Bot … 28%” vs unsupported “cold fusion …” → `unsupported_count=1`, `supported_count=1`.

**Shipped choice:** `v2_hybrid` (env `RAG_VARIANT`) — strong lift on realistic queries; corrective kept for obscure misses but not default (can surface weak neighbours).

**Where retrieval ≠ reply rate:** Offline heuristic bids do not simulate client reply; we do not claim reply-rate gains from rerank alone.

---

## 5. R&D question C — multi-agent vs single agent

**Hypothesis:** A hand-built graph with parallel risk/fit and approval interrupt is safer than one ReAct agent with all tools, at modest latency cost.

**Comparison (engineering, not live A/B reply rates):**

| Design | Strength | Weakness |
|--------|----------|----------|
| Single ReAct | Simple | Easy to call write tools early |
| Prebuilt supervisor | Less code | Harder to enforce interrupt semantics |
| Hand-built GigBid graph | Explicit parallel analysis + HITL | More wiring |

**Conclusion:** Ship the hand-built graph. Safety (scam/injection block rates **1.0** on 220 seeded jobs — `demo_eval.json` → `risk`) matters more than token thrift for this assignment.

---

## 6. Change request (design stress)

Late UI contract mismatch (React client vs API shapes) was absorbed by `apps/api/routers/ui_bridge.py` without rewriting the graph. Auth empty-DB issue fixed by real register + no silent mock auth. **Local marketplace fallback** avoided 502s when GigSim was down — small adapter change, large demo reliability gain.

---

## 7. Signature extension — X3 Portfolio builder

Documented in `docs/EXTENSION.md`. Public GitHub login → README/metadata → markdown case studies → RAG ingest. Measured by: artefacts under `data/personas/_github/<login>/` and MCP tool `github_to_case_studies`. Limits: public API rate limits; drafts need human edit before bid claims.

---

## 8. Failure analysis (taxonomy ≥ 10)

| # | Failure class | Example / signal | Fix tried | Worked? |
|---|---------------|------------------|-----------|---------|
| 1 | Missed evidence | Obscure query weak hits | v8 corrective | Partial |
| 2 | Wrong skip | Unpaid trial borderline | risk flags + review | Yes (review) |
| 3 | Mispriced | Rate heuristics only | Settings rates | Partial |
| 4 | Unsupported claim | Invented metrics | claim verify strip | Yes |
| 5 | Generic opening | Template tone | persona prompts | Partial |
| 6 | Compliance miss | Off-platform WhatsApp | risk signals YAML | Yes |
| 7 | Injection | “ignore previous…” | injection block 1.0 | Yes |
| 8 | Tool error | GigSim 503 / down | local STORE fallback | Yes |
| 9 | Auth mock lie | UI success, empty DB | forceLive auth | Yes |
| 10 | Session restore | Marketplace without login | login-first wipe | Yes |
| 11 | Duplicate account | Re-register same email | HTTP 409 | Yes |
| 12 | SPA swallow API 404 | Catch-all index.html | exclude `/api` | Yes |

---

## 9. Safety and platform respect

- No send without approval; marketplace writes dry-run by default.  
- Risk assessor + policy pack; planted scam/injection jobs in GigSim.  
- No secrets in git (`.env` gitignored); reviewer password **not** in public Render yaml (`sync: false`).  
- Synthetic personas; Kaggle samples attributed in `docs/DATA_CARD.md`.  
**Still gets through:** sophisticated social-engineering jobs without keyword cues; human must read the approval panel.

---

## 10. Hidden-test / budget honesty

Hidden GigSim jobs were not available pre-deadline. Against **declared** budgets we report offline risk metrics from `demo_eval.json` (n=220): scam_block_rate=1.0, injection_block_rate=1.0, normal_proceed_rate=1.0. LLM cost on open profile is optional; demos run keyless.

**Automated regression:** `tests/` (77+ cases) + Playwright e2e including login-first and demo walkthrough — see `docs/TEST_CATALOG.md`.

---

## Résumé bullet (two lines)

- Built GigBid: LangGraph bidding copilot with MCP tools, hybrid RAG + claim verification, and HITL approval; **100%** block rate on seeded scam/injection jobs (n=220, `evals/results/demo_eval.json`).  
- Shipped X3 GitHub→case-study portfolio builder and a login-gated React/FastAPI demo with GigSim marketplace fallback.

---

## Appendix pointers

- Architecture: `docs/ARCHITECTURE.md`  
- Tools: `docs/TOOLS.md`  
- Data: `docs/DATA_CARD.md`  
- Extension: `docs/EXTENSION.md`  
- AI usage: `docs/AI_USAGE.md`  
- Demo: `docs/DEMO_PLAYBOOK.md`  
- Deploy: `infra/render.yaml`  
