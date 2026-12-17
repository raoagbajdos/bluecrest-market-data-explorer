"""Model-independent Streamlit checks for evidence labels and missing observations."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from streamlit.testing.v1 import AppTest

from market_explorer.targets import Target


def target():
    return Target(
        environment="prod",
        platform="aks",
        context="bluecrest-prod",
        namespace="bluecrest",
        cluster_resource_id="/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/demo/providers/Microsoft.ContainerService/managedClusters/prod",
        cluster_uid="cluster-prod",
        namespace_uid="namespace-prod",
        api_server="https://private-prod.example:443",
        tenant_id="22222222-2222-2222-2222-222222222222",
        subscription_id="11111111-1111-1111-1111-111111111111",
    )


def test_configured_cloud_badge_is_readonly_and_not_live_proof(monkeypatch):
    monkeypatch.setattr("market_explorer.ops_views.load_target", target)

    def unexpected(*args, **kwargs):
        raise AssertionError("Configuration display must not perform a gateway request")

    monkeypatch.setattr("market_explorer.ops_views.call", unexpected)
    app = AppTest.from_string(
        "from market_explorer.ops_views import global_context\nglobal_context()"
    ).run()
    assert not app.exception
    captions = " ".join(row.value for row in app.caption)
    assert "Configured environment: prod" in captions
    assert "live gateway verification required" in captions
    assert "Historical demo snapshot; no live market feed" in captions
    assert "private-prod.example" not in captions
    assert not app.selectbox and not app.button


def test_invalid_target_does_not_echo_configuration_or_infer_environment(monkeypatch):
    def invalid():
        raise ValueError("PRIVATE_TOKEN_AND_ENDPOINT")

    monkeypatch.setattr("market_explorer.ops_views.load_target", invalid)
    app = AppTest.from_string(
        "from market_explorer.ops_views import configured_target\nconfigured_target()"
    ).run()
    assert not app.exception
    assert "no environment or current health inferred" in app.warning[0].value
    assert "PRIVATE_TOKEN" not in app.warning[0].value


def assessment_app(payload):
    return AppTest.from_string(
        f"from market_explorer.ops_views import incident_assessment\nincident_assessment({payload!r})"
    ).run()


def test_unknown_incident_displays_missing_evidence_without_recovery_button():
    app = assessment_app(
        {
            "target": target().safe_identity(verified=True),
            "assessment": {
                "severity": "unknown",
                "confidence": "low",
                "facts": [],
                "hypotheses": [],
                "missing_evidence": ["metric_samples_unavailable"],
                "evidence_ids": [],
                "next_checks": ["verify_service_endpoints"],
            },
        }
    )
    assert not app.exception
    assert any(
        "Incident environment: prod" in row.value and "verified by gateway" in row.value
        for row in app.caption
    )
    assert any("Current health is unknown" in row.value for row in app.warning)
    text = " ".join(row.value for row in app.markdown)
    assert "Severity: unknown" in text and "Confidence: low" in text
    assert "metric_samples_unavailable" in text and "verify_service_endpoints" in text
    assert any("live execution disabled" in row.value for row in app.caption)
    assert not app.button


def test_proposed_recovery_stays_review_only_and_observed_target_is_separate():
    app = assessment_app(
        {
            "assessment": {
                "severity": "warning",
                "confidence": "high",
                "facts": ["Cited rollout divergence"],
                "hypotheses": [],
                "missing_evidence": [],
                "evidence_ids": ["a" * 20],
                "next_checks": [],
                "recovery_status": "proposed",
            }
        }
    )
    assert not app.exception
    assert any("Observed target unavailable" in row.value for row in app.warning)
    assert any("proposed for operator review only" in row.value for row in app.caption)
    assert not app.button


def test_invalid_assessment_is_unavailable_instead_of_healthy():
    app = assessment_app({"assessment": {"severity": "healthy"}})
    assert not app.exception
    assert any(
        "Assessment unavailable; no healthy state inferred" in row.value for row in app.warning
    )


def test_performance_uses_catalogue_scope_and_keeps_failed_live_data_missing(monkeypatch):
    calls = []

    def unavailable(operation, arguments=None):
        calls.append((operation, arguments))
        return {
            "state": "unavailable",
            "source": "Live gateway",
            "data": None,
            "observed_at": None,
            "fetched_at": None,
        }

    monkeypatch.setattr("market_explorer.ops_views.call", unavailable)
    app = AppTest.from_string(
        "from market_explorer.ops_views import performance\nperformance()"
    ).run()
    app.selectbox[1].set_value("gateway_p95").run()
    assert not app.exception
    captions = " ".join(row.value for row in app.caption)
    assert "seconds, p95" in captions and "Freshness limit: 120s" in captions
    assert "gateway aggregate" in captions and "Runbook: docs/RUNBOOK.md" in captions
    assert "never replaced with recorded observations" in captions
    assert any("Unavailable" in row.value for row in app.info)
    assert not app.get("plotly_chart")
    assert any(
        operation == "get_metric_series" and args["metric_id"] == "gateway_p95"
        for operation, args in calls
    )
    assert "unavailable" in json.dumps(app.dataframe[0].value.to_dict()).lower()


def test_saved_incident_cannot_follow_changed_cluster_configuration(monkeypatch):
    previous = target()
    current = previous.model_copy(update={"cluster_uid": "recreated-cluster"})
    monkeypatch.setattr("market_explorer.ops_views.load_target", lambda: current)
    saved = (
        "market-explorer",
        {"target": previous.safe_identity(verified=True), "summary": "Previous cluster finding"},
    )
    app = AppTest.from_string(
        f"import streamlit as st\nfrom market_explorer.ops_views import investigate\nst.session_state['ops_answer'] = {saved!r}\ninvestigate()"
    ).run()
    assert not app.exception
    assert any("Configured target changed" in row.value for row in app.info)
    assert not any("Previous cluster finding" in row.value for row in app.markdown)


@pytest.mark.parametrize(
    "offset_minutes,warning",
    [
        (-3, "Historical saved report"),
        (1, "future-dated"),
        (None, "freshness is unavailable"),
    ],
    ids=["historical", "future", "invalid"],
)
def test_saved_assessment_freshness_never_implies_current_health(offset_minutes, warning):
    # Collection may precede this test by minutes in the full suite. Construct
    # relative times at invocation so the future case still tests a future report.
    stamp = (
        (datetime.now(UTC) + timedelta(minutes=offset_minutes)).isoformat()
        if offset_minutes is not None
        else "PRIVATE_UNPARSEABLE_TIMESTAMP"
    )
    app = assessment_app(
        {
            "assessment_at": stamp,
            "assessment": {
                "severity": "critical",
                "confidence": "high",
                "facts": ["Earlier cited outage"],
                "hypotheses": [],
                "missing_evidence": [],
                "evidence_ids": ["a" * 20],
                "next_checks": [],
            },
        }
    )
    assert not app.exception
    assert any(
        warning in row.value and "does not establish current health" in row.value
        for row in app.warning
    )
    assert any("Saved assessment time" in row.value for row in app.caption)
    assert not any("PRIVATE_UNPARSEABLE" in row.value for row in app.caption)
    assert not app.button
