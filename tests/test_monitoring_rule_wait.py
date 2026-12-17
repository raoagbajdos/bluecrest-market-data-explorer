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
