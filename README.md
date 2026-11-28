<div align="center">

# GigBid

**AI-assisted freelance bidding copilot (AI-4016) — LangGraph agents, MCP portfolio X3, GigSim marketplace, human approval before every send.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://github.com/rohaan2802/Gigbid_Agent)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-0d9488?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://github.com/rohaan2802/Gigbid_Agent)
[![React](https://img.shields.io/badge/React-Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)](https://github.com/rohaan2802/Gigbid_Agent)
[![MCP](https://img.shields.io/badge/MCP-X3%20Portfolio-0f766e?style=for-the-badge)](https://github.com/rohaan2802/Gigbid_Agent)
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
| GitHub Pages | [https://rohaan2802.github.io/Gigbid_Agent/](https://rohaan2802.github.io/Gigbid_Agent/) |
| Demo video (release) | [https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1](https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1) |

---

## Table of Contents

1. [Live Links](#live-links)
2. [Overview](#overview)
3. [What's Inside](#whats-inside)
4. [Project Breakdown](#project-breakdown)
5. [Folder Structure](#folder-structure)
6. [Setup](#setup)
7. [Demo](#demo)
8. [Results](#results)
9. [Limitations](#limitations)
10. [Screenshots](#screenshots)
11. [About the Author](#about-the-author)

---

## Overview

GigBid is a full-stack bidding copilot for freelance marketplaces. It triages jobs (fit + risk), retrieves portfolio evidence with hybrid RAG, drafts a proposal, verifies claims, runs a bounded critic, and **interrupts for human approval** before Connects spend or client messages.

**Signature extension X3:** enter a GitHub username → public repos + README excerpts become draft case studies under `data/personas/_github/<user>/` and feed retrieval. Import **reads** GitHub; it does **not** push to your repos. Settings shows the server `saved_to` path after import.

| | |
|--|--|
| **Inputs** | GigSim jobs (or Upwork demo connector), persona corpus, optional GitHub login, Settings budgets/autonomy |
| **Methods** | LangGraph bid graph, MCP tools, `v2_hybrid` RAG, claim verifier, dry-run marketplace writes |
| **Outputs** | Studio drafts, pipeline cards, messages, analytics, X3 case studies, R&D HTML/PDF |
| **Verification** | `evals/results/demo_eval.json` (n=220, scam/injection block 1.0); pytest + Playwright (`docs/TEST_CATALOG.md`) |

Open the IDE project file **`GigBid.code-workspace`** to browse API, web, agents, MCP, and docs together.

---

## What's Inside

| Area | Path | Contents |
|------|------|----------|
| API | `apps/api` | Auth, jobs, runs, approvals, ui_bridge, X3 |
| Web | `apps/web` | React/Vite login-first UI |
| Agents | `agent/` | LangGraph, adapters, memory |
| MCP | `mcp_servers/` | Portfolio X3, marketplace, workspace |
| Simulator | `gigsim/` | ~220 seeded jobs + connects |
| Docs / R&D | `docs/` | Architecture, playbook, RND HTML/PDF |
| Pages | `index.html` + `assets/` | Recruiter site + **same 24 figures** |
| IDE | `GigBid.code-workspace` | VS Code / Cursor multi-root style entry |
| Tests | `tests/` + web e2e | Unit / integration / demo / Playwright |

---

## Project Breakdown

1. **Bid graph (HITL)** — Scout loads the job; Risk, Fit, and Job Analyst run mostly in parallel; hybrid RAG (`v2_hybrid`) pulls persona / X3 case studies; Writer drafts; claim verifier checks snippets; Critic loops are bounded; LangGraph **interrupts** until Approve / Reject in Studio. No Connects spend or client message without that click.
2. **Marketplace port** — `get_marketplace()` defaults to GigSim. Settings → Connect demo switches to `UpworkDemoAdapter` (same underlying jobs, Upwork-style labels, writes forced dry-run). Live OAuth stays a stub and is **not** claimed as production Upwork.
3. **Portfolio MCP (X3)** — Same repo: `python -m mcp_servers.portfolio.server`. Tool `github_to_case_studies` imports public repos + README excerpts into `data/personas/_github/<user>/case_studies/` (+ JSON index), then ingests for RAG. Settings UI shows `saved_to` (e.g. `/app/data/personas/_github/rohaan2802` on Render). Import never pushes back to GitHub.
4. **Product surfaces** — Inbox triage → Job detail + Studio → Pipeline (multi-card seed) → Messages (interview slots) → Analytics (rates / Connects) → Settings (LLM, memory, MCP blurb, Reset demo). Session persists across reload; logout returns to login-first.
5. **Safety + evals** — Planted scam / unpaid-trial / off-platform and prompt-injection jobs; offline `demo_eval.json` reports scam_block_rate and injection_block_rate = **1.0** (n=220). Borderline social-engineering still needs a human.
6. **Deploy** — Docker on Render; auto-deploy from `main`. X3 files live on container disk (ephemeral on free tier), not in git.

---

## Folder Structure

```
apps/api          FastAPI auth, jobs, runs, approvals, ui_bridge, X3
apps/web          React/Vite UI (login-first, session cache)
agent/            LangGraph bid graph, adapters, memory
mcp_servers/      Portfolio X3, marketplace, workspace tools
gigsim/           ~220 seeded jobs + Connects simulator
rag/              Hybrid retrieval + ingest
evals/            Offline demo_eval + plants
data/personas/    Personas + _github/<user> after X3
docs/             Architecture, DEMO_PLAYBOOK, RND HTML/PDF
tests/            pytest + Playwright catalog
assets/           Pages CSS/JS + 24 figures (1440×900 / thumbs)
run.py · Dockerfile · GigBid.code-workspace · index.html · README.md
```

---

## Setup

```powershell
cd gigbid
pip install -e ".[dev]"
python run.py
```

Browser opens **login first** at `http://127.0.0.1:5173/`. Use reviewer/student credentials from private GCR or local `.env` (never commit secrets).

Optional: open **`GigBid.code-workspace`** in Cursor/VS Code for multi-folder browsing. Recruiter static site: open `index.html` or enable GitHub Pages on `main`.

---

## Demo

Full click path: [`docs/DEMO_PLAYBOOK.md`](docs/DEMO_PLAYBOOK.md).

1. Login → confirm session survives reload.  
2. Inbox → call out fit / risk / bid-skip; open a planted scam or injection job.  
3. Normal job → Studio → optional edit → **Approve** (dry-run send).  
4. Settings → X3 GitHub import → read `saved_to` + case titles.  
5. Pipeline / Messages / Analytics for seeded demo depth.

Video: [demo-video-v1](https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1).  
Interactive R&D: [`docs/RND_REPORT.html`](docs/RND_REPORT.html) · PDF: [`docs/RND_REPORT.pdf`](docs/RND_REPORT.pdf).

---

## Results

| Metric | Value | Source |
|--------|-------|--------|
| Seeded jobs | 220 | GigSim / demo_eval |
| Scam block | 1.0 | `evals/results/demo_eval.json` |
| Injection block | 1.0 | `evals/results/demo_eval.json` |
| HITL before send | Required | LangGraph interrupt |
| Figures (Pages/README) | 24 | `assets/screenshots/` 1440×900 |

---

## Limitations

- Live Upwork OAuth is out of scope; demo connector is local role-play with dry-run writes.  
- Render free disk is ephemeral for X3 imports (`/app/data/personas/_github/...`) — reboot loses files unless you re-import.  
- Keyword-light social engineering can look “normal” — humans still approve every send.

---

## Screenshots

Same 24 figures as the GitHub Pages gallery. Full images are **1440×900** (left-aligned below each heading).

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

Repository name on GitHub remains **Gigbid_Agent**.
