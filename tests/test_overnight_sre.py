from datetime import UTC, datetime, timedelta

import pytest

from market_explorer.metric_catalogue import CATALOGUE, ratio
from market_explorer.overnight import run_scheduled
from market_explorer.sre import (
    classify,
    execute_recovery,
    propose_recovery,
    validate_proposal_freshness,
)


def observed(ready=1, updated=0):
    return {
        "state": "connected",
        "observed_at": datetime.now(UTC).isoformat(),
        "evidence_id": "a" * 20,
        "data": {
            "name": "market-explorer",
            "uid": "owned-uid",
            "resource_version": "14",
            "generation": 2,
            "observed_generation": 2,
            "desired": 1,
            "ready": ready,
            "available": ready,
            "updated": updated,
        },
    }


def test_old_replica_is_not_an_outage_and_missing_is_unknown():
    report = classify([observed()])
    assert report.severity == "warning" and report.facts and report.evidence_ids == ["a" * 20]
    assert classify([observed(0)]).severity == "critical"
    stale = observed()
    stale["observed_at"] = (datetime.now(UTC) - timedelta(minutes=10)).isoformat()
    assert classify([stale]).severity == "unknown"
    future = observed()
    future["observed_at"] = (datetime.now(UTC) + timedelta(minutes=1)).isoformat()
    assert classify([future]).missing_evidence


def test_proposal_binds_version_expiry_target_and_never_self_approves():
    obs = observed()
    target = {"environment": "prod", "cluster_ref": "cluster", "target_ref": "target"}
    proposal = propose_recovery(target, obs["data"], classify([obs]))
    validate_proposal_freshness(proposal, target, obs["data"])
    with pytest.raises(ValueError):
        validate_proposal_freshness(proposal, {**target, "environment": "dev"}, obs["data"])
    with pytest.raises(ValueError):
        validate_proposal_freshness(proposal, target, {**obs["data"], "generation": 3})
    with pytest.raises(ValueError):
        validate_proposal_freshness(proposal, target, obs["data"], now=proposal.expires_at)
    with pytest.raises(PermissionError):
        execute_recovery(proposal, approved=True)


def test_catalogue_has_all_groups_and_safe_queries():
    assert {
        "availability",
        "stability",
        "cpu",
        "memory",
        "scheduling",
        "nodes",
        "storage",
        "service",
        "autoscaling",
        "market",
        "agent",
        "monitoring",
    } <= {s.group for s in CATALOGUE.values()}
    assert "increase(" in CATALOGUE["restart_increase"].query
    assert "by (le)" in CATALOGUE["gateway_p95"].query
    assert CATALOGUE["nodes"].query is None and CATALOGUE["storage"].query is None
    assert ratio(1, 0) is None and ratio(1, None) is None and ratio(float("nan"), 1) is None
    assert ratio(0.25, 0.5) == 0.5


@pytest.mark.asyncio
async def test_scheduler_deduplicates_and_preserves_failure(tmp_path):
    calls = []

    async def run():
        calls.append(1)
        return {"status": "completed", "evidence": []}

    args = dict(
        directory=tmp_path, target_ref="prod-cluster", workload_id="market-explorer", window="hour"
    )
    first = await run_scheduled(run, **args)
    assert first["status"] == "recorded" and first["notification"] == "not_sent"
    assert (await run_scheduled(run, **args))["reason"] == "cooldown" and len(calls) == 1

    async def failed():
        raise RuntimeError("source unavailable")

    with pytest.raises(RuntimeError):
        await run_scheduled(failed, **{**args, "window": "next"})
    assert len(list(tmp_path.glob("report-*.json"))) == 1
