import json
from pathlib import Path

from agent.handoffs import (
    ComplianceVerdict,
    Critique,
    FitReport,
    JobSpec,
    ProposalDraft,
    RiskReport,
)

SNAP = Path(__file__).parent / "schema_snapshot.json"


def _schema():
    models = [JobSpec, RiskReport, FitReport, ProposalDraft, Critique, ComplianceVerdict]
    return {m.__name__: m.model_json_schema() for m in models}


def test_schema_snapshot():
    current = _schema()
    if not SNAP.exists():
        SNAP.write_text(json.dumps(current, indent=2), encoding="utf-8")
    expected = json.loads(SNAP.read_text(encoding="utf-8"))
    assert set(current) == set(expected)
    for name in current:
        assert current[name]["title"] == expected[name]["title"]
