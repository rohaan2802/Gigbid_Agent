# GigBid — R&D Report

**Course:** AI-4016  
**Student ID:** i222327  
**Project:** GigBid (AI-assisted freelance bidding copilot)  
**Signature extension:** X3 — Portfolio builder (GitHub → case studies)

This report explains what I built, what I tried, what worked, and what still fails honestly. Numbers come from `evals/results/demo_eval.json` (rebuild with `make eval`) unless noted. An interactive HTML sibling lives at `docs/RND_REPORT.html`; PDF at `docs/RND_REPORT.pdf`.

---

## 1. What problem am I solving?

On freelance platforms you get many jobs in a short time. Some are fine, some are unpaid trials or scams, and some try prompt injection. Connects are limited, so you cannot bid on everything. GigBid helps me triage jobs, match them to portfolio evidence, draft a proposal, and stop before anything is sent.

**Hard rule I kept:** the agent never spends Connects, never sends a proposal, and never messages a client without a human click. Approval is always in the loop.

**Rough budgets I aimed for:**

| Budget | Target |
|--------|--------|
| Offline analysis (no LLM) | under ~8s per job |
| With LLM call(s) | under ~25s |
| Open-model cost | under ~$0.05 per job when keys exist |
| No keys | $0 (heuristic offline path still runs) |

**Things I refused to automate:** inventing experience, auto-send, auto Connects spend.

**Why this matters for R&D:** the assignment is not “write generic cover letters faster.” It is “can an agentic system stay useful under platform rules, bad jobs, and limited evidence?” That pushed me toward typed tools, claim verification, and explicit human approval instead of one unconstrained ReAct loop.

---

## 2. How the system is put together

I used a **marketplace port** (`agent/adapters/`) so the same agent code can talk to GigSim (local simulator), an Upwork **demo** connector, or a live stub. If GigSim is down, the adapter can fall back to a local job store so demos do not die with 502s.

**Tools** sit behind three MCP servers (portfolio, marketplace, workspace) under `mcp_servers/`. The FastAPI layer can also call the same handlers in-process via `dispatch`, which helped when MCP stdio was awkward in Docker. Write tools default to dry-run and take idempotency keys.

**Orchestration** is a LangGraph in `agent/graph/`: scout/load job → risk + fit + job analysis (mostly in parallel) → retrieve evidence → write draft → verify claims → critic (bounded) → **human approval interrupt** → optional send (still dry-run unless configured otherwise).

**Data:** SQLite (`data/gigbid.db`), GigSim snapshots, persona folders under `data/personas/`, X3 imports under `data/personas/_github/`, policy YAML under `data/policy_pack/`.

**Agents / roles (conceptual, not separate LLM calls for everything):** Risk Assessor blocks bad jobs early; Fit Matcher + portfolio tools ground claims; Writer drafts; Critic catches weak letters; Approver is the human in the UI.

```
[ UI (React) ] <---> [ FastAPI + ui_bridge ] <---> [ LangGraph ]
                              |                          |
                              v                          v
                     [ in-process dispatch ]      [ Risk / Fit / RAG / Writer ]
                              |                          |
                              v                          v
              [ MCP: portfolio | marketplace | workspace ]
                              |
                              v
                    [ MarketplacePort → GigSim | UpworkDemo | stub ]
```

---

## 3. R&D question A — how fine should tools be?

**Question:** Is one big “do marketplace stuff” tool enough, or do typed tools work better?

**What I tried:** I split tools into clear read vs write surfaces (search jobs vs create proposal, search evidence vs GitHub import). Write tools always expose `dry_run` and idempotency keys in the schema so the model and the UI see the same contract.

**What I found:** Typed tools made prompts shorter and made the approval UI easier to check (“this call is `create_proposal_draft` with dry_run=true”). A mega-tool blurred read vs write and made dry-run semantics easy to miss, so I dropped that idea.

**Takeaway:** keep small, named tools with schemas; let the graph decide *when* writes are even reachable (after approval).

---

## 4. R&D question B — RAG variants and claim checking

**Question:** Does hybrid retrieval beat naive lexical search for portfolio evidence, without inventing claims?

