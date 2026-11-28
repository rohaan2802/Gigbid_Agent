#!/usr/bin/env python3
"""Build AI-4016 GigBid final submission folder + ZIP on the Desktop."""

from __future__ import annotations

import re
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
DESKTOP = Path.home() / "Desktop"
OUT = DESKTOP / "AI-4016-GigBid-Submission"
STAMP = datetime.now().strftime("%Y%m%d")
ZIP_NAME = f"i222327_GigBid_AI4016_source_{STAMP}.zip"

EXCLUDE_DIR_NAMES = {
    ".venv",
    "venv",
    "node_modules",
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".mypy_cache",
    "htmlcov",
    "dist",
    "build",
    ".eggs",
    "gigbid.egg-info",
    "test-results",
    "playwright-report",
    "blob-report",
    ".langgraph_checkpoint",
    "tmp",
    "temp",
    "agent-tools",
}
EXCLUDE_FILE_SUFFIXES = {".pyc", ".pyo", ".db", ".sqlite", ".sqlite3", ".log", ".faiss", ".pkl"}
EXCLUDE_FILE_NAMES = {".env", ".env.local", "Thumbs.db", ".DS_Store"}


def _safe(text: str) -> str:
    # fpdf core font is latin-1-ish; strip fancy chars
    repl = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "-",
        "\u2192": "->",
        "\u2264": "<=",
        "\u2265": ">=",
        "\u00a0": " ",
        "\u2026": "...",
        "<": "<",
        ">": ">",
        "&lt;": "<",
        "&gt;": ">",
    }
    for a, b in repl.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1")


def md_to_pdf(md_path: Path, pdf_path: Path) -> None:
    raw = md_path.read_text(encoding="utf-8")
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(auto=True, margin=16)
    pdf.add_page()
    pdf.set_left_margin(16)
    pdf.set_right_margin(16)
    usable = pdf.epw

    def emit(text: str, size: int = 10, style: str = "") -> None:
        pdf.set_font("Helvetica", style, size)
        t = _safe(text).strip()
        if not t:
            pdf.ln(3)
            return
        # hard-wrap very long tokens
        t = re.sub(r"(\S{90})", r"\1 ", t)
        try:
            pdf.multi_cell(usable, 5 if size <= 10 else 6, t)
        except Exception:
            pdf.multi_cell(usable, 5, t[:200])

    in_code = False
    for line in raw.splitlines():
        s = line.rstrip()
        if s.startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            emit(s, 8)
            continue
        if not s:
            pdf.ln(3)
            continue
        if s.startswith("# "):
            emit(s[2:], 15, "B")
            pdf.ln(1)
        elif s.startswith("## "):
            pdf.ln(2)
            emit(s[3:], 12, "B")
        elif s.startswith("### "):
            emit(s[4:], 11, "B")
        elif s.startswith("> "):
            emit(s[2:], 10, "I")
        elif s.startswith("|") and re.search(r"\|\s*-+", s):
            continue
        elif s.startswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            emit(" / ".join(cells), 8)
        elif re.match(r"^[-*]\s+", s):
            emit("- " + re.sub(r"^[-*]\s+", "", s), 10)
        else:
            emit(s, 10)
    pdf.output(str(pdf_path))


def should_skip(path: Path) -> bool:
    rel = path.relative_to(ROOT)
    parts = set(rel.parts)
    if parts & EXCLUDE_DIR_NAMES:
        return True
    if path.is_file():
        if path.name in EXCLUDE_FILE_NAMES:
            return True
        if path.suffix.lower() in EXCLUDE_FILE_SUFFIXES:
            return True
        if path.name == "snapshot.json" and "gigsim" in rel.parts:
            return True
    return False


def build_zip(zip_path: Path) -> int:
    count = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in ROOT.rglob("*"):
            if not path.is_file():
                continue
            if should_skip(path):
                continue
            arc = Path("gigbid") / path.relative_to(ROOT)
            zf.write(path, arcname=str(arc).replace("\\", "/"))
            count += 1
    return count


def write_text(path: Path, body: str) -> None:
    path.write_text(body.strip() + "\n", encoding="utf-8")


