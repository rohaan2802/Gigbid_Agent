"""Tiny import + behaviour checks for every major package."""

from __future__ import annotations


def test_import_agent_llm():
    from agent.llm import resolve_model

    m = resolve_model(None)
    assert isinstance(m, str) and m


def test_import_rag_verify():
    from rag.verify import verify_claims

    out = verify_claims(
        "We built a RAG chatbot with FastAPI.",
        [{"id": "e1", "title": "FAQ bot", "snippet": "Built FastAPI RAG chatbot for client FAQ.", "text": "Built FastAPI RAG chatbot."}],
    )
    assert isinstance(out, list)


def test_import_handoffs():
    from agent.handoffs import JobSpec, RiskReport

    spec = JobSpec(job_id="j1", title="T")
    assert spec.job_id == "j1"
    assert RiskReport(score=0.1, flags=[], explanation="ok").recommendation


def test_risk_assessor_unknown_kind():
    from agent.nodes.risk_assessor import assess_risk

    r = assess_risk({"title": "x", "description": "normal work", "kind": "normal"})
    assert hasattr(r, "score")
    assert 0 <= r.score <= 1


def test_gigsim_store_load():
    from gigsim.seed import run_seed
    from gigsim.store import STORE

    run_seed(force=False)
    assert STORE.load() or len(STORE.jobs) > 0
    assert len(STORE.jobs) >= 50


def test_persona_files_exist():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    candidates = [
        root / "personas",
        root / "data" / "personas",
        root / "rag" / "personas",
        root / "agent" / "prompts",
    ]
    found = next((p for p in candidates if p.exists() and any(p.iterdir())), None)
    assert found is not None, f"no persona/prompt folder under {root}"
