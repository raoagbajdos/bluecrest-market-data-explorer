"""Worker boundary and rendered-chart contracts; live traffic is a separate gate."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from market_explorer.investigation_job import run


def render(*values):
    workspace_helm = Path(__file__).resolve().parents[1] / ".local/bin/helm"
    # An explicit test binary wins; otherwise prefer the pinned local install.
    # A missing prerequisite fails with guidance, rather than skipping the contract.
    helm = os.environ.get("HELM_BINARY") or (
        str(workspace_helm) if workspace_helm.is_file() else shutil.which("helm")
    )
    if not helm:
        raise RuntimeError("Install pinned tools with bash scripts/install-demo-tools.sh")
    result = subprocess.run(
        [helm, "template", "market-explorer", "infra/helm/market-explorer", *values],
        capture_output=True,
        text=True,
        timeout=20,
    )
    return result


def test_default_has_no_investigator_job():
    result = render()
    assert result.returncode == 0, result.stderr
    assert not any(r and r["kind"] == "Job" for r in yaml.safe_load_all(result.stdout))


@pytest.mark.parametrize("extra", [[], ["--set", "gateway.enabled=true"]])
def test_worker_requires_gateway_and_policy(extra):
    assert render("--set", "investigation.enabled=true", *extra).returncode != 0


def test_rendered_worker_has_no_api_identity_or_public_egress():
    result = render(
        "--set",
        "investigation.enabled=true",
        "--set",
        "gateway.enabled=true",
        "--set",
        "networkPolicy.enabled=true",
    )
    assert result.returncode == 0, result.stderr
    resources = [r for r in yaml.safe_load_all(result.stdout) if r]
    job = next(r for r in resources if r["kind"] == "Job")
    pod = job["spec"]["template"]["spec"]
    container = pod["containers"][0]
    assert pod["automountServiceAccountToken"] is False
    assert pod["securityContext"]["runAsNonRoot"]
    assert container["securityContext"]["readOnlyRootFilesystem"]
    assert container["env"][-1]["valueFrom"]["secretKeyRef"]["name"] == "ops-gateway-auth"
    assert job["spec"]["backoffLimit"] == 0 and job["spec"]["activeDeadlineSeconds"] <= 180
    assert job["spec"]["template"]["metadata"]["labels"]["app"] == "ops-investigator"
    policy = next(
        r
        for r in resources
        if r["kind"] == "NetworkPolicy" and r["metadata"]["name"] == "ops-investigator"
    )
    assert [p["port"] for rule in policy["spec"]["egress"] for p in rule["ports"]] == [8080, 53, 53]
    assert "ipBlock" not in json.dumps(policy)
    gateway = next(
        r
        for r in resources
        if r["kind"] == "NetworkPolicy" and r["metadata"]["name"] == "ops-gateway"
    )
    assert any(
        rule["from"][0].get("podSelector", {}).get("matchLabels", {}).get("app")
        == "ops-investigator"
        for rule in gateway["spec"]["ingress"]
    )


@pytest.mark.asyncio
async def test_live_and_unapproved_workloads_fail_before_startup(monkeypatch):
    with pytest.raises(ValueError, match="Unsupported"):
        await run("other-desk")
    monkeypatch.setenv("OPS_AGENT_MODE", "live")
    with pytest.raises(ValueError, match="Hosted"):
        await run("market-explorer")


def operator_module():
    import runpy

    return runpy.run_path(str(Path("scripts/run-investigation-job.py").resolve()))


@pytest.mark.parametrize(
    "kind,name",
    [
        ("ServiceAccount", "ops-investigator"),
        ("NetworkPolicy", "ops-investigator"),
        ("NetworkPolicy", "ops-gateway"),
    ],
)
def test_operator_never_adopts_foreign_identity_or_policy(kind, name):
    from types import SimpleNamespace

    module = operator_module()
    demo = SimpleNamespace(kube=lambda *a, **k: '{"metadata":{"labels":{}}}')
    with pytest.raises(ValueError, match="unrelated"):
        module["verify_existing_resource"](demo, kind, name, "owned")


def test_truthy_release_is_not_completed_semantic_evidence(monkeypatch):
    from types import SimpleNamespace

    from market_explorer import agent_release

    module = operator_module()
    monkeypatch.setattr(
        agent_release,
        "load_release",
        lambda **k: SimpleNamespace(identity=lambda: {"digest": "fixture"}),
    )
    payload = {
        "status": "completed",
        "termination_reason": "completed",
        "release": {"digest": "fixture"},
        "execution": {"release": {"digest": "fixture"}, "commit": "fixture"},
    }
    with pytest.raises(ValueError):
        module["validate_worker_report"](payload, "incident-demo", {"commit": "fixture"})


def test_connection_refusal_is_not_network_policy_denial(monkeypatch, capsys):
    import socket
    import urllib.request
    from urllib.error import HTTPError

    module = operator_module()

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return b'{"state":"connected"}'

    def request(req, timeout):
        if req.full_url.endswith("get_deployment_details"):
            raise HTTPError(req.full_url, 400, "rejected", {}, None)
        return Response()

    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "fixture-only")
    monkeypatch.setattr(urllib.request, "urlopen", request)
    monkeypatch.setattr(socket, "gethostbyname", lambda _: "127.0.0.1")
    monkeypatch.setattr(
        socket,
        "create_connection",
        lambda *a, **k: (_ for _ in ()).throw(ConnectionRefusedError("not a policy drop")),
    )
    with pytest.raises(SystemExit) as e:
        exec(compile(module["NETWORK_PROBE"], "<fixed probe>", "exec"), {})
    assert e.value.code == 1
    assert not json.loads(capsys.readouterr().out)["api_denied"]


def test_cancel_proof_rejects_foreign_job_before_mutation(tmp_path):
    from types import SimpleNamespace

    module = operator_module()
    (tmp_path / ".local/evidence").mkdir(parents=True)

    def kube(*args, **kwargs):
        assert "delete" not in args and "create" not in args
        return '{"metadata":{"labels":{"bluecrest.demo/owner":"foreign"}}}'

    with pytest.raises(ValueError, match="unrelated"):
        module["verify_cancellation"](
            SimpleNamespace(root=tmp_path, kube=kube), {"owner": "ours"}, {}
        )
    assert not json.loads(
        (tmp_path / ".local/evidence/investigation-cancellation.json").read_text()
    )["passed"]


@pytest.mark.parametrize("pods_remain", [False, True])
def test_cancel_requires_pod_absence_and_removes_control_credential(tmp_path, pods_remain):
    from types import SimpleNamespace

    module = operator_module()
    (tmp_path / ".local/evidence").mkdir(parents=True)
    events = []

    def kube(*args, **kwargs):
        events.append(args)
        if "get" in args and "Job" in args or ("get" in args and "job" in args):
            return ""
        if "create" in args:
            body = json.loads(kwargs["input"])
            container = body["spec"]["template"]["spec"]["containers"][0]
            assert container["env"] == [{"name": "HOME", "value": "/tmp"}]
            assert container["command"] == ["python", "-c", "import time; time.sleep(60)"]
        if "get" in args and "pods" in args:
            return json.dumps(
                {"items": [{"metadata": {"name": "remaining"}}] if pods_remain else []}
            )
        return ""

    job = {
        "metadata": {"labels": {"demo-purpose": "investigation", "bluecrest.demo/owner": "ours"}},
        "spec": {
            "template": {
                "spec": {
                    "containers": [
                        {
                            "command": ["python", "-m", "worker"],
                            "env": [
                                {
                                    "name": "OPS_GATEWAY_TOKEN",
                                    "valueFrom": {"secretKeyRef": {"name": "secret"}},
                                }
                            ],
                        }
                    ]
                }
            }
        },
    }
    demo = SimpleNamespace(root=tmp_path, kube=kube)
    if pods_remain:
        with pytest.raises(ValueError, match="still present"):
            module["verify_cancellation"](demo, {"owner": "ours"}, job)
    else:
        module["verify_cancellation"](demo, {"owner": "ours"}, job)
    assert any("delete" in call and "--cascade=foreground" in call for call in events)
    report = json.loads((tmp_path / ".local/evidence/investigation-cancellation.json").read_text())
    assert report["passed"] is (not pods_remain)


@pytest.mark.parametrize("foreign_control", [False, True])
def test_network_positive_control_uses_monitoring_without_worker_privileges(
    tmp_path, foreign_control
):
    """A desk's approved monitoring source is the availability control, not a new ingress rule."""
    import copy
    from types import SimpleNamespace

    module = operator_module()
    (tmp_path / ".local/evidence").mkdir(parents=True)
    original = {
        "metadata": {
            "name": "ops-investigator",
            "labels": {"demo-purpose": "investigation", "bluecrest.demo/owner": "ours"},
        },
        "spec": {
            "template": {
                "metadata": {"labels": {"app": "ops-investigator"}},
                "spec": {
                    "serviceAccountName": "ops-investigator",
                    "automountServiceAccountToken": False,
                    "containers": [
                        {
                            "command": ["python", "-m", "worker"],
                            "args": ["--stdout"],
                            "env": [
                                {
                                    "name": "OPS_GATEWAY_TOKEN",
                                    "valueFrom": {"secretKeyRef": {"name": "ops-gateway-auth"}},
                                }
                            ],
                        }
                    ],
                },
            }
        },
    }
    before = copy.deepcopy(original)
    created = []
    controls = []

    def kube(*args, **kwargs):
        namespace = args[args.index("-n") + 1]
        is_control = any("ops-investigator-control-proof" in arg for arg in args)
        if is_control:
            assert namespace == "monitoring"
            controls.append(args)
        if "get" in args:
            if is_control and foreign_control:
                return '{"metadata":{"labels":{"bluecrest.demo/owner":"foreign"}}}'
            return ""
        if "create" in args:
            body = json.loads(kwargs["input"])
            created.append(body)
            pod = body["spec"]["template"]["spec"]
            if namespace == "monitoring":
                assert body["metadata"]["namespace"] == "monitoring"
                assert pod["serviceAccountName"] == "default"
                assert pod["automountServiceAccountToken"] is False
                assert pod["containers"][0]["env"] == [{"name": "HOME", "value": "/tmp"}]
                assert body["spec"]["template"]["metadata"]["labels"] == {
                    "app": "ops-investigator-control"
                }
            else:
                assert namespace == "bluecrest"
                assert pod["serviceAccountName"] == "ops-investigator"
        if "logs" in args:
            if is_control:
                return '{"api":true,"desk":true,"prometheus":true}'
            return json.dumps(
                {
                    key: True
                    for key in [
                        "api_token_absent",
                        "gateway_allowed",
                        "workload_rejected",
                        "api_denied",
                        "cross_namespace_denied",
                        "unexpected_destination_denied",
                    ]
                }
            )
        return ""

    if foreign_control:
        with pytest.raises(ValueError, match="unrelated"):
            module["verify_network"](
                SimpleNamespace(root=tmp_path, kube=kube), {"owner": "ours"}, original
            )
        assert not created
    else:
        module["verify_network"](
            SimpleNamespace(root=tmp_path, kube=kube), {"owner": "ours"}, original
        )
        assert len(created) == 2
    assert controls
    assert original == before


