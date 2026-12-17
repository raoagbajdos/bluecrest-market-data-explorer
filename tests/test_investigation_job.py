"""Worker boundary and rendered-chart contracts; live traffic is a separate gate."""

import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

from market_explorer.investigation_job import run

HELM = Path(__file__).resolve().parents[3] / "bin/helm"


def render(*values):
    helm = os.environ.get("HELM_BINARY", str(Path(__file__).resolve().parents[3] / "bin/helm"))
    # The coordinator supplies the pinned workspace binary in PATH in CI.
    import shutil

    helm = shutil.which("helm") or helm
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


def test_worker_requires_gateway_and_policy():
    assert render("--set", "investigation.enabled=true").returncode != 0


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
