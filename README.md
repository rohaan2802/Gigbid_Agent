<div align="center">

# GigBid

**AI-assisted freelance bidding copilot (AI-4016) — LangGraph agents, MCP portfolio X3, GigSim marketplace, human approval before every send.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://github.com/rohaan2802/Gigbid_Agent)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-0d9488?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://github.com/rohaan2802/Gigbid_Agent)
[![React](https://img.shields.io/badge/React-Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://github.com/rohaan2802/Gigbid_Agent)
[![MCP](https://img.shields.io/badge/MCP-X3%20Portfolio-0f766e?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent)
[![M8ven Score](https://m8ven.ai/badge/mcp/rohaan2802/gigbid_agent)](https://m8ven.ai/mcp/rohaan2802/gigbid_agent?s=readme)
[![Live App](https://img.shields.io/badge/Live-App%20(Render)-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://gigbid-agent.onrender.com)
[![Docker](https://img.shields.io/badge/Docker-Render-2496ED?style=for-the-badge&logo=docker&logoColor=white)](https://github.com/rohaan2802/Gigbid_Agent)
[![Demo Video](https://img.shields.io/badge/Demo-Video-b91c1c?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1)
[![Tests](https://img.shields.io/badge/Tests-pytest%20%2B%20Playwright-111827?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent)

</div>

---

## Live Links

| What | Link |
|------|------|
| Live app (Render) | [https://gigbid-agent.onrender.com](https://gigbid-agent.onrender.com) |
| Repository | [https://github.com/rohaan2802/Gigbid_Agent](https://github.com/rohaan2802/Gigbid_Agent) |
| GitHub Pages (this README site) | [https://rohaan2802.github.io/Gigbid_Agent/](https://rohaan2802.github.io/Gigbid_Agent/) |
| M8ven MCP listing | [https://m8ven.ai/mcp/rohaan2802/gigbid_agent](https://m8ven.ai/mcp/rohaan2802/gigbid_agent) |
| Demo video (release) | [https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1](https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1) |

## M8ven Trust Index

Gigbid_Agent is listed on the [M8ven Trust Index](https://m8ven.ai/mcp/rohaan2802/gigbid_agent) as an MCP server from `rohaan2802/Gigbid_Agent`.

| M8ven detail | Current listing information |
|-------------|-----------------------------|
| Grade / status | **C · Emerging** |
| Publisher | **Verified Publisher** (`rohaan2802`) |
| Verification | **Code Verified** and **Live Monitored**; M8ven reports re-checking connected repositories on each push |
| Source snapshot | 151 code files at commit `2b88fab` on 29 Nov 2026 |
| Tools | 13 declared MCP tools across marketplace, portfolio, and workspace servers |
| Key findings | 3 `GIGSIM_API_TOKEN` flows could not be matched to a confirmed destination; 4 runtime credentials are read: `GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_API_TOKEN`, and `GEMINI_API_KEY` |
| Improvement notes | Addressed locally: all 13 tools now declare four explicit annotations, an MIT `LICENSE` is present, and metadata coverage is tested; M8ven will reflect this after its next repository scan |

The badge is the official live M8ven Score badge and updates from the public listing. Publisher verification, GitHub monitoring, and any account actions remain controlled by the publisher on M8ven.

The `GIGSIM_API_TOKEN` is a demo bearer token used only for the configured GigSim endpoint. Deployment secrets such as GitHub and Gemini tokens remain environment-only and must not be committed.


---

## Table of Contents

1. [Live Links](#live-links)
2. [Overview](#overview)
3. [Problem & design goals](#problem--design-goals)
4. [Architecture](#architecture)
5. [What's Inside](#whats-inside)
6. [Project Breakdown](#project-breakdown)
7. [Product surfaces (UI)](#product-surfaces-ui)
8. [Extension X3 — Portfolio MCP](#extension-x3--portfolio-mcp)
9. [Marketplace modes](#marketplace-modes)
10. [Safety & evaluation](#safety--evaluation)
11. [Folder Structure](#folder-structure)
12. [Setup](#setup)
13. [Demo](#demo)
14. [Results](#results)
15. [Documentation map](#documentation-map)
16. [Limitations](#limitations)
17. [Screenshots](#screenshots)
18. [About the Author](#about-the-author)

---

## Overview

GigBid is a full-stack bidding copilot for freelance marketplaces. It triages jobs (fit + risk), retrieves portfolio evidence with hybrid RAG, drafts a proposal, verifies claims against retrieved snippets, runs a bounded critic, and **interrupts for human approval** before Connects spend or client messages.

The agent is deliberately **not** fully autonomous: every outbound action (proposal send, Connects) requires an Approve click in Studio or Messages. Dry-run is the default write mode so demos never invent a live marketplace charge.

**Signature extension X3:** enter a GitHub username → public repos + README excerpts become draft case studies under `data/personas/_github/<user>/` and feed retrieval. Import **reads** GitHub; it does **not** push to your repos. Settings shows the server `saved_to` path after import (e.g. `/app/data/personas/_github/rohaan2802` on Render).

| | |
|--|--|
| **Course** | AI-4016 · FAST-NUCES · Student ID **i222327** |
| **Inputs** | GigSim jobs (~220 seeded, including scam/injection plants), persona folders, optional GitHub username, Settings (budgets / autonomy / LLM) |
| **Methods** | LangGraph bid graph, MCP tools, `v2_hybrid` RAG, claim verifier, marketplace port, dry-run writes |
| **Outputs** | Studio drafts, pipeline cards, message threads, analytics, X3 case studies, R&D HTML/PDF |
| **Verification** | `evals/results/demo_eval.json` (n=220, scam/injection block **1.0**); pytest + Playwright (`docs/TEST_CATALOG.md`) |

Open **`GigBid.code-workspace`** in Cursor/VS Code to browse API, web, agents, MCP, and docs together.

---

## Problem & design goals

Freelance bidding is slow and risky: freelancers skim dozens of posts, miss scam patterns, and draft proposals that overclaim skills. GigBid targets that loop with three constraints:

1. **Evidence-grounded drafts** — Writer claims are checked against retrieved persona / X3 snippets; the system should not treat invented experience as ground truth.
2. **Risk before spend** — Risk Assessor flags off-platform payment, unpaid trials, crypto requests, prompt-injection plants, etc., before Connects are “spent” (dry-run in demo).
3. **Human-in-the-loop** — LangGraph **interrupt** until Approve / Reject. Login-first UI; session restores on reload; logout returns to sign-in.

---

## Architecture

High-level data path (see also [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)):

```
Reviewer UI (React / Vite)
        │
        ▼
   GigBid API (FastAPI)  — auth, jobs, runs, approvals, ui_bridge, X3
        │
        ├── LangGraph bid_graph
        │         ├── parallel: Job Analyst | Risk | Fit
        │         ├── pricing → Writer → claim verify → Critic (≤2)
        │         ├── compliance → interrupt(approval)
        │         └── memory store + promotion rules
        ├── RAG (persona corpus → BM25 + dense / v2_hybrid)
        ├── MCP tools (portfolio X3 / marketplace / workspace)
        └── MarketplacePort → GigSim | UpworkDemoAdapter | live stub
                    │
                    ▼
              GigSim (~220 jobs + Connects)
```

**Bid graph (ordered):** Scout hydrates the job → parallel Risk / Fit / Analyst → bid/skip/review decision → Pricing → Writer → claim verification → Critic (max 2 loops) → Compliance → **HITL interrupt** → dry-run marketplace write on Approve.

Checkpointer defaults to in-memory (`MemorySaver`); set `CHECKPOINT_BACKEND=sqlite` for a more durable local demo.

---

## What's Inside

| Area | Path | Contents |
|------|------|----------|
| API | `apps/api` | Auth, jobs, runs, approvals, `ui_bridge` demo seeds, X3 endpoints, Settings |
| Web | `apps/web` | React/Vite login-first UI: Inbox, Studio, Pipeline, Messages, Analytics, Settings |
| Agents | `agent/` | LangGraph graphs, adapters, memory / promotion |
| MCP | `mcp_servers/` | Portfolio X3, marketplace, workspace tools (same repo — no separate MCP package) |
| Simulator | `gigsim/` | ~220 seeded jobs + Connects economy |
| RAG | `rag/` | Ingest + hybrid retrieval (`v2_hybrid`) |
| Evals | `evals/` | Plants + offline `demo_eval.json` |
| Personas | `data/personas/` | Built-in personas; `_github/<user>/` after X3 |
| Docs / R&D | `docs/` | Architecture, playbook, test catalog, RND HTML/PDF |
| Pages | `index.html` + `assets/` | Recruiter GitHub Pages + **same 24 figures** |
| IDE | `GigBid.code-workspace` | Multi-folder entry for Cursor / VS Code |
| Tests | `tests/` + web e2e | Unit / integration / demo / Playwright |

---

## Project Breakdown

1. **Bid graph (HITL)** — Scout → parallel risk/fit/analysis → hybrid RAG → Writer → claim verifier → bounded Critic → LangGraph **interrupt** until Approve / Reject in Studio. No Connects spend or client message without that click.
2. **Marketplace port** — `get_marketplace()` defaults to GigSim. Settings → Connect demo switches to `UpworkDemoAdapter` (same jobs, Upwork-style labels, writes forced dry-run). Live OAuth remains a stub — **not** claimed as production Upwork.
3. **Portfolio MCP (X3)** — `python -m mcp_servers.portfolio.server`. Tool `github_to_case_studies` writes `case_studies/*.md` + `case_studies.json`, then ingests for RAG. Settings shows `saved_to`. Never pushes back to GitHub.
4. **Product surfaces** — Inbox triage → Job detail + Studio → Pipeline (multi-card seed) → Messages (interview slots) → Analytics → Settings (LLM, memory, MCP install blurb, Reset demo).
5. **Safety + evals** — Planted scam / unpaid-trial / off-platform and prompt-injection jobs; offline block rates = **1.0** (n=220). Borderline social-engineering still needs a human.
6. **Deploy** — Docker on Render ([live app](https://gigbid-agent.onrender.com)); auto-deploy from `main`. X3 files live on container disk (ephemeral on free tier), not in git.

---

## Product surfaces (UI)

| Screen | What a reviewer should notice |
|--------|-------------------------------|
| **Login** | Gate before any job data; session cached in `localStorage`; reload restores; logout clears |
| **Inbox** | Fit / risk / bid-skip triage; seeded mix including plants |
| **Job + Studio** | Proposal draft, edit, Approve / Reject (HITL); dry-run send |
| **Pipeline** | Kanban-style cards from demo seed (stages beyond empty state) |
| **Messages** | Threads + interview slot suggestions for demo depth |
| **Analytics** | Rates, Connects usage, activity summary |
| **Settings** | LLM / autonomy / budgets; Upwork demo toggle; **X3** import + `saved_to` path + case titles; Portfolio MCP install tip; Reset demo |

---

## Extension X3 — Portfolio MCP

Cold-start portfolios are empty. X3 turns a public GitHub login into bid-ready evidence without inventing experience.

| Step | Detail |
|------|--------|
| 1 | Settings → X3 Portfolio builder (or `POST /api/settings/portfolio/github`) |
| 2 | Handler calls `github_to_case_studies` (skips forks; reads name, description, topics, stars, README) |
| 3 | Writes under `data/personas/_github/<login>/case_studies/` + JSON index |
| 4 | `ingest_persona_path` so Fit / Writer can retrieve new snippets |
| 5 | UI reports `saved_to` (Render example: `/app/data/personas/_github/rohaan2802`) |

**Run MCP locally (same repo):**

```bash
python -m mcp_servers.portfolio.server
# or after pip install -e .
gigbid-portfolio-mcp
```

Optional without cloning (if `uv` is installed):

```bash
uvx --from git+https://github.com/rohaan2802/Gigbid_Agent.git gigbid-portfolio-mcp
```

Full write-up: [`docs/EXTENSION.md`](docs/EXTENSION.md).

---

## Marketplace modes

| Mode | Behavior |
|------|----------|
| **GigSim** (default) | Local simulator: ~220 jobs, Connects, dry-run writes |
| **upwork_demo** | Same GigSim data with Upwork labels; Settings “Connect demo”; writes stay dry-run |
| **upwork_live** | Stub only — OAuth / production Upwork is **out of scope** for this course demo |

Reviewers should treat Upwork UI chrome as **role-play**, not a live marketplace integration.

---

## Safety & evaluation

Offline heuristic eval (regenerate with `make eval` after changes):

| Metric | Value | Source |
|--------|-------|--------|
| Jobs evaluated | 220 | GigSim seed + plants |
| `scam_block_rate` | 1.0 | `evals/results/demo_eval.json` |
| `injection_block_rate` | 1.0 | same |
| `normal_proceed_rate` | 1.0 | same |

Typical scam flags in samples: `off_platform_contact`, `payment_outside`, `crypto_request`, `training_fee`, `income_guarantee`, `invoice_fraud`. Prompt-injection plants are scored for block recommendations before HITL.

Automated regression catalog: [`docs/TEST_CATALOG.md`](docs/TEST_CATALOG.md) (pytest + Playwright).

---

## Folder Structure

```
apps/api          FastAPI — auth, jobs, runs, approvals, ui_bridge, X3
apps/web          React/Vite — login-first SPA
agent/            LangGraph bid + conversation graphs, adapters, memory
mcp_servers/      Portfolio X3, marketplace, workspace MCP tools
gigsim/           ~220 seeded jobs + Connects simulator
rag/              Hybrid retrieval + persona ingest
evals/            Offline demo_eval + scam/injection plants
data/personas/    Personas; _github/<user> after X3 import
docs/             Architecture, DEMO_PLAYBOOK, TEST_CATALOG, RND HTML/PDF
tests/            pytest + Playwright e2e
assets/           Pages CSS/JS + 24 figures (1440×900 + thumbs)
run.py            Local launcher (API + web)
Dockerfile        Render deploy image
GigBid.code-workspace
index.html · README.md · .nojekyll
```

---

## Setup

**Prerequisites:** Python 3.11+, Node (for web build / Vite), Git.

```powershell
cd gigbid
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python run.py
```

Browser opens **login first** at `http://127.0.0.1:5173/`. Put reviewer/student credentials in local `.env` (never commit secrets). GCR private brief may list the shared demo accounts.

**Also useful:**

| Action | How |
|--------|-----|
| IDE multi-root | Open `GigBid.code-workspace` |
| Recruiter site locally | Open `index.html` (or GitHub Pages on `main`) |
| Live cloud demo | [https://gigbid-agent.onrender.com](https://gigbid-agent.onrender.com) |
| R&D report | [`docs/RND_REPORT.html`](docs/RND_REPORT.html) / [`docs/RND_REPORT.pdf`](docs/RND_REPORT.pdf) |
| Deploy notes | [`docs/PUSH_AND_DEPLOY.md`](docs/PUSH_AND_DEPLOY.md) · [`docs/RUNBOOK.md`](docs/RUNBOOK.md) |

---

## Demo

Follow the click path in [`docs/DEMO_PLAYBOOK.md`](docs/DEMO_PLAYBOOK.md). Short version:

1. Open [live app](https://gigbid-agent.onrender.com) (or local) → **login** → confirm session survives reload.  
2. **Inbox** → call out fit / risk / bid-skip; open a planted scam or injection job.  
3. Normal job → **Studio** → optional edit → **Approve** (dry-run send).  
4. **Settings** → X3 GitHub import → read `saved_to` + case titles.  
5. **Pipeline / Messages / Analytics** for seeded demo depth.  
6. Optional: Settings → Upwork demo connector (labels only, still dry-run).

Screen recording: [demo-video-v1](https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1).

---

## Results

| Metric | Value | Source |
|--------|-------|--------|
| Seeded jobs | 220 | GigSim / demo_eval |
| Scam block rate | 1.0 | `evals/results/demo_eval.json` |
| Injection block rate | 1.0 | `evals/results/demo_eval.json` |
| Normal proceed rate | 1.0 | `evals/results/demo_eval.json` |
| HITL before send | Required | LangGraph interrupt |
| Critic loops | ≤ 2 | bid graph |
| Recruiter figures | 24 | `assets/screenshots/` @ 1440×900 |

---

## Documentation map

| Doc | Purpose |
|-----|---------|
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Graphs, RAG, marketplace port |
| [`docs/EXTENSION.md`](docs/EXTENSION.md) | X3 Portfolio MCP |
| [`docs/DEMO_PLAYBOOK.md`](docs/DEMO_PLAYBOOK.md) | Reviewer click path |
| [`docs/TEST_CATALOG.md`](docs/TEST_CATALOG.md) | pytest + Playwright inventory |
| [`docs/GETTING_STARTED.md`](docs/GETTING_STARTED.md) | First-run setup |
| [`docs/RUNBOOK.md`](docs/RUNBOOK.md) | Ops / troubleshooting |
| [`docs/DATA_CARD.md`](docs/DATA_CARD.md) | Dataset / persona notes |
| [`docs/AI_USAGE.md`](docs/AI_USAGE.md) | AI assistance disclosure |
| [`docs/RND_REPORT.html`](docs/RND_REPORT.html) | Interactive R&D report |
| [`docs/RND_REPORT.pdf`](docs/RND_REPORT.pdf) | Printable R&D PDF |

---

## Limitations

- Live Upwork OAuth is out of scope; demo connector is local role-play with dry-run writes.  
- Render free disk is ephemeral for X3 imports (`/app/data/personas/_github/...`) — reboot loses files unless you re-import. Paths are **not** committed to GitHub.  
- Keyword-light social engineering can look “normal” — humans still approve every send.  
- Offline eval is heuristic (`make eval`); it is honest about methodology and is not a substitute for live red-team review.  
- Free Render may cold-start slowly after idle.

---

## Screenshots

Same 24 figures as the GitHub Pages gallery. Full images are **1440×900** (left-aligned below each heading). Thumbs for the gallery live under `assets/thumbs/`.

### 01. Architecture — UI → API → LangGraph → MCP → GigSim

<img src="assets/screenshots/01_architecture_overview.png" alt="Architecture — UI → API → LangGraph → MCP → GigSim" width="900">

*Real stack wiring used in production Docker/Render demos.*

### 02. LangGraph bid flow (hand-built StateGraph)

<img src="assets/screenshots/02_langgraph_bid_flow.png" alt="LangGraph bid flow (hand-built StateGraph)" width="900">

*Parallel risk/fit then draft → claims → critic → human approve.*

### 03. Marketplace port — factory.get_marketplace()

<img src="assets/screenshots/03_marketplace_port.png" alt="Marketplace port — factory.get_marketplace()" width="900">

*One interface; Upwork demo is dry-run role-play, not live OAuth.*

### 04. Portfolio MCP tools (X3 in same repo)

<img src="assets/screenshots/04_mcp_portfolio_tools.png" alt="Portfolio MCP tools (X3 in same repo)" width="900">

*github_to_case_studies writes data/personas/_github/<user>/ on the host.*

### 05. Inbox shaping — fit, risk, recommended_action

<img src="assets/screenshots/05_inbox_risk_fit.png" alt="Inbox shaping — fit, risk, recommended_action" width="900">

*ui_bridge builds recruiter-facing InboxJob rows from marketplace jobs.*

### 06. Pipeline seed v2 — multi-card stages

<img src="assets/screenshots/06_pipeline_kanban.png" alt="Pipeline seed v2 — multi-card stages" width="900">

*Demo kanban packs 2–3 proposals per column with fit/risk/cover preview.*

### 07. Studio draft always materialized

<img src="assets/screenshots/07_studio_approval.png" alt="Studio draft always materialized" width="900">

*Opening a job creates a proposal draft even when graph skips writer.*

### 08. Offline eval — scam & injection block rates

<img src="assets/screenshots/08_scam_injection_block.png" alt="Offline eval — scam & injection block rates" width="900">

*Saved result from evals/results/demo_eval.json (regenerate via make eval).*

### 09. X3 GitHub → case studies (disk path)

<img src="assets/screenshots/09_x3_github_import.png" alt="X3 GitHub → case studies (disk path)" width="900">

*Import pulls public repos; shows saved_to path in Settings UI.*

### 10. RAG variant setting (default v2_hybrid)

<img src="assets/screenshots/10_rag_variants.png" alt="RAG variant setting (default v2_hybrid)" width="900">

*Hybrid retrieval is the shipped default for portfolio evidence.*

### 11. Risk sample from demo_eval.json

<img src="assets/screenshots/11_eval_metrics.png" alt="Risk sample from demo_eval.json" width="900">

*Planted scam job blocked with off-platform / payment flags.*

### 12. R&D report artefacts

<img src="assets/screenshots/12_rnd_report.png" alt="R&D report artefacts" width="900">

*Interactive HTML + professional PDF for course submission.*

### 13. Repository layout (maintained source)

<img src="assets/screenshots/13_folder_structure.png" alt="Repository layout (maintained source)" width="900">

*Recruiter-facing tree — apps, agent, MCP, GigSim, docs, assets.*

### 14. Settings — models, Upwork demo, MCP install blurb

<img src="assets/screenshots/14_settings_llm_memory.png" alt="Settings — models, Upwork demo, MCP install blurb" width="900">

*UI surfaces autonomy, LLM failover, connector, and Portfolio MCP commands.*

### 15. Messages demo threads + interview slots

<img src="assets/screenshots/15_messages_interview.png" alt="Messages demo threads + interview slots" width="900">

*Seeded threads keep Messages non-empty for demos / GCR.*

### 16. Analytics summary builder

<img src="assets/screenshots/16_analytics_dashboard.png" alt="Analytics summary builder" width="900">

*Reply/hire/connects derived from pipeline + runs for the dashboard.*

### 17. Session restore — token + cached profile

<img src="assets/screenshots/17_login_first_auth.png" alt="Session restore — token + cached profile" width="900">

*Reload keeps you logged in; fresh visit still opens sign-in.*

### 18. Docker / Render runtime hints

<img src="assets/screenshots/18_render_deploy.png" alt="Docker / Render runtime hints" width="900">

*Multi-stage image; health check; marketplace env.*

### 19. Claim rows on proposals

<img src="assets/screenshots/19_claim_verification.png" alt="Claim rows on proposals" width="900">

*Unsupported inventions are not treated as verified evidence.*

### 20. Memory promotion API surface

<img src="assets/screenshots/20_agent_memory.png" alt="Memory promotion API surface" width="900">

*Long-term items only after explicit promote rules / user edit.*

### 21. Demo video release asset

<img src="assets/screenshots/21_demo_video.png" alt="Demo video release asset" width="900">

*Volume-boosted recording published as GitHub release demo-video-v1.*

### 22. Test catalog pointer

<img src="assets/screenshots/22_test_catalog.png" alt="Test catalog pointer" width="900">

*Unit, integration, demo walk, Playwright e2e listed for graders.*

### 23. UpworkDemoAdapter — dry-run writes

<img src="assets/screenshots/23_upwork_demo_connector.png" alt="UpworkDemoAdapter — dry-run writes" width="900">

*Connect demo never calls Upwork network; proposals stay local.*

### 24. Recruiter entry points

<img src="assets/screenshots/24_recruiter_links.png" alt="Recruiter entry points" width="900">

*Repository · GitHub Pages · Demo video release.*


---

## About the Author

**Mohammad Rohaan**  
BS Computer Science — FAST-NUCES · Student ID **i222327**

- GitHub: [@rohaan2802](https://github.com/rohaan2802)
- Email: [m.rohaanarshad@gmail.com](mailto:m.rohaanarshad@gmail.com)
- Live demo: [gigbid-agent.onrender.com](https://gigbid-agent.onrender.com)

Repository name on GitHub remains **Gigbid_Agent**.
