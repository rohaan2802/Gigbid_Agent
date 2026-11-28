"""Load CV, case studies, reviews, and past proposals into chunked documents."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
PERSONAS = ROOT / "data" / "personas"


def _chunk(text: str, size: int = 600, overlap: int = 80) -> list[str]:
    text = text.strip()
    if not text:
        return []
    if len(text) <= size:
        return [text]
    chunks = []
    i = 0
    while i < len(text):
        chunks.append(text[i : i + size])
        i += size - overlap
    return chunks


def load_documents(persona: str) -> list[dict[str, Any]]:
    base = PERSONAS / persona
    docs: list[dict[str, Any]] = []
    if not base.exists():
        return docs

    cv = base / "cv.md"
    if cv.exists():
        for i, ch in enumerate(_chunk(cv.read_text(encoding="utf-8"))):
            docs.append(
                {
                    "id": f"{persona}:cv:{i}",
                    "title": f"{persona} CV",
                    "text": ch,
                    "source": str(cv.relative_to(ROOT)),
                    "persona": persona,
                    "doc_type": "cv",
                    "skills": [],
                }
            )

    cases_json = base / "case_studies.json"
    meta_by_id = {}
    if cases_json.exists():
        meta_by_id = {c["id"]: c for c in json.loads(cases_json.read_text(encoding="utf-8"))}

    case_dir = base / "case_studies"
    if case_dir.exists():
        for path in sorted(case_dir.glob("*.md")):
            cid = path.stem
            meta = meta_by_id.get(cid, {})
            text = path.read_text(encoding="utf-8")
            for i, ch in enumerate(_chunk(text)):
                docs.append(
                    {
                        "id": f"{persona}:case:{cid}:{i}",
                        "title": meta.get("title") or cid,
                        "text": ch,
                        "source": str(path.relative_to(ROOT)),
                        "persona": persona,
                        "doc_type": "case_study",
                        "skills": meta.get("skills") or [],
                        "case_id": cid,
                    }
                )

    reviews = base / "reviews.json"
    if reviews.exists():
        for rev in json.loads(reviews.read_text(encoding="utf-8")):
            docs.append(
                {
                    "id": f"{persona}:review:{rev.get('review_id')}",
                    "title": f"Review {rev.get('rating')}★",
                    "text": rev.get("text") or "",
                    "source": str(reviews.relative_to(ROOT)),
                    "persona": persona,
                    "doc_type": "review",
                    "skills": [],
                }
            )

    props = base / "past_proposals.json"
    if props.exists():
        for p in json.loads(props.read_text(encoding="utf-8")):
            text = (
                f"Past proposal outcome={p.get('outcome')}. "
                f"Job: {p.get('job_title')}. {p.get('cover_letter_excerpt')} "
                f"Notes: {p.get('notes')}"
            )
            docs.append(
                {
                    "id": f"{persona}:proposal:{p.get('proposal_id')}",
                    "title": p.get("job_title") or "past proposal",
                    "text": text,
                    "source": str(props.relative_to(ROOT)),
                    "persona": persona,
                    "doc_type": "past_proposal",
                    "skills": [],
                    "outcome": p.get("outcome"),
                }
            )

    return docs


def ingest_persona(persona: str) -> list[dict[str, Any]]:
    docs = load_documents(persona)
    out = ROOT / "data" / "index" / persona
    out.mkdir(parents=True, exist_ok=True)
    (out / "documents.json").write_text(json.dumps(docs, indent=2), encoding="utf-8")
    return docs


def ingest_persona_path(base: Path, persona_id: str | None = None) -> list[dict[str, Any]]:
    """Ingest an arbitrary persona folder (used by X3 GitHub imports under _github/)."""
    persona = persona_id or base.name
    # temporarily treat `base` as PERSONAS/<persona> by copying load logic inline
    docs: list[dict[str, Any]] = []
    cases_json = base / "case_studies.json"
    meta_by_id = {}
    if cases_json.exists():
        meta_by_id = {c["id"]: c for c in json.loads(cases_json.read_text(encoding="utf-8"))}
    case_dir = base / "case_studies"
    if case_dir.exists():
        for path in sorted(case_dir.glob("*.md")):
            cid = path.stem
            meta = meta_by_id.get(cid, {})
            text = path.read_text(encoding="utf-8")
            for i, ch in enumerate(_chunk(text)):
                docs.append(
                    {
                        "id": f"{persona}:case:{cid}:{i}",
                        "title": meta.get("title") or cid,
                        "text": ch,
                        "source": str(path),
                        "persona": persona,
                        "doc_type": "case_study",
                        "skills": meta.get("skills") or [],
                        "case_id": cid,
                    }
                )
    out = ROOT / "data" / "index" / persona
    out.mkdir(parents=True, exist_ok=True)
    (out / "documents.json").write_text(json.dumps(docs, indent=2), encoding="utf-8")
    return docs


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--persona", default="ai_ml_engineer")
    parser.add_argument("--all", action="store_true")
    args = parser.parse_args()
    personas = ["ai_ml_engineer", "fullstack_web", "data_analyst"] if args.all else [args.persona]
    for p in personas:
        docs = ingest_persona(p)
        print(f"{p}: {len(docs)} chunks")


if __name__ == "__main__":
    main()
