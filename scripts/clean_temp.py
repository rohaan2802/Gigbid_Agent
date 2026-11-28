#!/usr/bin/env python3
"""Remove temporary / regeneratable GigBid artifacts.

Safe by default (caches, build outputs, local DBs, seeded snapshots).
Use --deep to also remove Kaggle downloads and X3 GitHub import drafts
(those can be regenerated with token / Settings → X3).

Does NOT delete:
  - source code
  - .env / secrets
  - assignment materials
  - persona hand-authored corpora
  - docs / evals committed results
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _rm(path: Path) -> str:
    if not path.exists():
        return f"skip  {path.relative_to(ROOT)}"
    try:
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
        else:
            path.unlink(missing_ok=True)
        return f"removed {path.relative_to(ROOT)}"
    except Exception as exc:  # noqa: BLE001
        return f"fail   {path.relative_to(ROOT)} ({exc})"


def collect_targets(*, deep: bool) -> list[Path]:
    patterns_dirs = [
        "**/__pycache__",
        "**/.pytest_cache",
        "**/.ruff_cache",
        "**/.mypy_cache",
        "**/.cache",
        "apps/web/node_modules",
        "apps/web/dist",
        "apps/web/test-results",
        "apps/web/playwright-report",
        "apps/web/blob-report",
        ".eggs",
        "*.egg-info",
        "data/index",
        "data/processed",
        "tmp",
        "temp",
        "logs",
        ".langgraph_checkpoint",
    ]
    files = [
        "data/gigbid.db",
        "data/checkpoints.db",
        "data/memory.json",
        "gigsim/data/snapshot.json",
        "apps/web/tsconfig.tsbuildinfo",
    ]

    out: list[Path] = []
    for pat in patterns_dirs:
        if "*" in pat and not pat.startswith("**/"):
            out.extend(ROOT.glob(pat))
        elif pat.startswith("**/"):
            out.extend(ROOT.glob(pat))
        else:
            out.append(ROOT / pat)
    for f in files:
        out.append(ROOT / f)

    if deep:
        out.append(ROOT / "data" / "external")
        out.append(ROOT / "data" / "personas" / "_github")

    # de-dupe while preserving order
    seen: set[Path] = set()
    unique: list[Path] = []
    for p in out:
        rp = p.resolve() if p.exists() else p
        key = str(rp).lower()
        if key in seen:
            continue
        seen.add(key)
        unique.append(p)
    return unique


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Clean GigBid temporary files")
    parser.add_argument(
        "--deep",
        action="store_true",
        help="Also remove Kaggle CSV cache and X3 GitHub drafts",
    )
    parser.add_argument("--dry-run", action="store_true", help="Only print targets")
    args = parser.parse_args(argv)

    targets = collect_targets(deep=args.deep)
    print(f"GigBid clean — root: {ROOT}")
    if args.dry_run:
        for t in targets:
            mark = "EXISTS" if t.exists() else "missing"
            print(f"  [{mark}] {t.relative_to(ROOT) if t.is_relative_to(ROOT) else t}")
        return 0

    for t in targets:
        print(_rm(t))
    print("Done. Re-run `python run.py` (or npm install) to regenerate what you need.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
