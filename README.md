# GigBid

> **GitHub repo name:** `Gigbid_Agent` · Push/deploy steps: [`docs/PUSH_AND_DEPLOY.md`](docs/PUSH_AND_DEPLOY.md)

Freelance bidding is mostly triage: skip the scams, match the work you can actually prove, write something specific, and don’t spend Connects on autopilot. **GigBid** is an AI-assisted bidding agent that does that loop with a human still on the approval button.

Built for the AI-4016 assignment as a portfolio / recruiter demo — not a “replace freelancers” pitch. The interesting part is the graph: parallel risk/fit/analysis, retrieval-backed claims, a bounded critic, compliance guardrails, and interrupt-before-send.

## What you can demo

- Browse a local **GigSim** marketplace (~220 seeded jobs, including scam + prompt-injection plants)
- Run a bid graph that pauses for reviewer approval before proposals or Connects spend
- Switch RAG variants (naive → hybrid → rerank → outcome → corrective)
- **X3 Portfolio builder**: GitHub account → case-study drafts for evidence
- Offline mode: no API key required — heuristics still produce a full demo path

**Demo day (what to click + what to say):** [`docs/DEMO_PLAYBOOK.md`](docs/DEMO_PLAYBOOK.md)  
**All saved tests:** [`docs/TEST_CATALOG.md`](docs/TEST_CATALOG.md)

```powershell
.\scripts\run_demo_tests.ps1   # fast pre-viva check
.\scripts\run_all_tests.ps1    # full pytest + Playwright
```

## Reviewer login

Reviewer credentials are provided **only in the private Google Classroom comment** (not published here).  
Default persona after login: `ai_ml_engineer` (Ayesha Rahman). Local env defaults live in `.env.example` as placeholders.

## Quick start (one file)

**Run this:** `run.py` (or double-click `start.bat`)

```bash
cd gigbid
pip install -e ".[dev]"
python run.py
```

It will free busy ports (kill without asking), start GigSim + API + Web, and open the browser.

## Clean regeneratable junk

```bash
python scripts/clean_temp.py          # caches, node_modules, dist, local DBs, snapshot
python scripts/clean_temp.py --deep   # also Kaggle CSV cache + X3 GitHub drafts
# or double-click clean.bat
```

| Prefer | Default port |
|--------|----------------|
| Web UI | `5173` |
| API | `8000` |
| GigSim | `8081` |

- API docs: http://localhost:8000/docs  
- GigSim docs: http://localhost:8081/docs  

```bash
make seed    # reseed GigSim + ingest default persona
make test
make eval
```

## Layout

```
apps/api          FastAPI (auth, jobs, runs, approvals, SSE, settings, X3)
apps/web          React/Vite (separate track — see apps/web/README.md)
agent/            LangGraph bid + conversation graphs, nodes, memory
rag/              ingest, hybrid index, retrieval variants, claim verify
mcp_servers/      portfolio / marketplace / workspace MCP tools
gigsim/           marketplace simulator (jobs, connects, proposals, rate limits)
data/personas     three rich synthetic freelancers
worker/           APScheduler scout
evals/            offline eval runner + results JSON
infra/            docker-compose, Dockerfiles, render.yaml
```

## Stack

Python 3.11+, FastAPI, LangGraph, Pydantic, SQLite, BM25 + hash/optional sentence-transformers embeddings.

**LLM failover:** `OPENROUTER_API_KEY` → `GEMINI_API_KEY` → offline heuristics (auto). Assignment PDFs live in `assignment-materials/`.

## Portfolio MCP (X3) — same repo

```bash
pip install -e .
python -m mcp_servers.portfolio.server   # or: gigbid-portfolio-mcp
# optional one-liner (needs uv):
uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp
```

Tools: `search_evidence`, `get_case_study`, `list_skills`, `github_to_case_studies`. Details: [`docs/TOOLS.md`](docs/TOOLS.md) · Settings UI also shows the install commands.

## Upwork connector

Marketplace is a **port**. Default is GigSim. Settings → **Connect demo** enables `upwork_demo` (same jobs, Upwork labels, dry-run writes). Live Upwork needs OAuth app credentials (`upwork_live` stub) — not claimed as a production integration.

## R&D report

- Interactive: [`docs/RND_REPORT.html`](docs/RND_REPORT.html)  
- PDF: [`docs/RND_REPORT.pdf`](docs/RND_REPORT.pdf)

## Docs

- [Getting started](docs/GETTING_STARTED.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Tools / MCP](docs/TOOLS.md)
- [Data card](docs/DATA_CARD.md)
- [Runbook](docs/RUNBOOK.md)
- [Extension X3](docs/EXTENSION.md)
- [AI usage](docs/AI_USAGE.md)

## Note on GigSim

This repo ships a **GigSim-compatible marketplace simulator** under `gigsim/`. It is the provided local marketplace for demos and tests (auth token, connects, idempotent proposals, occasional 503s, planted edge-case jobs).
