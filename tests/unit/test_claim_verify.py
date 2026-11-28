from rag.verify import split_claims, verify_claims


def test_split_claims():
    draft = (
        "Hi there. I built a RAG support bot that cut tickets 28%. "
        "I also invented a quantum neural chip last week. Best regards"
    )
    claims = split_claims(draft)
    assert any("RAG" in c or "tickets" in c for c in claims)


def test_verify_supported_and_unsupported():
    draft = (
        "I shipped a RAG Support Bot for SaaS Docs that reduced L1 ticket volume 28%. "
        "I single-handedly rewrote the Linux kernel networking stack in Rust."
    )
    evidence = [
        {
            "id": "rag-support-bot",
            "title": "RAG Support Bot for SaaS Docs",
            "snippet": "Reduced L1 ticket volume 28% by grounding answers in Notion.",
            "text": "Reduced L1 ticket volume 28% by grounding answers in Notion + Confluence.",
        }
    ]
    verdicts = verify_claims(draft, evidence)
    labels = {v["label"] for v in verdicts}
    assert "supported" in labels or "partly_supported" in labels
    assert any(v["label"] == "unsupported" for v in verdicts)