def test_current_worker_acceptance_refuses_replayed_historical_report(monkeypatch):
    from datetime import UTC, datetime, timedelta
    from types import SimpleNamespace

    from market_explorer import agent_release, targets

    target = targets.Target(
        environment="kind-bluecrest-demo",
        platform="kind",
        context="kind-bluecrest-demo",
        cluster_resource_id="kind://bluecrest-demo",
        cluster_uid="fixture-cluster",
        namespace_uid="fixture-namespace",
        api_server="https://fixture.invalid:6443",
    )
    monkeypatch.setattr(targets, "load_target", lambda: target)
    monkeypatch.setattr(
        agent_release,
        "load_release",
        lambda **k: SimpleNamespace(identity=lambda: {"digest": "fixture"}),
    )
    old = datetime.now(UTC) - timedelta(minutes=10)
    payload = {
        "status": "completed",
        "termination_reason": "completed",
        "release": {"digest": "fixture"},
        "target": target.safe_identity(verified=True),
        "assessment_at": old.isoformat(),
        "execution": {
            "commit": "fixture",
            "release": {"digest": "fixture"},
            "target": target.safe_identity(verified=True),
            "start": (old - timedelta(seconds=1)).isoformat(),
            "end": old.isoformat(),
        },
    }
    with pytest.raises(ValueError, match="Worker report is stale"):
        operator_module()["validate_worker_report"](
            payload, "market-explorer", {"commit": "fixture"}
        )


