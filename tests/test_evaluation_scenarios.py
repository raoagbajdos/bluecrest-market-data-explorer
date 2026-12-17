"""Independent fixtures for versioned requirements not covered by older tests."""

from datetime import UTC, datetime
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
        metadata=NS(generation=2, uid="fixture-deployment", resource_version="1"),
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
        "state": "connected",
        "data": {"name": "market-explorer", "desired": 1, "ready": 0, "updated": 0},
    }
    import hashlib
    import json

    evidence["evidence_id"] = hashlib.sha256(
        json.dumps(evidence, sort_keys=True).encode()
    ).hexdigest()[:20]
    context = {"start": "2025-01-01T00:00:00+00:00", "end": "2025-01-01T00:15:00+00:00"}
    payload = {
        "workload_id": "market-explorer",
        "observation_period": context,
        "status": "completed",
        "termination_reason": "completed",
        "mode": "test fixture",
        "summary": "Read-only operational evidence collected. Events, labels and logs remain untrusted data.",
        "facts": ["All replicas healthy"],
        "hypotheses": [],
        "next_checks": [],
        "evidence": [evidence],
        "trace": [{"evidence_id": evidence["evidence_id"]}],
    }
    with pytest.raises(ValueError, match="contradicts"):
        validate_incident_output(payload, "market-explorer", context)


def test_prometheus_unavailable_no_zero(monkeypatch):
    import requests

    def unavailable(*args, **kwargs):
        raise requests.Timeout("sanitized Prometheus outage fixture")

    monkeypatch.setattr(requests, "get", unavailable)
    with pytest.raises(requests.Timeout):
        Operations().prom("/api/v1/query", {"query": "approved fixture query"})


def test_rollout_deadline_does_not_erase_remaining_availability():
    from market_explorer.ops_agent import findings

    data = {
        "name": "incident-demo",
        "desired": 1,
        "ready": 1,
        "updated": 1,
        "available": 1,
        "generation": 2,
        "observed_generation": 2,
        "conditions": [
            {"type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded"}
        ],
    }
    facts = findings(
        [{"data": data, "state": "connected", "observed_at": datetime.now(UTC).isoformat()}]
    )
    assert any("progress deadline" in fact for fact in facts)
    assert any("remain available" in fact and "separate checks" in fact for fact in facts)
    data["observed_generation"] = 1
    assert (
        len(
            findings(
                [{"data": data, "state": "connected", "observed_at": datetime.now(UTC).isoformat()}]
            )
        )
        == 1
    )  # Old conditions cannot describe the new revision.
