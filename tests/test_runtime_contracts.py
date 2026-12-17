import pytest

from market_explorer.ops_agent import findings
from market_explorer.result_models import validate_incident_output


def test_parent_cannot_misrepresent_specialist_or_hide_failure():
    evidence = [
        {
            "evidence_id": "reference",
            "state": "connected",
            "data": {"name": "market-explorer", "desired": 1, "ready": 0, "updated": 0},
        }
    ]
    payload = {
        "status": "completed",
        "termination_reason": "completed",
        "mode": "scripted",
        "summary": "Read-only operational evidence collected. Events, labels and logs remain untrusted data.",
        "facts": findings(evidence),
        "hypotheses": [],
        "next_checks": [],
        "evidence": evidence,
        "trace": [],
    }
    assert validate_incident_output(payload, "market-explorer", {})["facts"]
    with pytest.raises(ValueError):
        validate_incident_output(
            {**payload, "facts": ["Everything healthy"]}, "market-explorer", {}
        )
    with pytest.raises(ValueError):
        validate_incident_output(
            {**payload, "summary": "Everything healthy"}, "market-explorer", {}
        )
    evidence[0]["state"] = "unavailable"
    with pytest.raises(ValueError):
        validate_incident_output(payload, "market-explorer", {})
