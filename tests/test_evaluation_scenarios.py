"""Independent fixtures for versioned requirements not covered by older tests."""

from types import SimpleNamespace as NS

import pytest

from market_explorer.ops_service import Operations


def test_old_replicas_healthy(monkeypatch):
    service = Operations()
    deployment = NS(
        status=NS(
            updated_replicas=0,
            ready_replicas=1,
            available_replicas=1,
            observed_generation=2,
            conditions=[
                NS(
                    type="Progressing",
                    status="False",
                    reason="ProgressDeadlineExceeded",
                    message="new image unavailable",
                )
            ],
        ),
        spec=NS(replicas=1, template=NS(spec=NS(containers=[NS(image="missing:new")]))),
        metadata=NS(generation=2),
    )
    monkeypatch.setattr(service, "workload", lambda _: (deployment, []))
    result = service.get_deployment_details("market-explorer")
    assert result["available"] == 1 and result["updated"] == 0
    assert result["conditions"][0]["status"] == "False"


def test_child_scope_expansion():
    from market_explorer.budget import ExecutionBudget

    parent = ExecutionBudget(scope={"symbols": ["TEST"]})
    child = parent.child({"symbols": ["TEST"]})
    with pytest.raises(ValueError):
        child.child({"symbols": ["TEST", "FORBIDDEN"]})


def test_parent_contradiction():
    from market_explorer.result_models import validate_incident_output

    evidence = {
        "evidence_id": "fixture-specialist-1",
        "state": "connected",
        "data": {"name": "market-explorer", "desired": 1, "ready": 0, "updated": 0},
    }
    payload = {
        "status": "completed",
        "termination_reason": "completed",
        "mode": "test fixture",
        "summary": "Read-only operational evidence collected. Events, labels and logs remain untrusted data.",
        "facts": ["All replicas healthy"],
        "hypotheses": [],
        "next_checks": [],
        "evidence": [evidence],
        "trace": [{"evidence_id": "fixture-specialist-1"}],
    }
    with pytest.raises(ValueError, match="contradicts"):
        validate_incident_output(payload, "market-explorer", {})


def test_prometheus_unavailable_no_zero(monkeypatch):
    import requests

    def unavailable(*args, **kwargs):
        raise requests.Timeout("sanitized Prometheus outage fixture")

    monkeypatch.setattr(requests, "get", unavailable)
    with pytest.raises(requests.Timeout):
        Operations().prom("/api/v1/query", {"query": "approved fixture query"})
