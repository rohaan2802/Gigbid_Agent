"""Assemble root index.html for GitHub Pages."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
manifest = json.loads((ROOT / "assets" / "figures_manifest.json").read_text(encoding="utf-8"))

shots = []
for item in manifest:
    f = item["file"]
    shots.append(
        f"""<figure class="shot" data-cat="{item['category']}" data-full="assets/screenshots/{f}">
  <button type="button" aria-label="Open {item['title']}">
    <div class="thumb"><img src="assets/thumbs/{f}" alt="{item['title']}" width="960" height="600" loading="lazy"></div>
  </button>
  <figcaption>{item['title']}<span>{item['caption']}</span></figcaption>
</figure>"""
    )
gallery = "\n".join(shots)

html = f"""<!DOCTYPE html>
<html lang="en" data-theme="light">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#eef6f4">
  <meta name="description" content="GigBid — AI-assisted freelance bidding copilot. LangGraph, MCP X3, GigSim, human approval.">
  <title>GigBid · AI Bidding Copilot</title>
  <link rel="icon" href="assets/favicon.png" type="image/png" sizes="64x64">
  <link rel="icon" href="assets/favicon-32.png" type="image/png" sizes="32x32">
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="apple-touch-icon" href="assets/apple-touch-icon.svg">
  <link rel="stylesheet" href="assets/css/style.css">
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <header class="nav">
    <div class="container nav-inner">
      <a class="brand" href="#top"><span class="brand-logo">GB</span> GigBid</a>
      <button class="icon-btn menu-btn" id="menu-toggle" type="button" aria-expanded="false" aria-controls="nav-links" aria-label="Open menu">
        <svg class="icon-open" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h16"/></svg>
        <svg class="icon-close" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M6 6l12 12M18 6L6 18"/></svg>
      </button>
      <ul class="nav-links" id="nav-links">
        <li><a href="#links">Links</a></li>
        <li><a href="#overview">Overview</a></li>
        <li><a href="#inside">Inside</a></li>
        <li><a href="#breakdown">Breakdown</a></li>
        <li><a href="#structure">Structure</a></li>
        <li><a href="#setup">Setup</a></li>
        <li><a href="#demo">Demo</a></li>
        <li><a href="#gallery">Gallery</a></li>
        <li><a href="#results">Results</a></li>
        <li><a href="#limits">Limits</a></li>
        <li><a href="#author">Author</a></li>
      </ul>
      <button class="icon-btn theme-btn" id="theme-toggle" type="button" aria-label="Switch to dark theme">
        <svg class="moon" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M21 14.3A9 9 0 1110.7 3 7.2 7.2 0 0021 14.3z"/></svg>
        <svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></svg>
      </button>
    </div>
  </header>

  <main id="main">
    <section class="hero" id="top">
      <div class="container reveal">
        <span class="eyebrow">AI-4016 · FAST-NUCES · i222327</span>
        <h1>GigBid</h1>
        <p class="lead">AI-assisted freelance bidding copilot: triage jobs, ground proposals in portfolio evidence, block scams/injection, and require human approval before any send.</p>
        <div class="badges">
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="Python" src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="LangGraph" src="https://img.shields.io/badge/LangGraph-Multi--Agent-0d9488?style=for-the-badge"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-009688?style=for-the-badge&logo=fastapi&logoColor=white"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="React" src="https://img.shields.io/badge/React-Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="MCP" src="https://img.shields.io/badge/MCP-Portfolio%20X3-0f766e?style=for-the-badge"></a>
          <a href="https://gigbid-agent.onrender.com"><img alt="Live App" src="https://img.shields.io/badge/Live-App%20(Render)-46E3B7?style=for-the-badge&logo=render&logoColor=black"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="Docker" src="https://img.shields.io/badge/Docker-Render-2496ED?style=for-the-badge&logo=docker&logoColor=white"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1"><img alt="Demo" src="https://img.shields.io/badge/Demo-Video-b91c1c?style=for-the-badge"></a>
          <a href="https://github.com/rohaan2802/Gigbid_Agent"><img alt="Tests" src="https://img.shields.io/badge/Tests-pytest%20%2B%20Playwright-111827?style=for-the-badge"></a>
        </div>
        <div class="cta">
          <a class="btn btn-primary" href="https://gigbid-agent.onrender.com" target="_blank" rel="noopener">Open live app</a>
          <a class="btn btn-ghost" href="https://github.com/rohaan2802/Gigbid_Agent">Open repository</a>
          <a class="btn btn-ghost" href="#gallery">Browse gallery</a>
          <a class="btn btn-ghost" href="https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1">Watch demo video</a>
        </div>
        <div class="stats">
          <div class="stat"><b>220</b><span>GigSim seed jobs</span></div>
          <div class="stat"><b>1.0</b><span>scam / injection block</span></div>
          <div class="stat"><b>HITL</b><span>before every send</span></div>
          <div class="stat"><b>X3</b><span>GitHub → case studies</span></div>
        </div>
      </div>
    </section>

    <section id="links">
      <div class="container reveal">
        <h2>Live Links</h2>
        <p class="sub">Primary HTTPS entry points for reviewers.</p>
        <div class="table-wrap">
          <table>
            <thead><tr><th>What</th><th>Link</th></tr></thead>
            <tbody>
              <tr><td>Live app (Render)</td><td><a href="https://gigbid-agent.onrender.com">https://gigbid-agent.onrender.com</a></td></tr>
              <tr><td>Repository</td><td><a href="https://github.com/rohaan2802/Gigbid_Agent">https://github.com/rohaan2802/Gigbid_Agent</a></td></tr>
              <tr><td>GitHub Pages</td><td><a href="https://rohaan2802.github.io/Gigbid_Agent/">https://rohaan2802.github.io/Gigbid_Agent/</a></td></tr>
              <tr><td>Demo video (release)</td><td><a href="https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1">https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1</a></td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section id="overview">
      <div class="container reveal">
        <h2>Overview</h2>
        <p class="sub">GigBid is a full-stack AI bidding copilot for freelance marketplaces. It ranks jobs by fit and risk, retrieves portfolio evidence, drafts proposals, verifies claims, and pauses for human approval. Signature extension <strong>X3</strong> imports public GitHub repos into local case studies for RAG.</p>
        <p>The agent never invents experience as ground truth: Writer claims are checked against retrieved snippets, write tools default to dry-run, and Connects / client messages require an explicit Approve click in Studio or Messages.</p>
        <div class="grid">
          <article class="card"><span class="tag">Inputs</span><h3>Jobs + evidence</h3><p>GigSim jobs (~220 seeded, including scam/injection plants), three persona folders under <code>data/personas/</code>, optional GitHub username for X3, Settings budgets / autonomy / LLM model.</p></article>
          <article class="card"><span class="tag">Methods</span><h3>LangGraph + MCP</h3><p>Hand-built bid graph with parallel risk/fit/analysis, hybrid RAG (<code>v2_hybrid</code>), claim verifier, bounded critic, marketplace port (GigSim / upwork_demo / stub).</p></article>
          <article class="card"><span class="tag">Outputs</span><h3>Approved drafts</h3><p>Studio proposals, pipeline cards (seed v2), message threads with interview slots, analytics, X3 files at <code>data/personas/_github/&lt;user&gt;/</code> (path shown in Settings after import).</p></article>
          <article class="card"><span class="tag">Verification</span><h3>Eval + tests</h3><p><code>evals/results/demo_eval.json</code>: scam/injection block 1.0 (n=220). Automated checks in <code>docs/TEST_CATALOG.md</code> (pytest + Playwright).</p></article>
        </div>
      </div>
    </section>

    <section id="inside">
      <div class="container reveal">
        <h2>What’s Inside</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Area</th><th>Path</th><th>Notes</th></tr></thead>
            <tbody>
              <tr><td>API</td><td><code>apps/api</code></td><td>Auth, jobs, runs, ui_bridge, X3</td></tr>
              <tr><td>Web</td><td><code>apps/web</code></td><td>React/Vite login-first SPA</td></tr>
              <tr><td>Agents</td><td><code>agent/</code></td><td>LangGraph, adapters, memory</td></tr>
              <tr><td>MCP</td><td><code>mcp_servers/</code></td><td>Portfolio X3 + marketplace + workspace</td></tr>
              <tr><td>Simulator</td><td><code>gigsim/</code></td><td>Connects, proposals, planted risks</td></tr>
              <tr><td>Docs / R&amp;D</td><td><code>docs/</code></td><td>Playbook, architecture, RND HTML/PDF</td></tr>
              <tr><td>Pages gallery</td><td><code>assets/</code> + <code>index.html</code></td><td>24 real-code/output figures</td></tr>
              <tr><td>IDE project</td><td><code>GigBid.code-workspace</code></td><td>Open whole stack in VS Code / Cursor</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section id="breakdown">
      <div class="container reveal">
        <h2>Project Breakdown</h2>
        <p class="sub">How the pieces fit when a reviewer clicks through a live demo.</p>
        <details class="acc" open><summary><span class="num">01</span><div>Bidding graph<span class="meta">HITL interrupt</span></div><span class="chev">▾</span></summary><div class="acc-body"><p>Scout loads a job; Risk, Fit, and Job Analyst run mostly in parallel; evidence is retrieved; Writer drafts; claims are verified; Critic runs bounded loops; the graph <strong>interrupts</strong> until Approve / Reject in Studio.</p></div></details>
        <details class="acc"><summary><span class="num">02</span><div>Marketplace port<span class="meta">GigSim / Upwork demo</span></div><span class="chev">▾</span></summary><div class="acc-body"><p><code>get_marketplace()</code> selects GigSim by default. Settings → Connect demo switches to <code>UpworkDemoAdapter</code> (same jobs, Upwork labels, forced dry-run). Live OAuth remains a stub — not claimed as production Upwork.</p></div></details>
        <details class="acc"><summary><span class="num">03</span><div>X3 Portfolio MCP<span class="meta">Same repository</span></div><span class="chev">▾</span></summary><div class="acc-body"><p><code>github_to_case_studies</code> pulls public repos + README excerpts into <code>case_studies/*.md</code> + <code>case_studies.json</code>, then ingests for RAG. UI reports <code>saved_to</code> (e.g. <code>/app/data/personas/_github/rohaan2802</code> on Render). Nothing is pushed back to GitHub.</p></div></details>
        <details class="acc"><summary><span class="num">04</span><div>Safety + evals<span class="meta">n=220</span></div><span class="chev">▾</span></summary><div class="acc-body"><p>Policy signals catch unpaid trials, off-platform contact, and prompt-injection plants. Offline eval reports scam_block_rate and injection_block_rate = 1.0. Humans still review borderline social-engineering jobs.</p></div></details>
        <details class="acc"><summary><span class="num">05</span><div>Product surfaces<span class="meta">Inbox → Analytics</span></div><span class="chev">▾</span></summary><div class="acc-body"><p>Inbox triage, Job detail + Studio, Pipeline kanban (multi-card seed), Messages with interview slots, Analytics rates/Connects, Settings (LLM, memory, MCP install blurb, Reset demo).</p></div></details>
      </div>
    </section>

    <section id="structure">
      <div class="container reveal">
        <h2>Folder Structure</h2>
        <pre class="tree">apps/api · apps/web · agent/ · mcp_servers/ · gigsim/
rag/ · evals/ · tests/ · data/personas · docs/ · assets/
run.py · Dockerfile · GigBid.code-workspace · index.html · README.md</pre>
      </div>
    </section>

    <section id="setup">
      <div class="container reveal">
        <h2>Setup</h2>
        <div class="code-wrap code"><button class="copy" type="button">Copy</button><pre><code>cd gigbid
pip install -e ".[dev]"
python run.py
# http://127.0.0.1:5173/ → login first</code></pre></div>
        <p>Open <code>GigBid.code-workspace</code> in VS Code/Cursor for the full tree. Secrets stay in local <code>.env</code> / private GCR — never in git.</p>
      </div>
    </section>

    <section id="demo">
      <div class="container reveal">
        <h2>Demo</h2>
        <p class="sub">Suggested click path (also in <code>docs/DEMO_PLAYBOOK.md</code>).</p>
        <ol>
          <li>Open app → <strong>login first</strong> (session restores on reload; logout returns to sign-in).</li>
          <li>Inbox → point at fit / risk / bid-skip; open a planted scam or injection job.</li>
          <li>Normal job → Studio → edit optional → <strong>Approve</strong> (dry-run send).</li>
          <li>Settings → X3 GitHub import → note <code>saved_to</code> path + case titles.</li>
          <li>Pipeline / Messages / Analytics for filled demo data.</li>
        </ol>
        <p>Screen recording: release <a href="https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1"><strong>demo-video-v1</strong></a>.</p>
      </div>
    </section>

    <section id="gallery">
      <div class="container reveal">
        <h2>Gallery</h2>
        <p class="sub">Same 24 figures as README — real code/eval/output captures (1440×900 full · 960×600 previews).</p>
        <div class="toolbar">
          <div class="search"><input id="search" type="search" placeholder="Search figures…" aria-label="Search figures"></div>
          <button class="chip" type="button" data-filter="all" aria-pressed="true">All</button>
          <button class="chip" type="button" data-filter="architecture" aria-pressed="false">Architecture</button>
          <button class="chip" type="button" data-filter="product" aria-pressed="false">Product</button>
          <button class="chip" type="button" data-filter="safety" aria-pressed="false">Safety</button>
          <button class="chip" type="button" data-filter="rag" aria-pressed="false">RAG</button>
          <button class="chip" type="button" data-filter="ops" aria-pressed="false">Ops</button>
          <button class="chip" type="button" data-filter="docs" aria-pressed="false">Docs</button>
        </div>
        <div class="gallery">{gallery}</div>
        <p class="empty" id="no-results">No figures match.</p>
      </div>
    </section>

    <section id="results">
      <div class="container reveal">
        <h2>Results</h2>
        <div class="table-wrap">
          <table>
            <thead><tr><th>Metric</th><th>Value</th><th>Source</th></tr></thead>
            <tbody>
              <tr><td>Seeded jobs</td><td>220</td><td>GigSim / demo_eval</td></tr>
              <tr><td>Scam block rate</td><td>1.0</td><td>evals/results/demo_eval.json</td></tr>
              <tr><td>Injection block rate</td><td>1.0</td><td>evals/results/demo_eval.json</td></tr>
              <tr><td>Human approval</td><td>Required</td><td>LangGraph interrupt</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </section>

    <section id="limits">
      <div class="container reveal">
        <h2>Limitations</h2>
        <ul>
          <li>Live Upwork OAuth is not claimed — Settings “Connect demo” is local role-play with dry-run writes.</li>
          <li>Render free disk is ephemeral; X3 files live under <code>/app/data/personas/_github/</code> on the container.</li>
          <li>Social-engineering jobs without keyword cues may look normal — the human still decides.</li>
        </ul>
      </div>
    </section>

    <section id="author">
      <div class="container reveal">
        <h2>About the Author</h2>
        <p><strong>Mohammad Rohaan</strong> · Student ID <strong>i222327</strong> · FAST-NUCES</p>
        <p>GitHub: <a href="https://github.com/rohaan2802">@rohaan2802</a> · Email: <a href="mailto:m.rohaanarshad@gmail.com">m.rohaanarshad@gmail.com</a></p>
      </div>
    </section>
  </main>

  <footer>
    <div class="container">GigBid · AI-4016 · Repo <strong>Gigbid_Agent</strong> · Recruiter portfolio page</div>
  </footer>

  <button class="icon-btn to-top" id="to-top" type="button" aria-label="Back to top">
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M12 4l8 9h-5v7h-6v-7H4l8-9z"/></svg>
  </button>

  <div class="lb" id="lightbox" role="dialog" aria-modal="true" aria-label="Figure viewer">
    <button class="lb-btn close" type="button" aria-label="Close">×</button>
    <button class="lb-btn prev" type="button" aria-label="Previous">‹</button>
    <button class="lb-btn next" type="button" aria-label="Next">›</button>
    <img alt="">
    <p></p>
  </div>
  <script src="assets/js/main.js"></script>
</body>
</html>
"""
(ROOT / "index.html").write_text(html, encoding="utf-8")
(ROOT / ".nojekyll").write_text("", encoding="utf-8")
print("index", (ROOT / "index.html").stat().st_size)
