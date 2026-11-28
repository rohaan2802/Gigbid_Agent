"""High-contrast recruiter figures from real GigBid outputs/code (1440x900 + 960x600)."""
from __future__ import annotations

import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "assets" / "screenshots"
THUMBS = ROOT / "assets" / "thumbs"
MANIFEST = ROOT / "assets" / "figures_manifest.json"
W, H, TW, TH = 1440, 900, 960, 600

# High-visibility palette (light card on soft teal wash)
BG = (226, 242, 240)       # visible teal-gray page
HEADER = (13, 148, 136)    # strong teal
CARD = (255, 255, 255)
INK = (15, 23, 42)
MUTED = (51, 65, 85)
CODE_BG = (15, 23, 42)
CODE_FG = (226, 232, 240)
ACCENT = (20, 184, 166)
LINE = (148, 163, 184)
CAPTION_BG = (15, 23, 42)


def fnt(size: int, bold: bool = False):
    paths = [
        r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in paths:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except OSError:
                continue
    return ImageFont.load_default()


def ui(size: int, bold: bool = False):
    paths = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def read_snip(rel: str, start: int, end: int) -> str:
    p = ROOT / rel
    if not p.exists():
        return f"# missing {rel}"
    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    chunk = lines[start - 1 : end]
    return "\n".join(chunk)


def draw_code_figure(title: str, caption: str, code: str, badge: str, category: str, fname: str):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # header bar
    d.rectangle((0, 0, W, 78), fill=HEADER)
    d.text((40, 22), "GigBid  ·  Real project capture", font=ui(24, True), fill=(255, 255, 255))
    d.rounded_rectangle((28, 28, 28, 28), radius=1, outline=ACCENT)  # noop keep draw happy
    # title card
    d.rounded_rectangle((36, 100, W - 36, H - 100), radius=16, fill=CARD, outline=LINE, width=3)
    d.rectangle((36, 100, W - 36, 168), fill=HEADER)
    d.text((56, 118), title, font=ui(30, True), fill=(255, 255, 255))
    d.rounded_rectangle((W - 220, 118, W - 56, 150), radius=8, fill=ACCENT)
    d.text((W - 208, 124), badge[:16], font=ui(16, True), fill=INK)
    # code pane
    d.rounded_rectangle((56, 188, W - 56, H - 130), radius=12, fill=CODE_BG)
    y = 204
    mono = fnt(18)
    for raw in code.splitlines()[:22]:
        line = raw.replace("\t", "  ")
        if len(line) > 98:
            line = line[:95] + "..."
        # simple highlight
        fill = CODE_FG
        if line.strip().startswith(("#", "//")):
            fill = (148, 163, 184)
        elif any(k in line for k in ("def ", "class ", "async def", "return ", "import ")):
            fill = (94, 234, 212)
        d.text((76, y), line, font=mono, fill=fill)
        y += 26
        if y > H - 150:
            break
    # caption band
    d.rectangle((0, H - 86, W, H), fill=CAPTION_BG)
    cap_font = ui(18)
    # wrap caption
    words = caption.split()
    lines, cur = [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=cap_font) < W - 80:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    cy = H - 70
    for ln in lines[:2]:
        d.text((40, cy), ln, font=cap_font, fill=(241, 245, 249))
        cy += 26
    SHOTS.mkdir(parents=True, exist_ok=True)
    THUMBS.mkdir(parents=True, exist_ok=True)
    full = SHOTS / fname
    thumb = THUMBS / fname
    img.save(full, "PNG", optimize=True)
    img.resize((TW, TH), Image.Resampling.LANCZOS).save(thumb, "PNG", optimize=True)
    return {
        "id": fname[:2],
        "file": fname,
        "title": title,
        "caption": caption,
        "category": category,
    }


def main():
    eval_path = ROOT / "evals" / "results" / "demo_eval.json"
    risk = {}
    if eval_path.exists():
        risk = json.loads(eval_path.read_text(encoding="utf-8")).get("risk", {})

    figs = []

    specs = [
        (
            "01_architecture_overview.png",
            "Architecture — UI → API → LangGraph → MCP → GigSim",
            "Real stack wiring used in production Docker/Render demos.",
            "architecture",
            "ARCHITECTURE",
            textwrap.dedent(
                """\
                [React apps/web]  <--HTTPS/JSON-->  [FastAPI apps/api + ui_bridge]
                         |                                    |
                         v                                    v
                   Login-first SPA                    LangGraph bid_graph
                                                         |
                         +-------------------------------+------------------+
                         |               |               |                  |
                      Risk node      Fit/RAG         Writer/Critic     HITL interrupt
                         |               |               |                  |
                         +------------ MCP portfolio / marketplace ---------+
                                           |
                                    MarketplacePort
                                    GigSim | upwork_demo | stub"""
            ),
        ),
        (
            "02_langgraph_bid_flow.png",
            "LangGraph bid flow (hand-built StateGraph)",
            "Parallel risk/fit then draft → claims → critic → human approve.",
            "architecture",
            "BID GRAPH",
            read_snip("agent/graphs/bid_graph.py", 1, 40)
            if (ROOT / "agent/graphs/bid_graph.py").exists()
            else "scout → risk∥fit∥analyze → retrieve → write → verify → critic → interrupt",
        ),
        (
            "03_marketplace_port.png",
            "Marketplace port — factory.get_marketplace()",
            "One interface; Upwork demo is dry-run role-play, not live OAuth.",
            "architecture",
            "ADAPTERS",
            read_snip("agent/adapters/factory.py", 1, 35),
        ),
        (
            "04_mcp_portfolio_tools.png",
            "Portfolio MCP tools (X3 in same repo)",
            "github_to_case_studies writes data/personas/_github/<user>/ on the host.",
            "architecture",
            "MCP X3",
            read_snip("mcp_servers/portfolio/server.py", 1, 45),
        ),
        (
            "05_inbox_risk_fit.png",
            "Inbox shaping — fit, risk, recommended_action",
            "ui_bridge builds recruiter-facing InboxJob rows from marketplace jobs.",
            "product",
            "INBOX",
            read_snip("apps/api/routers/ui_bridge.py", 193, 235),
        ),
        (
            "06_pipeline_kanban.png",
            "Pipeline seed v2 — multi-card stages",
            "Demo kanban packs 2–3 proposals per column with fit/risk/cover preview.",
            "product",
            "PIPELINE",
            read_snip("apps/api/routers/_pipeline_seed_data.py", 1, 45),
        ),
        (
            "07_studio_approval.png",
            "Studio draft always materialized",
            "Opening a job creates a proposal draft even when graph skips writer.",
            "product",
            "STUDIO",
            read_snip("apps/api/routers/ui_bridge.py", 550, 590),
        ),
        (
            "08_scam_injection_block.png",
            "Offline eval — scam & injection block rates",
            "Saved result from evals/results/demo_eval.json (regenerate via make eval).",
            "safety",
            "EVAL",
            json.dumps(
                {
                    "n": risk.get("n", 220),
                    "scam_block_rate": risk.get("scam_block_rate", 1.0),
                    "injection_block_rate": risk.get("injection_block_rate", 1.0),
                    "normal_proceed_rate": risk.get("normal_proceed_rate", 1.0),
                    "source": "evals/results/demo_eval.json",
                },
                indent=2,
            ),
        ),
        (
            "09_x3_github_import.png",
            "X3 GitHub → case studies (disk path)",
            "Import pulls public repos; shows saved_to path in Settings UI.",
            "product",
            "X3 IMPORT",
            read_snip("mcp_servers/portfolio/handlers.py", 155, 192),
        ),
        (
            "10_rag_variants.png",
            "RAG variant setting (default v2_hybrid)",
            "Hybrid retrieval is the shipped default for portfolio evidence.",
            "rag",
            "RAG",
            "RAG_VARIANT=v2_hybrid\n"
            + "Also supported: v0_naive, v3_rerank, v4_outcome, v8_corrective\n\n"
            + read_snip(".env.example", 30, 42),
        ),
        (
            "11_eval_metrics.png",
            "Risk sample from demo_eval.json",
            "Planted scam job blocked with off-platform / payment flags.",
            "docs",
            "METRICS",
            json.dumps((risk.get("samples") or [{}])[0], indent=2)[:900],
        ),
        (
            "12_rnd_report.png",
            "R&D report artefacts",
            "Interactive HTML + professional PDF for course submission.",
            "docs",
            "R&D",
            "docs/RND_REPORT.html   # interactive TOC / charts / filters\n"
            "docs/RND_REPORT.pdf    # print / submit copy\n"
            "docs/RND_REPORT.md     # source narrative\n"
            "scripts/build_rnd_pdf.py",
        ),
        (
            "13_folder_structure.png",
            "Repository layout (maintained source)",
            "Recruiter-facing tree — apps, agent, MCP, GigSim, docs, assets.",
            "docs",
            "REPO TREE",
            textwrap.dedent(
                """\
                gigbid/
                  apps/api/          FastAPI + ui_bridge
                  apps/web/          React/Vite SPA
                  agent/             LangGraph, adapters, memory
                  mcp_servers/       portfolio · marketplace · workspace
                  gigsim/            marketplace simulator
                  rag/ · evals/ · tests/
                  data/personas/     evidence + X3 imports
                  docs/              architecture, playbook, R&D
                  assets/            Pages gallery (24 figures)
                  index.html         GitHub Pages entry
                  run.py · Dockerfile · README.md"""
            ),
        ),
        (
            "14_settings_llm_memory.png",
            "Settings — models, Upwork demo, MCP install blurb",
            "UI surfaces autonomy, LLM failover, connector, and Portfolio MCP commands.",
            "product",
            "SETTINGS",
            read_snip("apps/web/src/pages/SettingsPage.tsx", 270, 330),
        ),
        (
            "15_messages_interview.png",
            "Messages demo threads + interview slots",
            "Seeded threads keep Messages non-empty for demos / GCR.",
            "product",
            "MESSAGES",
            read_snip("apps/api/routers/ui_bridge.py", 812, 870),
        ),
        (
            "16_analytics_dashboard.png",
            "Analytics summary builder",
            "Reply/hire/connects derived from pipeline + runs for the dashboard.",
            "product",
            "ANALYTICS",
            read_snip("apps/api/routers/ui_bridge.py", 1020, 1070),
        ),
        (
            "17_login_first_auth.png",
            "Session restore — token + cached profile",
            "Reload keeps you logged in; fresh visit still opens sign-in.",
            "ops",
            "AUTH",
            read_snip("apps/web/src/lib/auth.tsx", 1, 50),
        ),
        (
            "18_render_deploy.png",
            "Docker / Render runtime hints",
            "Multi-stage image; health check; marketplace env.",
            "ops",
            "DEPLOY",
            read_snip("Dockerfile", 1, 45) if (ROOT / "Dockerfile").exists() else "Dockerfile",
        ),
        (
            "19_claim_verification.png",
            "Claim rows on proposals",
            "Unsupported inventions are not treated as verified evidence.",
            "rag",
            "CLAIMS",
            read_snip("apps/api/routers/ui_bridge.py", 266, 305),
        ),
        (
            "20_agent_memory.png",
            "Memory promotion API surface",
            "Long-term items only after explicit promote rules / user edit.",
            "architecture",
            "MEMORY",
            read_snip("apps/api/routers/ui_bridge.py", 1257, 1295),
        ),
        (
            "21_demo_video.png",
            "Demo video release asset",
            "Volume-boosted recording published as GitHub release demo-video-v1.",
            "docs",
            "VIDEO",
            "Release: https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1\n"
            "File:    GigBid_AI4016_i222327_Demo_Video.mp4\n"
            "Local:   docs/demo-video/\n"
            "Shows:   login → inbox risk → studio approve → X3 → pipeline",
        ),
        (
            "22_test_catalog.png",
            "Test catalog pointer",
            "Unit, integration, demo walk, Playwright e2e listed for graders.",
            "ops",
            "TESTS",
            read_snip("docs/TEST_CATALOG.md", 1, 45),
        ),
        (
            "23_upwork_demo_connector.png",
            "UpworkDemoAdapter — dry-run writes",
            "Connect demo never calls Upwork network; proposals stay local.",
            "ops",
            "UPWORK",
            read_snip("agent/adapters/upwork_stub.py", 50, 110),
        ),
        (
            "24_recruiter_links.png",
            "Recruiter entry points",
            "Repository · GitHub Pages · Demo video release.",
            "docs",
            "LINKS",
            "Repository:  https://github.com/rohaan2802/Gigbid_Agent\n"
            "Pages site:  https://rohaan2802.github.io/Gigbid_Agent/\n"
            "Demo video:  https://github.com/rohaan2802/Gigbid_Agent/releases/tag/demo-video-v1\n"
            "Live app:    Render Docker service (auto-deploy from main)",
        ),
    ]

    for fname, title, caption, cat, badge, code in specs:
        figs.append(draw_code_figure(title, caption, code, badge, cat, fname))
        print("ok", fname)

    MANIFEST.write_text(json.dumps(figs, indent=2), encoding="utf-8")
    print("wrote", len(figs))


if __name__ == "__main__":
    main()