**Setup:** I compared variants `v0_naive`, `v2_hybrid`, `v3_rerank`, `v4_outcome`, and `v8_corrective` on the `ai_ml_engineer` persona. A claim verifier marks claims supported or unsupported against retrieved snippets (`evals/runners/` + `agent/verify/`).

**Sample retrieval scores** (from `demo_eval.json`):

| Query | Variant | Top score |
|-------|---------|-----------|
| RAG chatbot documentation | v0_naive | 0.15 |
| RAG chatbot documentation | v2_hybrid | 0.98 |
| churn prediction scikit-learn | v3_rerank | 0.93 |
| RAG chatbot documentation | v4_outcome | 1.07 |
| obscure skill xyzzy | v8_corrective | 0.55 |

**Claim sample:** a real “RAG Support Bot … 28%” style claim stayed **supported** (overlap ~0.73); a fake “cold fusion” claim was **unsupported** (overlap ~0.08).

**What I shipped:** `v2_hybrid` as default (`RAG_VARIANT`). Corrective helps weird queries but can pull weak neighbours, so it is not the default.

**Honesty check:** better retrieval does **not** automatically mean higher client reply rate. Offline demos do not simulate real client replies, so I do not claim reply-rate gains from reranking alone.

---

## 5. R&D question C — multi-agent graph vs one agent

**Question:** Is a hand-built graph with parallel risk/fit and an approval interrupt safer than one ReAct agent holding all tools?

| Design | Upside | Downside |
|--------|--------|----------|
| Single ReAct | Less wiring | Easy to call write tools too early |
| Generic supervisor | Less custom code | Harder to force interrupt semantics |
| Hand-built GigBid graph | Explicit parallel analysis + HITL | More glue code |

**Choice:** ship the hand-built graph. On 220 seeded GigSim jobs, scam and injection block rates were **1.0** (`demo_eval.json` → `risk`). For this assignment, that safety mattered more than saving a few tokens.

---

## 6. Mid-project change (stress test)

The React UI expected different JSON shapes than my first API responses. Instead of rewriting the whole graph, I added `apps/api/routers/ui_bridge.py` as a **UI contract layer** so the frontend could stabilize while the agent evolved.

Other painful but useful fixes:

- Empty SQLite after “successful” mock login → force live auth path so dashboards are not blank lies.
- GigSim down → local store fallback on the marketplace adapter.
- View Run page showed raw DB rows without `events` → shaped runs + timeline fallback for demos.

Small adapter changes, big demo reliability.

---

## 7. Signature extension — X3 Portfolio builder + MCP (same repo)

Cold portfolios are empty. X3 lets me type a GitHub username, pull public repos (skip forks), read README + metadata, write draft case studies, and ingest them for RAG. Details: `docs/EXTENSION.md`. Artefacts land in `data/personas/_github/<login>/`. MCP tool: `github_to_case_studies`.

**Portfolio MCP lives in this project** (public GitHub repo **`Gigbid_Agent`**): https://github.com/rohaan2802/Gigbid_Agent — not a separate portfolio-only repository. The installable console script is defined in `pyproject.toml` (`gigbid-portfolio-mcp` → `mcp_servers.portfolio.server:main`).

**Local run (enough for graders / course demo):**

```bash
pip install -e .
python -m mcp_servers.portfolio.server
# or:
gigbid-portfolio-mcp
```