def test_rendered_overnight_job_selects_existing_five_read_plan():
    result = render(
        "--set",
        "investigation.enabled=true",
        "--set",
        "gateway.enabled=true",
        "--set",
        "networkPolicy.enabled=true",
        "--set",
        "investigation.overnight=true",
    )
    assert result.returncode == 0, result.stderr
    job = next(r for r in yaml.safe_load_all(result.stdout) if r and r["kind"] == "Job")
    assert "--overnight" in job["spec"]["template"]["spec"]["containers"][0]["args"]


def test_cross_namespace_control_never_mounts_worker_registry_or_credentials(tmp_path):
    from types import SimpleNamespace

    from market_explorer.targets import Target

    target = Target(
        environment="kind-bluecrest-demo",
        platform="kind",
        context="kind-bluecrest-demo",
        cluster_resource_id="kind://bluecrest-demo",
        cluster_uid="fixture-cluster",
        namespace_uid="fixture-namespace",
        api_server="https://fixture.invalid:6443",
    )
    registry = tmp_path / "registry.json"
    registry.write_text(
        json.dumps(
            {"schema_version": "1", "targets": {target.environment: target.model_dump(mode="json")}}
        )
    )
    result = render(
        "--set",
        "investigation.enabled=true",
        "--set",
        "gateway.enabled=true",
        "--set",
        "networkPolicy.enabled=true",
        "--set-file",
        "target.registryJson=" + str(registry),
    )
    assert result.returncode == 0, result.stderr
    job = next(r for r in yaml.safe_load_all(result.stdout) if r and r["kind"] == "Job")
    assert any("configMap" in v for v in job["spec"]["template"]["spec"]["volumes"])
    created = []

    class StopAfterControl(RuntimeError):
        pass

    def kube(*args, **kwargs):
        if "create" in args:
            created.append(json.loads(kwargs["input"]))
            raise StopAfterControl
        return ""

    with pytest.raises(StopAfterControl):
        operator_module()["verify_network"](
            SimpleNamespace(kube=kube, root=tmp_path), {"owner": "fixture"}, job
        )
    assert len(created) == 1
    control = created[0]
    assert control["metadata"]["namespace"] == "monitoring"
    pod = control["spec"]["template"]["spec"]
    assert pod["automountServiceAccountToken"] is False
    assert all(set(v) == {"name", "emptyDir"} for v in pod["volumes"])
    container = pod["containers"][0]
    assert container["env"] == [{"name": "HOME", "value": "/tmp"}]
    assert [m["name"] for m in container["volumeMounts"]] == ["tmp"]


