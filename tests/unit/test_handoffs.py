from agent.handoffs import FitReport, JobSpec, ProposalDraft, RiskReport


def test_job_spec_defaults():
    spec = JobSpec(job_id="j1", title="Test")
    assert spec.deliverables == []
    assert spec.budget.currency == "USD"


def test_risk_bounds():
    r = RiskReport(score=0.5, flags=["x"], explanation="ok")
    assert 0 <= r.score <= 1
    assert r.recommendation == "proceed"


def test_fit_and_proposal():
    f = FitReport(score=0.8, matched_skills=["Python"], missing_skills=[])
    assert f.score == 0.8
    p = ProposalDraft(job_id="j1", cover_letter="hello world " * 10)
    assert p.status == "pending_review"
