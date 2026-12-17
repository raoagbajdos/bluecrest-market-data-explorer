from datetime import UTC, datetime

import pytest

from market_explorer.ops_agent import findings
from market_explorer.ops_service import envelope
from market_explorer.result_models import validate_incident_output


def test_execution_identity_uses_trusted_build_sha_without_git(monkeypatch):
    from market_explorer import execution
    from market_explorer.execution import commit_identity

    monkeypatch.setenv("APP_COMMIT_SHA", "a" * 40)
    monkeypatch.setattr(
        execution.subprocess,
        "check_output",
        lambda *a, **k: pytest.fail("Build identity must not need Git"),
    )
    assert commit_identity() == "a" * 40


CONTEXT = {"start": "2026-01-01T00:00:00+00:00", "end": "2026-01-01T00:15:00+00:00"}


def valid_payload():
    evidence = [
        envelope(
            data={"name": "market-explorer", "desired": 1, "ready": 0, "updated": 0},
            observed_at=datetime.now(UTC).isoformat(),
        )
    ]
    return {
        "workload_id": "market-explorer",
        "observation_period": CONTEXT,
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


def test_parent_cannot_misrepresent_specialist_or_hide_failure():
    payload = valid_payload()
    assert validate_incident_output(payload, "market-explorer", CONTEXT)["facts"]
    with pytest.raises(ValueError):
        validate_incident_output(
            {**payload, "facts": ["Everything healthy"]}, "market-explorer", CONTEXT
        )
    with pytest.raises(ValueError):
        validate_incident_output(
            {**payload, "summary": "Everything healthy"}, "market-explorer", CONTEXT
        )
    payload["evidence"] = [envelope(state="unavailable")]
    with pytest.raises(ValueError):
        validate_incident_output(payload, "market-explorer", CONTEXT)


@pytest.mark.parametrize("change", ["workload", "period", "missing", "fabricated"])
def test_identity_period_and_evidence_are_required(change):
    payload = valid_payload()
    if change == "workload":
        payload["workload_id"] = "other"
    elif change == "period":
        payload["observation_period"] = {**CONTEXT, "end": "2099-01-01"}
    elif change == "missing":
        del payload["observation_period"]
    else:
        payload["evidence"][0]["evidence_id"] = "fabricated"
    with pytest.raises(ValueError):
        validate_incident_output(payload, "market-explorer", CONTEXT)


def test_execution_events_sanitize_and_capture_actual_step_budget():
    from market_explorer.budget import ExecutionBudget
    from market_explorer.execution import finish, record, stamp, tool_event

    budget = ExecutionBudget()
    execution = record("market", "scripted", budget)
    tool_event(
        execution,
        budget,
        "describe_dataset",
        {"symbol": "CREST_A", "token": "SECRET", "question": "PRIVATE", "logs": "UNRESTRICTED"},
        stamp(),
        "success",
        "reference",
    )
    event = execution["events"][0]
    assert event["start"] <= event["end"]
    assert event["outcome"] == "success"
    assert event["approved_arguments"] == {"symbol": "CREST_A"}
    assert event["budget_consumption"]["model"] == 0

    class Provider:
        pass

    output = finish(execution, {"status": "completed", "trace": []}, budget, Provider())
    import json

    serialized = json.dumps(output)
    assert (
        "SECRET" not in serialized
        and "PRIVATE" not in serialized
        and "UNRESTRICTED" not in serialized
    )
    assert output["execution"]["events"] == [event]


def test_stale_deployment_cannot_be_presented_as_current_facts():
    from datetime import timedelta

    stale = envelope(
        data={"name": "market-explorer", "desired": 1, "ready": 1, "updated": 1},
        state="stale",
        observed_at=(datetime.now(UTC) - timedelta(days=1)).isoformat(),
    )
    assert findings([stale]) == []


def test_typed_fabricated_assessment_is_rejected_independently():
    from market_explorer.sre import classify

    payload = valid_payload()
    assessed = datetime.now(UTC)
    context = {**CONTEXT, "assessment_at": assessed.isoformat()}
    payload["assessment_at"] = context["assessment_at"]
    payload["assessment"] = classify(payload["evidence"], now=assessed).model_dump()
    assert validate_incident_output(payload, "market-explorer", context)["assessment"]
    payload["assessment"]["severity"] = "info"
    with pytest.raises(ValueError, match="Assessment contradicts"):
        validate_incident_output(payload, "market-explorer", context)
