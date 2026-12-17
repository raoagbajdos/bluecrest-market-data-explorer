"""Fixed-scope alert acceptance predicates and operator transport ownership."""

import copy
import runpy
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

M = runpy.run_path(str(Path("scripts/wait-incident-alert.py").resolve()))
NOW = 2000000000


def fixture(state="firing"):
    labels = {
        "namespace": "bluecrest",
        "deployment": "incident-demo",
        "condition": "Progressing",
        "status": "false" if state == "firing" else "true",
    }
    rule = {
        "name": M["NAME"],
        "query": M["EXPR"],
        "duration": 120,
        "health": "ok",
        "lastError": "",
        "lastEvaluation": datetime.fromtimestamp(NOW, UTC).isoformat(),
        "alerts": (
            [
                {
                    "labels": {
                        "alertname": M["NAME"],
                        "namespace": "bluecrest",
                        "deployment": "incident-demo",
                    },
                    "state": "firing",
                }
            ]
            if state == "firing"
            else []
        ),
    }
    rules = {"status": "success", "data": {"groups": [{"rules": [rule]}]}}
    values = {
        "status": "success",
        "data": {"resultType": "vector", "result": [{"metric": labels, "value": [NOW, "1"]}]},
    }
    stamps = copy.deepcopy(values)
    stamps["data"]["result"][0]["value"][1] = str(NOW)
    return rules, values, stamps


def inspect(payload, state="firing"):
    return M["inspect"](*payload, state, NOW)


@pytest.mark.parametrize("state", ["firing", "resolved"])
def test_positive_requires_fresh_positive_source(state):
    assert inspect(fixture(state), state) == "verified"


@pytest.mark.parametrize(
    "change,reason",
    [
        ("missing", "source_missing"),
        ("stale", "source_stale"),
        ("scope", "source_scope"),
        ("zero", "source_inactive"),
    ],
)
def test_resolution_never_infers_recovery_from_absence(change, reason):
    payload = fixture("resolved")
    if change == "missing":
        payload[1]["data"]["result"] = []
    elif change == "stale":
        payload[2]["data"]["result"][0]["value"] = [NOW, str(NOW - 200)]
    elif change == "scope":
        payload[1]["data"]["result"][0]["metric"]["namespace"] = "foreign"
    else:
        payload[1]["data"]["result"][0]["value"][1] = "0"
    assert inspect(payload, "resolved") == reason


@pytest.mark.parametrize(
    "change", ["health", "duration", "query", "timestamp", "missing", "duplicate"]
)
def test_bad_rule_cannot_pass(change):
    payload = fixture()
    rules = payload[0]["data"]["groups"][0]["rules"]
    if change in {"health", "duration", "query", "timestamp"}:
        key, value = {
            "health": ("health", "err"),
            "duration": ("duration", 1),
            "query": ("query", "up"),
            "timestamp": ("lastEvaluation", datetime.fromtimestamp(NOW - 200, UTC).isoformat()),
        }[change]
        rules[0][key] = value
    elif change == "missing":
        rules.clear()
    else:
        rules.append(copy.deepcopy(rules[0]))
    assert inspect(payload) != "verified"


def test_matching_instance_not_rule_global_state():
    payload = fixture()
    rule = payload[0]["data"]["groups"][0]["rules"][0]
    rule["state"] = "firing"
    rule["alerts"][0]["state"] = "pending"
    assert inspect(payload) == "not_firing"
    assert inspect(payload, "resolved") != "verified"
    rule["alerts"][0]["labels"]["namespace"] = "foreign"
    assert inspect(payload) == "instance_scope"
    rule["alerts"][0]["labels"].update(namespace="bluecrest", deployment="market-explorer")
    assert inspect(payload) == "not_firing"


def test_pending_resolution_still_waits():
    payload = fixture("resolved")
    payload[0]["data"]["groups"][0]["rules"][0]["alerts"] = [
        {
            "labels": {
                "alertname": M["NAME"],
                "namespace": "bluecrest",
                "deployment": "incident-demo",
            },
            "state": "pending",
        }
    ]
    assert inspect(payload, "resolved") == "not_resolved"


def target(uid="one"):
    return {
        "metadata": {
            "name": "incident-demo",
            "namespace": "bluecrest",
            "uid": uid,
            "labels": {"demo-purpose": "controlled-incident"},
        }
    }


def test_wait_transient_pending_then_firing_and_uid_recheck():
    pending = fixture()
    pending[0]["data"]["groups"][0]["rules"][0]["alerts"][0]["state"] = "pending"
    responses = iter([pending, fixture()])
    observations = []
    M["wait_alert"](
        lambda _: next(responses),
        target,
        "firing",
        observations.append,
        sleep=lambda _: None,
        now=lambda: NOW,
    )
    assert [x["reason"] for x in observations] == ["not_firing", "verified"]
    reads = iter([target(), target(), target("replaced")])
    with pytest.raises(ValueError, match="identity"):
        M["wait_alert"](
            lambda _: fixture(), lambda: next(reads), "firing", lambda _: None, now=lambda: NOW
        )


