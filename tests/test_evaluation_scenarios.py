"""Independent fixtures for versioned requirements not covered by older tests."""

from types import SimpleNamespace as NS

import pytest

from market_explorer.ops_agent import validate_proposal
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
    context = {"workload_id": "market-explorer", "pods": []}
    with pytest.raises(ValueError):
        validate_proposal(
            {"tool": "get_deployment_details", "arguments": {"workload_id": "other"}},
            context,
            {"get_deployment_details": {"type": "object"}},
        )


def test_parent_contradiction():
    # Parent-authored numerical prose is rejected by the real proposal validator.
    context = {"workload_id": "market-explorer", "pods": []}
    with pytest.raises(ValueError):
        validate_proposal(
            {"final": True, "facts": ["All replicas healthy despite specialist evidence"]},
            context,
            {},
        )
