import json

import pytest

from market_explorer.data_release import (
    PolicyError,
    digest,
    release_evidence,
    release_model_input,
    release_payload,
)


def test_structured_projection_is_useful_and_has_distinct_identity():
    raw = {
        "state": "connected",
        "data": {
            "name": "incident-demo",
            "ready": 1,
            "desired": 2,
            "message": "customer trade confidential",
            "labels": {"customer": "secret", "pod": "incident-demo-79dd67cf99-abcde"},
        },
        "evidence_id": "a" * 20,
    }
    safe = release_evidence(raw)
    assert safe["data"]["ready"] == 1
    assert safe["source_evidence_id"] == "a" * 20
    assert safe["evidence_id"] == digest({k: v for k, v in safe.items() if k != "evidence_id"})[:20]
    assert "confidential" not in json.dumps(safe) and "customer" not in json.dumps(safe)
    assert raw["data"]["message"] == "customer trade confidential"


def test_model_judge_and_memory_never_release_free_text():
    planted = "sk-plantedcredential123456 confidential position buy 100"
    evidence = [{"state": "connected", "data": planted, "evidence_id": "a" * 20}]
    payload = release_model_input(
        planted, {"workload_id": "incident-demo", "labels": {"customer": planted}}, evidence
    )
    assert payload["question"] == "inspect_workload"
    assert planted not in json.dumps(payload)
    assert payload["tool_results"][0]["state"] == "withheld"
    judge = release_payload(
        "judge",
        {
            "question": planted,
            "evidence": evidence,
            "candidate": {"facts": [planted], "status": "completed", "evidence_ids": ["a" * 20]},
        },
    )
    assert judge["candidate"]["status"] == "completed" and planted not in json.dumps(judge)
    assert release_payload("memory", {"advice_codes": ["check_rollout_generation", planted]})[
        "advice_codes"
    ] == ["check_rollout_generation"]


@pytest.mark.parametrize(
    "bad", [{"data": float("nan")}, {"data": "x" * 140000}, {"data": [[[[[[[[[[[[[[1]]]]]]]]]]]]]]}]
)
def test_policy_errors_never_echo_rejected_material(bad):
    with pytest.raises(PolicyError, match="policy_"):
        release_evidence(bad)


def test_nested_metrics_drop_unknown_labels_and_keep_finite_values():
    safe = release_evidence(
        {
            "state": "connected",
            "data": {
                "unit": "MiB",
                "series": [
                    {
                        "labels": {
                            "pod": "incident-demo-79dd67cf99-abcde",
                            "container": "app",
                            "position": "buy 500",
                        },
                        "values": [[1, 32.0]],
                    }
                ],
            },
        }
    )
    assert safe["data"]["series"][0]["values"] == [[1, 32.0]]
    assert "position" not in json.dumps(safe)


def test_market_values_remain_useful_and_scope_is_enforced():
    raw = {
        "dataset_id": "a" * 64,
        "symbol": "CREST_A",
        "observation_count": 3,
        "metrics": {"price_change": {"value": -1.0, "unit": "%"}},
    }
    safe = release_evidence(raw, role="market", scope={"symbols": ["CREST_A"]})
    assert safe["metrics"]["price_change"] == {"value": -1.0, "unit": "%"}
    with pytest.raises(PolicyError, match="scope"):
        release_evidence(raw, role="market", scope={"symbols": ["CREST_B"]})


@pytest.mark.parametrize("key", ["name", "symbol", "pod", "container", "workload_id"])
def test_hash_shaped_secret_is_not_a_domain_identifier(key):
    planted = "deadbeef" * 8
    raw = {
        "state": "connected",
        "data": {"series": [{"labels": {key: planted}, "values": [[1, 3.0]]}]},
    }
    assert planted not in json.dumps(release_evidence(raw))
    assert planted not in json.dumps(release_payload("judge", {"evidence": [raw]}))
    if key == "workload_id":
        with pytest.raises(PolicyError, match="policy_scope_invalid"):
            release_model_input("inspect", {key: planted}, [raw])
    else:
        assert planted not in json.dumps(release_model_input("inspect", {key: planted}, [raw]))


def test_unknown_workload_cannot_be_hidden_by_projection():
    with pytest.raises(PolicyError, match="scope"):
        release_evidence(
            {"data": {"name": "deadbeef" * 8, "desired": 1, "ready": 1}},
            scope={"workload_id": "incident-demo"},
        )


def test_numeric_label_and_nested_key_collision_are_not_metrics():
    raw = {
        "state": "connected",
        "data": {
            "unit": "MiB",
            "series": [
                {
                    "labels": {
                        "ready": 7654321,
                        "value": 7654321,
                        "pod": "incident-demo-79dd67cf99-abcde",
                        "container": "app",
                    },
                    "values": [[1, 32.0]],
                }
            ],
        },
    }
    safe = release_evidence(raw)
    assert "7654321" not in json.dumps(safe)
    assert safe["data"]["series"][0]["labels"] == {
        "pod": "incident-demo-79dd67cf99-abcde",
        "container": "app",
    }
    assert safe["data"]["series"][0]["values"] == [[1, 32.0]]
    assert "7654321" not in json.dumps(release_model_input("review", {"value": 7654321}, []))
    assert "7654321" not in json.dumps(release_evidence({"data": {"value": 7654321}}))


def test_numeric_date_and_prose_shaped_pod_names_are_not_metadata():
    safe = release_evidence(
        {
            "data": {
                "name": "incident-demo",
                "desired": 1,
                "ready": 1,
                "pods": [
                    {
                        "name": "market-explorer-password",
                        "created_at": "2026-01-01T12345678901234567890",
                    }
                ],
            }
        }
    )
    assert "password" not in json.dumps(safe)
    assert "12345678901234567890" not in json.dumps(safe)


def test_trace_export_keeps_exact_approved_arguments_without_judge_intent():
    assert release_payload(
        "trace",
        {
            "symbol": "CREST_A",
            "question": "private order sk-plantedsecret123",
            "labels": {"customer": "private"},
        },
    ) == {"symbol": "CREST_A", "labels": {}}
    assert release_payload("trace", {"symbol": "CREST_A"}) == {"symbol": "CREST_A"}


@pytest.mark.parametrize(
    "data", ["raw private event", {"name": "incident-demo", "desired": 1, "ready": 1}]
)
def test_repeated_release_preserves_transformed_identity_without_trusting_tag(data):
    first = release_evidence({"state": "connected", "data": data, "evidence_id": "a" * 20})
    assert release_evidence(first) == first
    forged = {
        **first,
        "data": {"name": "incident-demo", "desired": 1, "ready": 1, "message": "private payload"},
    }
    assert "private payload" not in json.dumps(release_evidence(forged))