def test_missing_source_deadline_fails():
    ticks = iter([0, 0, 2])
    with pytest.raises(TimeoutError):
        M["wait_alert"](
            lambda _: fixture(),
            target,
            "firing",
            lambda _: None,
            timeout=1,
            clock=lambda: next(ticks),
            sleep=lambda _: None,
            now=lambda: NOW,
        )


@pytest.mark.parametrize("ready", [True, False])
def test_forward_uses_only_owned_ready_child_and_always_cleans(monkeypatch, ready):
    child = Mock()
    output = "Forwarding from 127.0.0.1:43210 -> 9090\n" if ready else "foreign listener\n"
    child.stdout.fileno.return_value = 7
    monkeypatch.setattr(M["os"], "read", lambda fd, count: output.encode())
    child.poll.return_value = None
    start = Mock(return_value=child)
    monkeypatch.setattr(M["subprocess"], "Popen", start)
    selector = Mock()
    selector.__enter__ = Mock(return_value=selector)
    selector.__exit__ = Mock(return_value=False)
    selector.select.return_value = [True]
    monkeypatch.setattr(M["selectors"], "DefaultSelector", lambda: selector)
    demo = SimpleNamespace(kubeconfig="owned-config", env={})
    if ready:
        with M["prometheus_forward"](demo) as (url, _):
            assert url == "http://127.0.0.1:43210"
    else:
        with pytest.raises(ValueError):
            with M["prometheus_forward"](demo):
                pytest.fail("A foreign listener cannot be used")
    child.terminate.assert_called_once()
    child.wait.assert_called_once_with(timeout=3)
    command = start.call_args.args[0]
    assert command[-1] == ":9090"
    assert "kind-bluecrest-demo" in command


def test_query_normalization_only_permits_exact_matchers():
    assert M["exact_query"](
        'kube_deployment_status_condition{status="false", condition="Progressing", deployment=~"market-explorer|incident-demo", namespace="bluecrest"} == 1'
    )
    assert not M["exact_query"](M["EXPR"].replace('namespace="bluecrest"', 'namespace=~".*"'))


def test_query_preserves_whitespace_inside_label_values():
    assert not M["exact_query"](
        M["EXPR"].replace('namespace="bluecrest"', 'namespace="blue crest"')
    )
    assert not M["exact_query"](
        M["EXPR"].replace(
            'deployment=~"market-explorer|incident-demo"',
            'deployment=~"market-explorer|incident- demo"',
        )
    )


def test_partial_forward_output_times_out_and_cleans(monkeypatch):
    child = Mock()
    child.stdout.fileno.return_value = 7
    monkeypatch.setattr(M["subprocess"], "Popen", lambda *a, **k: child)
    monkeypatch.setattr(M["os"], "read", lambda *a: b"Forwarding from ")
    selector = Mock()
    selector.__enter__ = Mock(return_value=selector)
    selector.__exit__ = Mock(return_value=False)
    selector.select.side_effect = [[True], []]
    monkeypatch.setattr(M["selectors"], "DefaultSelector", lambda: selector)
    with pytest.raises(TimeoutError):
        with M["prometheus_forward"](SimpleNamespace(kubeconfig="owned", env={})):
            pytest.fail("Partial readiness cannot authorise HTTP")
    child.terminate.assert_called_once()
    child.wait.assert_called_once()


def test_failed_main_preserves_last_finite_observation(monkeypatch, tmp_path):
    import contextlib
    import json
    import sys

    globals_ = M["main"].__globals__
    monkeypatch.setitem(globals_, "ROOT", tmp_path)
    demo = Mock()
    demo.kube.return_value = json.dumps(target())
    monkeypatch.setattr(M["runpy"], "run_path", lambda _: {"Demo": lambda: demo})

    @contextlib.contextmanager
    def forward(_):
        yield "http://127.0.0.1:43210", Mock()

    def fail(fetch, read, state, observe):
        observe({"reason": "source_stale", "attempts": 2})
        raise TimeoutError

    monkeypatch.setitem(globals_, "prometheus_forward", forward)
    monkeypatch.setitem(globals_, "wait_alert", fail)
    monkeypatch.setattr(sys, "argv", ["wait-incident-alert.py", "--state", "resolved"])
    assert M["main"]() == 1
    report = json.loads((tmp_path / ".local/evidence/incidents/alert-resolved.json").read_text())
    assert report["passed"] is False
    assert report["last_observation_reason"] == "source_stale"
    assert report["phase"] == "observation"
