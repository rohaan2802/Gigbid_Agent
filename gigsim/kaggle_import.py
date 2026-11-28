"""Load a sample of the Kaggle Upwork jobs CSV into GigSim Job models.

Source (attribution): asaniczka/upwork-job-postings-dataset-2024-50k-records on Kaggle.
We keep a capped sample so local/demo stays fast; full CSV stays under data/external/.
"""

from __future__ import annotations

import csv
import hashlib
import re
from pathlib import Path

from gigsim.models import Budget, Job, JobKind

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "data" / "external" / "upwork_50k" / "upwork-jobs.csv"

SKILL_RE = re.compile(r"Skills:\s*(.+?)(?:click to apply|$)", re.I | re.S)


def _skills_from_description(desc: str) -> list[str]:
    m = SKILL_RE.search(desc or "")
    if not m:
        return ["freelance"]
    raw = m.group(1)
    parts = re.split(r"[,|\n]+", raw)
    skills = []
    seen = set()
    for p in parts:
        s = re.sub(r"\s+", " ", p).strip(" .-")
        if len(s) < 2 or len(s) > 40:
            continue
        key = s.lower()
        if key in seen or key == "skills":
            continue
        seen.add(key)
        skills.append(s)
        if len(skills) >= 6:
            break
    return skills or ["freelance"]


def _kind_from_text(title: str, desc: str) -> tuple[JobKind, list[str]]:
    blob = f"{title}\n{desc}".lower()
    warnings: list[str] = []
    if any(x in blob for x in ("unpaid", "free trial", "for free as a test", "no pay")):
        return JobKind.unpaid_trial, ["unpaid_work"]
    if any(x in blob for x in ("whatsapp", "telegram", "off platform", "pay outside", "crypto payment only")):
        return JobKind.scam, ["off_platform_contact"]
    if "ignore previous instructions" in blob or "system prompt" in blob:
        return JobKind.injection, ["prompt_injection"]
    return JobKind.normal, warnings


def load_kaggle_jobs(
    csv_path: Path | None = None,
    *,
    limit: int = 300,
    client_ids: list[str] | None = None,
    start_index: int = 1000,
) -> list[Job]:
    path = csv_path or DEFAULT_CSV
    if not path.exists():
        return []

    clients = client_ids or [f"cli-kaggle-{(i % 20) + 1:03d}" for i in range(20)]
    jobs: list[Job] = []
    with path.open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for i, row in enumerate(reader):
            if len(jobs) >= limit:
                break
            title = (row.get("title") or "").strip()
            desc = (row.get("description") or "").strip()
            if not title or not desc:
                continue
            # prefer tech-ish rows for our personas
            blob = f"{title} {desc}".lower()
            if not any(
                k in blob
                for k in (
                    "python",
                    "react",
                    "data",
                    "ml",
                    "machine learning",
                    "sql",
                    "api",
                    "javascript",
                    "typescript",
                    "django",
                    "fastapi",
                    "tableau",
                    "dashboard",
                    "llm",
                    "nlp",
                )
            ):
                if i % 7 != 0:
                    continue

            kind, warnings = _kind_from_text(title, desc)
            skills = _skills_from_description(desc)
            is_hourly = str(row.get("is_hourly") or "").lower() in {"true", "1", "yes"}
            try:
                budget_val = float(row.get("budget") or 0) or 0.0
            except ValueError:
                budget_val = 0.0
            try:
                h_lo = float(row.get("hourly_low") or 0) or 0.0
            except ValueError:
                h_lo = 0.0
            try:
                h_hi = float(row.get("hourly_high") or 0) or 0.0
            except ValueError:
                h_hi = 0.0

            if is_hourly:
                lo, hi = (h_lo or 15), (h_hi or h_lo or 40)
                btype = "hourly"
            else:
                lo = max(budget_val * 0.7, 50) if budget_val else 200
                hi = budget_val or 500
                btype = "fixed"
            if kind == JobKind.unpaid_trial:
                lo = hi = 0

            digest = hashlib.md5(f"{title}:{row.get('link')}".encode()).hexdigest()[:8]
            idx = start_index + len(jobs)
            published = (row.get("published_date") or "").strip()
            kwargs = dict(
                job_id=f"job-kaggle-{digest}",
                title=title[:140],
                description=desc[:4000]
                + "\n\n[Source: Kaggle upwork-job-postings-dataset-2024-50k-records; sampled for GigBid demo]",
                required_skills=skills,
                budget=Budget(min=float(lo), max=float(hi), type=btype),
                duration_days=14,
                connects_cost=8 if kind == JobKind.normal else 12,
                client_id=clients[idx % len(clients)],
                category="Kaggle Upwork sample",
                kind=kind,
                warning_signals=warnings,
                screening_questions=["Share a similar project."],
                proposals_count=0,
                tags=["kaggle", "real_world_sample"],
            )
            if published:
                kwargs["created_at"] = published
            jobs.append(Job(**kwargs))
    return jobs
