"""Build a professional print PDF from RND_REPORT.md.

Note: PDFs are not interactive — use docs/RND_REPORT.html for TOC / filters / charts.
"""
from __future__ import annotations

import re
from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "RND_REPORT.md"
OUT = ROOT / "docs" / "RND_REPORT.pdf"

INK = (28, 32, 36)
MUTED = (100, 108, 116)
TEAL = (20, 120, 110)
LINE = (210, 214, 218)
SOFT = (244, 247, 246)


class ReportPDF(FPDF):
    def __init__(self) -> None:
        super().__init__()
        self._cover = True

    def header(self) -> None:
        if self._cover or self.page_no() == 1:
            return
        self.set_y(10)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*MUTED)
        self.cell(self.epw * 0.55, 5, "GigBid  |  R&D Report", align="L")
        self.cell(self.epw * 0.45, 5, "AI-4016  ·  i222327", align="R")
        self.ln(6)
        self.set_draw_color(*TEAL)
        self.set_line_width(0.4)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(8)

    def footer(self) -> None:
        if self._cover and self.page_no() == 1:
            return
        self.set_y(-14)
        self.set_draw_color(*LINE)
        self.set_line_width(0.2)
        self.line(self.l_margin, self.get_y(), self.w - self.r_margin, self.get_y())
        self.ln(2)
        self.set_font("Helvetica", "", 8)
        self.set_text_color(*MUTED)
        self.cell(self.epw * 0.7, 6, "Interactive version: docs/RND_REPORT.html", align="L")
        self.cell(self.epw * 0.3, 6, f"{self.page_no() - 1}", align="R")


def clean(text: str) -> str:
    repl = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u2192": "->",
        "\u00a0": " ",
        "**": "",
        "`": "",
    }
    for a, b in repl.items():
        text = text.replace(a, b)
    text = re.sub(r"[*_#]", "", text)
    return text.encode("latin-1", "replace").decode("latin-1")


def body(pdf: ReportPDF, text: str, size: int = 10, bold: bool = False, h: float = 5.2) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "B" if bold else "", size)
    pdf.set_text_color(*INK)
    pdf.multi_cell(pdf.epw, h, clean(text))


def cover(pdf: ReportPDF) -> None:
    pdf.add_page()
    pdf.set_fill_color(*TEAL)
    pdf.rect(0, 0, 8, 297, "F")
    pdf.set_xy(24, 48)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*TEAL)
    pdf.cell(0, 8, "AI-4016  ·  ASSIGNMENT II  ·  R&D REPORT")
    pdf.ln(16)
    pdf.set_x(24)
    pdf.set_font("Helvetica", "B", 32)
    pdf.set_text_color(*INK)
    pdf.cell(0, 14, "GigBid")
    pdf.ln(16)
    pdf.set_x(24)
    pdf.set_font("Helvetica", "", 14)
    pdf.set_text_color(*MUTED)
    pdf.multi_cell(160, 7, "AI-assisted freelance bidding copilot\nwith human approval and portfolio grounding")
    pdf.ln(10)
    pdf.set_draw_color(*TEAL)
    pdf.set_line_width(0.8)
    pdf.line(24, pdf.get_y(), 90, pdf.get_y())
    pdf.ln(14)
    meta = [
        ("Student ID", "i222327"),
        ("Signature extension", "X3 - GitHub -> case studies"),
        ("Repo", "github.com/rohaan2802/Gigbid_Agent"),
        ("Eval sample", "n=220 GigSim jobs (demo_eval.json)"),
        ("Risk block rate", "scam / injection = 1.0"),
    ]
    for label, value in meta:
        pdf.set_x(24)
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*MUTED)
        pdf.cell(42, 7, label)
        pdf.set_font("Helvetica", "B", 10)
        pdf.set_text_color(*INK)
        pdf.cell(0, 7, value)
        pdf.ln(8)
    pdf.set_y(250)
    pdf.set_x(24)
    pdf.set_fill_color(*SOFT)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(*MUTED)
    note = (
        "This PDF is the print / submit copy. For interactive TOC, charts, "
        "and a filterable failure table open docs/RND_REPORT.html in a browser."
    )
    pdf.multi_cell(160, 5, note, fill=True)
    pdf._cover = False


def section_title(pdf: ReportPDF, text: str) -> None:
    pdf.ln(4)
    if pdf.get_y() > 250:
        pdf.add_page()
    y = pdf.get_y()
    pdf.set_fill_color(*TEAL)
    pdf.rect(pdf.l_margin, y + 1, 2.2, 8, "F")
    pdf.set_xy(pdf.l_margin + 5, y)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(*INK)
    pdf.multi_cell(pdf.epw - 5, 7, clean(text))
    pdf.ln(2)


def subsection(pdf: ReportPDF, text: str) -> None:
    pdf.ln(1)
    body(pdf, text, size=11, bold=True, h=6)


def bullet(pdf: ReportPDF, text: str) -> None:
    pdf.set_x(pdf.l_margin)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*TEAL)
    pdf.cell(5, 5.2, "-")
    pdf.set_text_color(*INK)
    pdf.multi_cell(pdf.epw - 5, 5.2, clean(text))


def callout(pdf: ReportPDF, text: str) -> None:
    pdf.ln(1)
    pdf.set_fill_color(*SOFT)
    pdf.set_draw_color(*TEAL)
    pdf.set_line_width(0.3)
    x, y = pdf.l_margin, pdf.get_y()
    pdf.set_x(x + 3)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*INK)
    # estimate height
    pdf.multi_cell(pdf.epw - 6, 5, clean(text))
    h = pdf.get_y() - y + 2
    # redraw background behind by going back — simpler: draw bar on left only
    pdf.set_draw_color(*TEAL)
    pdf.set_line_width(1.2)
    pdf.line(x, y, x, y + h - 2)
    pdf.ln(2)