def main() -> None:
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # 1) R&D PDF
    md = ROOT / "docs" / "RND_REPORT.md"
    pdf_path = OUT / "i222327_GigBid_RND_Report.pdf"
    md_to_pdf(md, pdf_path)
    shutil.copy2(md, OUT / "i222327_GigBid_RND_Report.md")

    # 2) Source ZIP
    zip_path = OUT / ZIP_NAME
    nfiles = build_zip(zip_path)

    # 3) Copy key docs into submission folder (easy attach/browse)
    docs_out = OUT / "docs_snapshot"
    docs_out.mkdir()
    for name in (
        "TOOLS.md",
        "DATA_CARD.md",
        "EXTENSION.md",
        "AI_USAGE.md",
        "ARCHITECTURE.md",
        "RUNBOOK.md",
        "DEMO_PLAYBOOK.md",
        "TEST_CATALOG.md",
    ):
        src = ROOT / "docs" / name
        if src.exists():
            shutil.copy2(src, docs_out / name)

    evals_out = OUT / "evals_results"
    evals_out.mkdir()
    demo_eval = ROOT / "evals" / "results" / "demo_eval.json"
    if demo_eval.exists():
        shutil.copy2(demo_eval, evals_out / "demo_eval.json")

    # 4) Google Classroom submission sheet
    write_text(
        OUT / "00_GOOGLE_CLASSROOM_CHECKLIST.txt",
        f"""
AI-4016 GigBid — Google Classroom submission checklist
Built: {datetime.now().isoformat(timespec='seconds')}

Attach / paste ALL of these in ONE GCR submission:

[ ] 1. Source ZIP (this folder):
      {zip_path.name}
      ({nfiles} files packed; no .venv / node_modules / .env)

[ ] 2. R&D report PDF attachment:
      i222327_GigBid_RND_Report.pdf

[ ] 3. Public GitHub repository URL:
      _______________________________________________
      (push this ZIP contents; final commit before deadline)

[ ] 4. Deployed live app URL (Render / similar):
      _______________________________________________
      Deploy using infra/render.yaml — set REVIEWER_PASSWORD + API keys in dashboard.

[ ] 5. 3-minute demo video link (Drive / YouTube unlisted):
      _______________________________________________
      Show: inbox->approve proposal, one scam blocked, one injection ignored, one reply/approval.

[ ] 6. Portfolio MCP publish link (PyPI / uvx / Docker README):
      _______________________________________________
      Local run documented in docs/TOOLS.md (python -m mcp_servers.portfolio.server)

[ ] 7. Technical write-up (LinkedIn / Medium / blog) 1200-1800 words:
      _______________________________________________

[ ] 8. PRIVATE GCR COMMENT only (NOT in public repo):
      Paste contents of GCR_PRIVATE_COMMENT.txt

Do NOT put reviewer passwords in the public GitHub README.
""",
    )

    write_text(
        OUT / "GCR_PRIVATE_COMMENT.txt",
        """
=== PASTE THIS ONLY AS A PRIVATE COMMENT ON GOOGLE CLASSROOM ===
(Do not commit this file to a public GitHub repo.)

GigBid reviewer login (preloaded persona):
Email: reviewer@gigbid.local
Password: GigBidReviewer2026!

Student demo login:
Email: i222327@nu.edu.pk
Password: i222327@nu.edu.pk

Local run: unzip source -> cd gigbid -> python -m venv .venv -> .venv\\Scripts\\pip install -e ".[dev]" -> cd apps\\web && npm install -> cd ../.. -> python run.py
Live URL: (paste your Render URL here after deploy)
""",
    )

    write_text(
        OUT / "LINKS_TO_FILL.md",
        """
# Links to fill before GCR submit

| Deliverable | Your URL |
|-------------|----------|
| GitHub repo | |
| Live app (Render) | |
| Demo video (3 min) | |
| Portfolio MCP publish | |
| Technical write-up | |

## Deploy quick notes

1. Create Render Web Service from `infra/render.yaml` (or Blueprint).
2. Set env: `REVIEWER_PASSWORD`, `OPENROUTER_API_KEY` (optional), `GIGSIM_BASE_URL=https://<service>.onrender.com/gigsim`.
3. After deploy, verify login page first, then reviewer login.
4. Keep service live past deadline (hidden test).

## Demo video script

Follow `docs_snapshot/DEMO_PLAYBOOK.md` (~8–10 min shortened to 3 min):
login → inbox → open job → studio edit/approve → show scam/high-risk skip → settings/X3 mention.
""",
    )

    write_text(
        OUT / "README_SUBMISSION.txt",
        f"""
AI-4016 GigBid — Final submission package (Desktop)

Contents:
  00_GOOGLE_CLASSROOM_CHECKLIST.txt   -- what to upload / paste on GCR
  GCR_PRIVATE_COMMENT.txt             -- reviewer credentials (PRIVATE comment only)
  LINKS_TO_FILL.md                    -- GitHub / Render / video / write-up URLs
  i222327_GigBid_RND_Report.pdf       -- R&D report (<=10 pages body)
  i222327_GigBid_RND_Report.md        -- same report source
  {ZIP_NAME}                          -- complete source (clean)
  docs_snapshot/                      -- TOOLS, DATA_CARD, EXTENSION, AI_USAGE, ...
  evals_results/demo_eval.json        -- numbers cited in the report

Signature extension: X3 Portfolio builder (docs/EXTENSION.md)
""",
    )

    print(f"Submission folder: {OUT}")
    print(f"ZIP files: {nfiles}")
    print(f"PDF: {pdf_path}")


if __name__ == "__main__":
    main()
