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
    target = {
        "environment": "prod",
        "cluster_ref": "cluster",
        "target_ref": "target",
        "verified": True,
    }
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


@pytest.mark.asyncio
async def test_cancelled_collection_does_not_write_success_report(tmp_path):
    import asyncio

    async def cancelled():
        raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await run_scheduled(
            cancelled,
            directory=tmp_path,
            target_ref="prod",
            workload_id="market-explorer",
            window="hour",
        )
    assert not list(tmp_path.glob("report-*.json"))


def test_metric_threshold_is_cited_and_bad_reference_is_not_exported():
    row = observed()
    row["data"] = {
        "metric_id": "cpu_throttling",
        "series": [{"values": [[datetime.now(UTC).timestamp(), 0.4]]}],
    }
    report = classify([row])
    assert report.severity == "warning" and "ratio" in report.facts[0]
    row["evidence_id"] = "PRIVATE_CONTENT_12345"
    assert not classify([row]).facts


def test_unverified_target_cannot_propose_recovery():
    row = observed()
    with pytest.raises(ValueError, match="Verified target"):
        propose_recovery({"verified": False}, row["data"], classify([row]))


def test_recent_query_cannot_refresh_old_source_metric():
    row = observed()
    row["data"] = {"metric_id": "cpu_throttling", "series": [{"values": [[1, 0.4]]}]}
    report = classify([row])
    assert report.severity == "unknown"
    assert "metric_samples_unavailable" in report.missing_evidence


@pytest.mark.asyncio
async def test_scheduler_rejects_unbounded_local_ledger(tmp_path):
    (tmp_path / "cooldown.json").write_text("x" * 128001)

    async def unexpected():
        pytest.fail("Collection must not start with invalid state")

    with pytest.raises(ValueError, match="byte budget"):
        await run_scheduled(
            unexpected,
            directory=tmp_path,
            target_ref="prod",
            workload_id="market-explorer",
            window="hour",
        )


def test_old_oom_is_not_relabelled_as_current_incident():
    row = observed()
    container = {
        "termination_reason": "OOMKilled",
        "termination_time": datetime.now(UTC).isoformat(),
    }
    row["data"] = {"pods": [{"containers": [container]}]}
    assert classify([row]).severity == "warning"
    container["termination_time"] = (datetime.now(UTC) - timedelta(days=1)).isoformat()
    assert classify([row]).severity == "unknown"


def test_cancellation_and_timeout_are_not_execution_errors():
    import asyncio

    from market_explorer.metrics import Instruments

    instruments = Instruments()
    for exception, label in [(asyncio.CancelledError, "cancelled"), (TimeoutError, "timeout")]:
        with pytest.raises(exception):
            with instruments.agent_run("ops_scripted"):
                raise exception()
        assert (
            instruments.registry.get_sample_value(
                "market_agent_runs_total", {"mode": "ops_scripted", "status": label}
            )
            == 1
        )
    assert (
        instruments.registry.get_sample_value(
            "market_agent_runs_total", {"mode": "ops_scripted", "status": "error"}
        )
        is None
    )


def test_catalogue_aggregation_windows_match_queries_not_chart_ranges():
    assert CATALOGUE["cpu"].window == "2m"
    assert CATALOGUE["restart_increase"].window == "5m"
    assert CATALOGUE["memory"].window == "instantaneous"
    assert CATALOGUE["agent_errors"].window == "instantaneous"
    assert CATALOGUE["nodes"].window == "not collected"


def recovery_observation():
    now = datetime.now(UTC)
    row = observed()
    row["target"] = {"target_ref": "b" * 64, "verified": True}
    row["data"] = {
        "proposal": {
            "proposal_ref": "c" * 64,
            "operation": "review_resources",
            "execution_status": "blocked_external_authorization_required",
            "target_ref": "b" * 64,
            "observed_at": now.isoformat(),
            "expires_at": (now + timedelta(minutes=10)).isoformat(),
        }
    }
    return row


def test_current_review_only_proposal_does_not_manufacture_current_health_facts():
    report = classify([recovery_observation()])
    assert report.recovery_status == "proposed"
    assert report.severity == "unknown" and not report.facts
    assert report.confidence == "low"


@pytest.mark.parametrize(
    "changed,value",
    [
        ("proposal_ref", "private-approval-token"),
        ("operation", "exec"),
        ("execution_status", "approved"),
        ("target_ref", "d" * 64),
        ("observed_at", (datetime.now(UTC) + timedelta(minutes=1)).isoformat()),
        ("expires_at", (datetime.now(UTC) - timedelta(minutes=1)).isoformat()),
        ("expires_at", (datetime.now(UTC) + timedelta(hours=1)).isoformat()),
    ],
)
def test_wrong_scope_stale_unbounded_or_self_approved_recovery_is_not_proposed(changed, value):
    row = recovery_observation()
    row["data"]["proposal"][changed] = value
    assert classify([row]).recovery_status == "not_proposed"


def test_unverified_identity_cannot_make_a_review_proposal_current():
    row = recovery_observation()
    row["target"]["verified"] = False
    assert classify([row]).recovery_status == "not_proposed"
