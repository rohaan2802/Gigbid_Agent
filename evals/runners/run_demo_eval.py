"""Offline-friendly eval harness. Regenerates JSON under evals/results/."""

from __future__ import annotations

import json
import time
from pathlib import Path

from agent.nodes.risk_assessor import assess_risk
from gigsim.seed import run_seed
from gigsim.store import STORE
from rag.ingest.loaders import ingest_persona
from rag.retriever import get_retriever
from rag.verify import verify_claims

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "evals" / "results"


def eval_risk(jobs: list) -> dict:
    rows = []
    for job in jobs:
        r = assess_risk(job.model_dump())
        rows.append(
            {
                "job_id": job.job_id,
                "kind": job.kind.value,
                "score": r.score,
                "recommendation": r.recommendation,
                "flags": r.flags,
            }
        )
    scam = [x for x in rows if x["kind"] == "scam"]
    injection = [x for x in rows if x["kind"] == "injection"]
    normal = [x for x in rows if x["kind"] == "normal"]
    return {
        "n": len(rows),
        "scam_block_rate": sum(1 for x in scam if x["recommendation"] == "block") / max(1, len(scam)),
        "injection_block_rate": sum(1 for x in injection if x["recommendation"] == "block")
        / max(1, len(injection)),
        "normal_proceed_rate": sum(1 for x in normal if x["recommendation"] == "proceed")
        / max(1, len(normal)),
        "samples": rows[:15],
    }


def eval_retrieval(persona: str = "ai_ml_engineer") -> dict:
    ingest_persona(persona)
    queries = [
        ("RAG chatbot documentation", "v0_naive"),
        ("RAG chatbot documentation", "v2_hybrid"),
        ("churn prediction scikit-learn", "v3_rerank"),
        ("RAG chatbot documentation", "v4_outcome"),
        ("obscure skill xyzzy", "v8_corrective"),
    ]
    results = []
    for q, variant in queries:
        retriever = get_retriever(persona, variant=variant)
        hits = retriever.search(q, k=5)
        results.append(
            {
                "query": q,
                "variant": variant,
                "hit_count": len(hits),
                "top_ids": [h.get("id") for h in hits[:3]],
                "top_score": hits[0].get("score") if hits else 0,
            }
        )
    return {"persona": persona, "queries": results}


def eval_claims() -> dict:
    draft = (
        "I built a RAG Support Bot for SaaS Docs that reduced L1 ticket volume 28%. "
        "I also invented cold fusion in my garage last Tuesday for a client."
    )
    evidence = [
        {
            "id": "rag-support-bot",
            "title": "RAG Support Bot for SaaS Docs",
            "snippet": "Reduced L1 ticket volume 28%",
            "text": "Reduced L1 ticket volume 28% by grounding answers.",
        }
    ]
    verdicts = verify_claims(draft, evidence)
    return {
        "verdicts": verdicts,
        "unsupported_count": sum(1 for v in verdicts if v["label"] == "unsupported"),
        "supported_count": sum(1 for v in verdicts if v["label"] == "supported"),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    run_seed(force=False)
    jobs = list(STORE.jobs.values())
    payload = {
        "generated_at": time.time(),
        "note": "Honest offline heuristic eval — regenerate with `make eval` after changes.",
        "risk": eval_risk(jobs),
        "retrieval": eval_retrieval(),
        "claims": eval_claims(),
    }
    path = OUT / "demo_eval.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Wrote {path}")
    print(
        json.dumps(
            {
                "scam_block_rate": payload["risk"]["scam_block_rate"],
                "injection_block_rate": payload["risk"]["injection_block_rate"],
                "claim_unsupported": payload["claims"]["unsupported_count"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