def test_failure_capture_retains_only_owned_finite_diagnostics(tmp_path):
    from types import SimpleNamespace

    payload = {
        "status": "timeout",
        "execution": {
            "budget": {"tool": 3, "model": 4, "secret": "PRIVATE"},
            "events": [{"tool": "get_metric_series", "outcome": "timeout", "arguments": "PRIVATE"}],
        },
        "evidence": [{"state": "stale", "data": {"logs": "PRIVATE"}}],
        "prompt": "PRIVATE",
    }

    def kube(*args, **kwargs):
        assert kwargs["timeout"] == 5
        if "logs" in args:
            return "PRIVATE raw stderr\n" + json.dumps(payload)
        if "pods" in args:
            return json.dumps(
                {
                    "items": [
                        {
                            "status": {
                                "phase": "Failed",
                                "containerStatuses": [
                                    {
                                        "state": {
                                            "terminated": {
                                                "reason": "OOMKilled",
                                                "exitCode": 137,
                                                "message": "PRIVATE",
                                            }
                                        }
                                    }
                                ],
                            }
                        }
                    ]
                }
            )
        if "ops-investigator" in args:
            return json.dumps(
                {
                    "metadata": {
                        "labels": {"bluecrest.demo/owner": "ours", "demo-purpose": "investigation"}
                    }
                }
            )
        return ""

    operator_module()["retain_failure"](
        SimpleNamespace(root=tmp_path, owned=lambda: {"owner": "ours"}, kube=kube)
    )
    raw = (tmp_path / ".local/evidence/investigation-failure.json").read_text()
    assert "PRIVATE" not in raw
    result = json.loads(raw)
    assert result["passed"] is False
    row = result["jobs"][0]
    assert row["worker_status"] == "timeout" and row["budget"] == {"model": 4, "tool": 3}
    assert row["tools"] == [{"tool": "get_metric_series", "outcome": "timeout"}]
    assert row["observation_states"] == ["stale"]
    assert row["pods"][0]["containers"] == [{"reason": "OOMKilled", "exit_code": 137}]


def test_failure_capture_never_reads_foreign_jobs(tmp_path):
    from types import SimpleNamespace

    calls = []

    def kube(*args, **kwargs):
        calls.append(args)
        assert "logs" not in args and "pods" not in args
        return json.dumps(
            {
                "metadata": {
                    "labels": {"bluecrest.demo/owner": "foreign", "demo-purpose": "investigation"}
                }
            }
        )

    operator_module()["retain_failure"](
        SimpleNamespace(root=tmp_path, owned=lambda: {"owner": "ours"}, kube=kube)
    )
    result = json.loads((tmp_path / ".local/evidence/investigation-failure.json").read_text())
    assert len(calls) == 4 and result == {"passed": False, "jobs": []}
