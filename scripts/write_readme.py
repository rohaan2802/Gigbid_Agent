import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "assets" / "figures_manifest.json").read_text(encoding="utf-8"))

shots = []
for item in manifest:
    f = item["file"]
    shots.append(
        f"### {item['id']}. {item['title']}\n\n"
        f'<img src="assets/screenshots/{f}" alt="{item["title"]}" width="900">\n\n'
        f"*{item['caption']}*\n"
    )

readme = f'''<div align="center">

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

{chr(10).join(shots)}

---

## About the Author

**Mohammad Rohaan**  
BS Computer Science — FAST-NUCES · Student ID **i222327**

- GitHub: [@rohaan2802](https://github.com/rohaan2802)
- Email: [m.rohaanarshad@gmail.com](mailto:m.rohaanarshad@gmail.com)

Repository name on GitHub remains **Gigbid_Agent**.
'''

(ROOT / "README.md").write_text(readme, encoding="utf-8")
print("README bytes", (ROOT / "README.md").stat().st_size)