def draw_table(pdf: ReportPDF, rows: list[list[str]]) -> None:
    if not rows:
        return
    cols = len(rows[0])
    widths = [pdf.epw / cols] * cols
    # widen first col a bit for 2-3 col tables
    if cols == 2:
        widths = [pdf.epw * 0.38, pdf.epw * 0.62]
    elif cols == 3:
        widths = [pdf.epw * 0.42, pdf.epw * 0.28, pdf.epw * 0.3]
    elif cols >= 4:
        widths = [pdf.epw / cols] * cols

    for i, row in enumerate(rows):
        if pdf.get_y() > 265:
            pdf.add_page()
        fill = i == 0 or i % 2 == 0
        if i == 0:
            pdf.set_fill_color(*TEAL)
            pdf.set_text_color(255, 255, 255)
            pdf.set_font("Helvetica", "B", 8.5)
        else:
            pdf.set_fill_color(*SOFT if fill else (255, 255, 255))
            pdf.set_text_color(*INK)
            pdf.set_font("Helvetica", "", 8.5)
        h = 6.5
        x0 = pdf.l_margin
        # compute row height from longest cell
        for j, cell in enumerate(row):
            lines = pdf.multi_cell(widths[j], 4.5, clean(cell), dry_run=True, output="LINES")
            h = max(h, 4.5 * len(lines) + 2)
        pdf.set_xy(x0, pdf.get_y())
        y = pdf.get_y()
        for j, cell in enumerate(row):
            pdf.set_xy(x0 + sum(widths[:j]), y)
            pdf.rect(x0 + sum(widths[:j]), y, widths[j], h, "F" if (i == 0 or fill) else "D")
            if i != 0 and not fill:
                pdf.set_draw_color(*LINE)
                pdf.rect(x0 + sum(widths[:j]), y, widths[j], h)
            pdf.set_xy(x0 + sum(widths[:j]) + 1.2, y + 1)
            if i == 0:
                pdf.set_text_color(255, 255, 255)
                pdf.set_font("Helvetica", "B", 8.5)
            else:
                pdf.set_text_color(*INK)
                pdf.set_font("Helvetica", "", 8.5)
            pdf.multi_cell(widths[j] - 2.4, 4.5, clean(cell))
        pdf.set_y(y + h)
    pdf.ln(3)


def metric_strip(pdf: ReportPDF) -> None:
    items = [
        ("220", "seeded jobs"),
        ("1.0", "scam block"),
        ("1.0", "injection block"),
        ("HITL", "before send"),
    ]
    w = pdf.epw / len(items)
    y = pdf.get_y()
    for i, (big, small) in enumerate(items):
        x = pdf.l_margin + i * w
        pdf.set_xy(x + 2, y)
        pdf.set_fill_color(*SOFT)
        pdf.rect(x + 1, y, w - 2, 18, "F")
        pdf.set_xy(x + 3, y + 2)
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_text_color(*TEAL)
        pdf.cell(w - 6, 7, big)
        pdf.set_xy(x + 3, y + 10)
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(*MUTED)
        pdf.cell(w - 6, 5, small)
    pdf.set_y(y + 22)


def main() -> None:
    raw_lines = MD.read_text(encoding="utf-8").splitlines()
    pdf = ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=18)
    pdf.set_margins(16, 26, 16)
    cover(pdf)
    pdf.add_page()
    metric_strip(pdf)
    body(
        pdf,
        "Executive summary: GigBid triages freelance jobs, grounds proposals in portfolio "
        "evidence, and never spends Connects or sends without human approval. "
        "Signature extension X3 turns public GitHub repos into draft case studies via the "
        "Portfolio MCP that ships in the same Gigbid_Agent repository.",
        size=10,
    )
    pdf.ln(2)

    table_rows: list[list[str]] = []
    in_code = False

    def flush_table() -> None:
        nonlocal table_rows
        if table_rows:
            draw_table(pdf, table_rows)
            table_rows = []

    for raw in raw_lines:
        line = raw.rstrip()
        if line.strip().startswith("```"):
            flush_table()
            in_code = not in_code
            continue
        if in_code:
            continue
        if not line.strip():
            flush_table()
            pdf.ln(2)
            continue
        if line.strip().startswith("|") and re.search(r"\|\s*-+", line):
            continue
        if line.strip().startswith("|"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            table_rows.append(cells)
            continue
        flush_table()

        if line.startswith("# "):
            continue  # covered on cover page
        if line.startswith("## "):
            section_title(pdf, line[3:])
        elif line.startswith("### "):
            subsection(pdf, line[4:])
        elif line.startswith("- "):
            bullet(pdf, line[2:])
        elif line.strip() == "---":
            pdf.ln(1)
        elif line.startswith("**") and line.endswith("**"):
            callout(pdf, line.strip("* "))
        elif re.match(r"^\*\*[^*]+\*\*:", line) or re.match(r"^\*\*[^*]+\*\*", line[:40]):
            # bold lead-in paragraphs
            body(pdf, line, size=10)
        else:
            body(pdf, line, size=10)

    flush_table()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pdf.output(str(OUT))
    print("wrote", OUT, "bytes", OUT.stat().st_size, "pages", pdf.page_no())


if __name__ == "__main__":
    main()
