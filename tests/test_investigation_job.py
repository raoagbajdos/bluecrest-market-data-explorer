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
