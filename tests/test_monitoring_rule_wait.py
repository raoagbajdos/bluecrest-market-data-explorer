"""Controlled real wait predicate: absence/error is never a healthy default."""

import copy
import runpy
from datetime import UTC, datetime
from pathlib import Path

import pytest

M = runpy.run_path(str(Path("scripts/wait-monitoring-rules.py").resolve()))
NOW = datetime(2026, 12, 17, 16, tzinfo=UTC)


def body():
    return {
        "status": "success",
        "data": {
            "groups": [
                {
                    "name": "bluecrest-demo",
                    "rules": [
                        {
                            "name": n,
                            "health": "ok",
                            "state": "inactive",
                            "lastError": "",
                            "lastEvaluation": NOW.isoformat(),
                        }
                        for n in sorted(M["EXPECTED"])
                    ],
                }
            ]
        },
    }


def clock():
    ticks = iter(range(100))
    return lambda: next(ticks)


def test_missing_then_unknown_then_actually_evaluated_rules_pass():
    missing = body()
    missing["data"]["groups"] = []
    unknown = body()
    unknown["data"]["groups"][0]["rules"][0]["health"] = "unknown"
    sequence = iter([missing, unknown, body()])
    records = []
    rows = M["wait_rules"](
        lambda t: next(sequence),
        records.append,
        clock=clock(),
        sleep=lambda _: None,
        now=lambda: NOW,
    )
    assert len(rows) == 5
    assert [r["reason"] for r in records] == [
        "rule_set_incomplete",
        "evaluation_unhealthy",
        "healthy",
    ]
    assert records[-1]["attempt"] == 3


@pytest.mark.parametrize(
    "failure", ["missing", "health", "error", "timestamp", "state", "duplicate"]
)
def test_persistent_failure_cannot_pass_and_exports_no_raw_errors(failure):
    payload = body()
    rules = payload["data"]["groups"][0]["rules"]
    if failure == "missing":
        rules.pop()
    if failure == "health":
        rules[0]["health"] = "unknown"
    if failure == "error":
        rules[0]["lastError"] = "private source expression must not escape"
    if failure == "timestamp":
        rules[0]["lastEvaluation"] = "0001-01-01T00:00:00Z"
    if failure == "state":
        rules[0]["state"] = "unknown"
    if failure == "duplicate":
        rules[0] = copy.deepcopy(rules[1])
    records = []
    with pytest.raises(TimeoutError):
        M["wait_rules"](
            lambda t: payload,
            records.append,
            timeout=5,
            clock=clock(),
            sleep=lambda _: None,
            now=lambda: NOW,
        )
    assert records and all(r["reason"] != "healthy" for r in records)
    assert "private source" not in str(records)


@pytest.mark.parametrize(
    "payload", [{}, None, {"status": "success", "data": {"groups": "invalid"}}]
)
def test_invalid_payload_fails_without_inventing_empty_success(payload):
    records = []
    with pytest.raises(ValueError):
        M["wait_rules"](lambda t: payload, records.append, clock=clock(), now=lambda: NOW)
    assert records[-1]["reason"] == "invalid_payload"


def test_fetch_timeout_is_clamped_to_remaining_deadline():
    values = []
    ticks = iter([0, 0, 3])
    missing = body()
    missing["data"]["groups"] = []
    with pytest.raises(TimeoutError):
        M["wait_rules"](
            lambda t: values.append(t) or missing,
            lambda _: None,
            timeout=3,
            clock=lambda: next(ticks),
            now=lambda: NOW,
        )
    assert values == [3]


def test_non_string_error_field_cannot_be_a_healthy_evaluation():
    payload = body()
    payload["data"]["groups"][0]["rules"][0]["lastError"] = {}
    rows, state = M["inspect_rules"](payload, now=NOW)
    assert len(rows) == 5 and state["reason"] == "invalid_payload"


def test_late_healthy_response_does_not_rescue_expired_wait():
    ticks = iter([0, 0, 91])
    records = []
    with pytest.raises(TimeoutError):
        M["wait_rules"](
            lambda timeout: body(),
            records.append,
            timeout=90,
            clock=lambda: next(ticks),
            now=lambda: NOW,
        )
    assert records[-1]["reason"] == "deadline_exceeded"


def target_body():
    return {
        "status": "success",
        "data": {
            "activeTargets": [
                {
                    "labels": {"namespace": "bluecrest", "service": service},
                    "health": "up",
                    "lastError": "",
                }
                for service in ("market-explorer", "ops-gateway")
            ]
        },
    }


def test_targets_missing_then_down_then_healthy_are_independently_required():
    missing = target_body()
    missing["data"]["activeTargets"].pop(0)
    down = target_body()
    down["data"]["activeTargets"][0]["health"] = "down"
    sequence = iter([missing, down, target_body()])
    states = []
    rows = M["wait_targets"](
        lambda timeout: next(sequence), states.append, clock=clock(), sleep=lambda _: None
    )
    assert len(rows) == 2
    assert [s["reason"] for s in states] == ["target_set_incomplete", "target_unhealthy", "healthy"]
    assert states[0]["missing_service_count"] == 1
    assert states[1]["unhealthy_target_count"] == 1


@pytest.mark.parametrize("failure", ["missing", "down", "unknown", "error", "extra_down"])
def test_persistent_target_faults_fail_with_safe_diagnostics(failure):
    payload = target_body()
    target = payload["data"]["activeTargets"][0]
    if failure == "missing":
        payload["data"]["activeTargets"].pop(0)
    if failure in {"down", "unknown"}:
        target["health"] = failure
    if failure == "error":
        target["lastError"] = "confidential source destination"
    if failure == "extra_down":
        payload["data"]["activeTargets"].append(
            {
                "labels": {"namespace": "bluecrest", "service": "extra"},
                "health": "down",
                "lastError": "",
            }
        )
    states = []
    with pytest.raises(TimeoutError):
        M["wait_targets"](
            lambda timeout: payload, states.append, timeout=5, clock=clock(), sleep=lambda _: None
        )
    assert states and not any(s["reason"] == "healthy" for s in states)
    assert "confidential source destination" not in str(states)


@pytest.mark.parametrize(
    "payload", [{}, None, {"status": "success", "data": {"activeTargets": [{}]}}]
)
def test_invalid_target_payload_cannot_be_an_empty_success(payload):
    states = []
    with pytest.raises(ValueError):
        M["wait_targets"](lambda timeout: payload, states.append, clock=clock())
    assert states[-1]["reason"] == "invalid_payload"


def test_late_healthy_targets_do_not_rescue_expired_deadline():
    ticks = iter([0, 0, 61])
    states = []
    with pytest.raises(TimeoutError):
        M["wait_targets"](
            lambda timeout: target_body(), states.append, timeout=60, clock=lambda: next(ticks)
        )
    assert states[-1]["reason"] == "deadline_exceeded"
