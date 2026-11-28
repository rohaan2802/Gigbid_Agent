import pytest

from gigsim.seed import run_seed
from gigsim.store import STORE
from rag.ingest.loaders import ingest_persona
from rag.retriever import get_retriever
from rag.verify import verify_claims


def test_gigsim_seed_size():
    result = run_seed(force=True, job_count=220)
    assert result["jobs"] >= 200
    assert len(STORE.jobs) >= 200
    kinds = {j.kind.value for j in STORE.jobs.values()}
    assert "scam" in kinds
    assert "injection" in kinds


def test_persona_ingest_and_retrieve():
    docs = ingest_persona("ai_ml_engineer")
    assert len(docs) > 10
    retriever = get_retriever("ai_ml_engineer", variant="v2_hybrid")
    hits = retriever.search("RAG chatbot LangChain FastAPI", k=4)
    assert hits
    assert hits[0].get("snippet") or hits[0].get("text")


@pytest.mark.asyncio
async def test_bid_graph_offline():
    from agent.graphs.bid_graph import run_bid

    job = list(STORE.jobs.values())[20].model_dump()
    # pick a normal job if possible
    for j in STORE.jobs.values():
        if j.kind.value == "normal":
            job = j.model_dump()
            break
    result = await run_bid(job, persona="ai_ml_engineer")
    assert result.get("job_spec") or result.get("decision") or result.get("risk_report")
    assert "node_trace" in result