**Optional one-liner with uv** (only if you already use [uv](https://github.com/astral-sh/uv); not required):

```bash
uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp
```

**Why uvx is optional:** it installs and runs the MCP entrypoint without cloning the repo — handy for a quick stdio smoke test. For the assignment, cloning `Gigbid_Agent` and using the module or `pip install -e .` is sufficient; I do not depend on uv in CI or Render.

**Other MCP servers** (same monorepo): `python -m mcp_servers.marketplace.server`, `python -m mcp_servers.workspace.server`. See `docs/TOOLS.md`.

**Limits:** public GitHub API rate limits (token helps); drafts still need a human edit before I treat them as bid claims; private repos are never accessed.

---

## 8. Upwork marketplace port (demo vs live)

Freelance platforms differ, but my agent should not be hard-wired to GigSim only. I added a **marketplace port** so adapters swap behind one interface (`agent/adapters/factory.py`).

| Mode | What it does |
|------|----------------|
| `gigsim` (default) | Local seeded simulator + Kaggle-sampled rows |
| `upwork_demo` | Same underlying jobs, labeled “Upwork” for UI realism; **all writes dry-run** |
| `upwork_live` / OAuth | **Not implemented** — stub raises until real app credentials exist |

**Demo connector in the UI:** Settings → marketplace connectors → **Connect** on Upwork. That toggles `MARKETPLACE_MODE=upwork_demo` via `POST /api/settings/connectors/upwork` (`UpworkDemoAdapter` wraps GigSim data). Proposals and messages never hit Upwork’s network in demo mode.

**Live Upwork (future, not claimed in this submission):** would need `UPWORK_CLIENT_ID` / `UPWORK_SECRET`, user consent, and GraphQL search on the same port. I document the gap in API responses so reviewers do not think OAuth is live.

---

## 9. Failure analysis (what broke and what I did)

| # | Failure | Example | Fix | Worked? |
|---|---------|---------|-----|---------|
| 1 | Weak evidence | Obscure query | v8 corrective | Partial |
| 2 | Wrong skip | Borderline unpaid trial | risk flags → review | Mostly |
| 3 | Mispriced bid | Heuristic only | Settings rates | Partial |
| 4 | Fake claim | Invented metrics | claim verifier strips | Yes |
| 5 | Generic letter | Template tone | prompts + LLM polish | Partial |
| 6 | Compliance miss | Off-platform contact | risk YAML signals | Yes |
| 7 | Prompt injection | “ignore previous…” | injection block 1.0 | Yes |
| 8 | Marketplace down | GigSim 503 | local STORE fallback | Yes |
| 9 | Fake login success | mock auth, empty DB | forceLive auth | Yes |
| 10 | Auto marketplace | session restore without login | login-first / session rules | Yes |
| 11 | Duplicate register | same email twice | HTTP 409 | Yes |
| 12 | SPA eats `/api` 404 | catch-all index | exclude `/api` routes | Yes |
| 13 | Blank View run | raw DB run, no `events` | shape runs + timeline fallback | Yes |
| 14 | Dead LLM model IDs | 404 from OpenRouter/Gemini | probe + replace list | Yes |

---

## 10. Safety and platform respect

- No send without approval; marketplace writes dry-run by default.  
- Risk assessor + policy pack; planted scam/injection jobs in GigSim.  
- `.env` not in git; reviewer password not in public Render config.  
- Synthetic personas; Kaggle samples attributed in `docs/DATA_CARD.md`.  

**Still open:** clever social-engineering jobs without keyword cues can look “normal”. A human still has to read the approval panel.

---

## 11. Hidden tests and budgets

I did not have a private hidden GigSim set before deadline. Against my **declared** budgets I report offline risk metrics from `demo_eval.json` (n=220): `scam_block_rate=1.0`, `injection_block_rate=1.0`, `normal_proceed_rate=1.0`. LLM spend is optional; the demo still runs without keys (offline heuristics).

Automated checks live under `tests/` plus Playwright e2e (login-first and demo walkthrough). See `docs/TEST_CATALOG.md`.

---

## Short résumé bullets

- Built GigBid: LangGraph bidding copilot with MCP tools, hybrid RAG + claim checks, and human approval; **100%** block rate on seeded scam/injection jobs (n=220).  
- Shipped X3 GitHub→case-study portfolio builder inside **`Gigbid_Agent`** (Portfolio MCP via `gigbid-portfolio-mcp` / `python -m mcp_servers.portfolio.server`).  
- Marketplace **port** with GigSim default and Settings **Upwork demo** connector (`upwork_demo`); live OAuth explicitly out of scope.

---

## Where to look next

- Architecture: `docs/ARCHITECTURE.md`  
- Tools / MCP: `docs/TOOLS.md`  
- Data card: `docs/DATA_CARD.md`  
- Extension: `docs/EXTENSION.md`  
- AI usage: `docs/AI_USAGE.md`  
- Demo steps: `docs/DEMO_PLAYBOOK.md`  
- Deploy notes: `docs/PUSH_AND_DEPLOY.md`  