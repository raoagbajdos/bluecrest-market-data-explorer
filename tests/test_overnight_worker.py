"""Controlled worker orchestration and rendered resources, not live cluster proof."""

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from market_explorer import investigation_job as worker


@pytest.mark.asyncio
async def test_overnight_plan_uses_existing_loop_with_five_fixed_tools(monkeypatch):
    from market_explorer import agent_release

    release = object()
    monkeypatch.setattr(agent_release, "load_release", lambda **kwargs: release)
    seen = []

    async def investigate(question, **kwargs):
        assert kwargs["release"] is release
        assert kwargs["budget"].limits.model_requests == 6
        assert kwargs["budget"].limits.tool_calls == 5
        assert kwargs["budget"].limits.retries == 0
        context = {"start": "2026-12-17T00:00:00+00:00", "end": "2026-12-17T00:15:00+00:00"}
        provider = kwargs["provider"]
        for _ in range(6):
            seen.append(await provider.propose(question, context, []))
        return {"status": "completed"}

    monkeypatch.setattr(worker, "investigate", investigate)
    assert (await worker.run("incident-demo", "controlled-release", overnight=True))[
        "status"
    ] == "completed"
    assert [row.get("tool") for row in seen[:-1]] == [
        "get_deployment_details",
        "get_endpoints",
        "get_termination_summaries",
        "get_metric_series",
        "get_recovery_proposals",
    ]
    assert seen[-1] == {"final": True}
    assert seen[-3]["arguments"] == {
        "workload_id": "incident-demo",
        "metric_id": "restart_increase",
        "start": "2026-12-17T00:00:00+00:00",
        "end": "2026-12-17T00:15:00+00:00",
    }
    assert all("namespace" not in row.get("arguments", {}) for row in seen)


def configured_target():
    return SimpleNamespace(
        configured=True,
        workloads=("incident-demo",),
        safe_identity=lambda: {"target_ref": "a" * 64},
    )


@pytest.mark.asyncio
async def test_scheduled_worker_persists_failure_without_relabelling_success(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "load_target", configured_target)
    calls = []

    async def failed_report(workload, release_id, *, overnight):
        calls.append((workload, release_id, overnight))
        return {"status": "failed", "termination_reason": "source_unavailable"}

    monkeypatch.setattr(worker, "run", failed_report)
    result = await worker.scheduled_run("incident-demo", "controlled-release", tmp_path)
    assert result["status"] == "recorded" and result["investigation_status"] == "failed"
    assert result["recovery_executed"] is False and result["notification"] == "not_sent"
    assert calls == [("incident-demo", "controlled-release", True)]
    assert json.loads((tmp_path / result["report"]).read_text())["status"] == "failed"
    assert (await worker.scheduled_run("incident-demo", "controlled-release", tmp_path))[
        "status"
    ] == "suppressed"
    assert len(calls) == 1


@pytest.mark.asyncio
async def test_unconfigured_target_fails_before_scheduler_writes(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "load_target", lambda: SimpleNamespace(configured=False))
    directory = tmp_path / "not-created"
    with pytest.raises(ValueError, match="configured target"):
        await worker.scheduled_run("incident-demo", "controlled-release", directory)
    assert not directory.exists()


def test_failed_scheduled_report_is_a_failed_cli_process(monkeypatch, capsys):
    monkeypatch.setattr(
        "sys.argv",
        [
            "investigation_job",
            "--workload",
            "incident-demo",
            "--scheduled",
            "--state-directory",
            "/trusted-state",
            "--stdout",
        ],
    )

    async def failed(*args):
        return {"status": "recorded", "investigation_status": "failed"}

    monkeypatch.setattr(worker, "scheduled_run", failed)
    assert worker.main() == 1
    assert json.loads(capsys.readouterr().out)["investigation_status"] == "failed"


def test_state_directory_cannot_be_used_without_scheduled_mode(monkeypatch):
    monkeypatch.setattr(
        "sys.argv",
        [
            "investigation_job",
            "--workload",
            "incident-demo",
            "--state-directory",
            "/trusted-state",
            "--stdout",
        ],
    )
    with pytest.raises(SystemExit) as result:
        worker.main()
    assert result.value.code == 2


def render(values, tmp_path):
    path = tmp_path / "values.yaml"
    path.write_text(yaml.safe_dump(values))
    helm = Path(".local/bin/helm")
    if not helm.is_file():
        raise RuntimeError("Install pinned tools with bash scripts/install-demo-tools.sh")
    return subprocess.run(
        [str(helm), "template", "market-explorer", "infra/helm/market-explorer", "-f", str(path)],
        capture_output=True,
        text=True,
        timeout=20,
    )


def cron_values():
    return {
        "gateway": {"enabled": True},
        "networkPolicy": {"enabled": True},
        "target": {"registryJson": '{"schema_version":"1","targets":{}}'},
        "overnight": {
            "enabled": True,
            "suspend": True,
            "schedule": "0 */2 * * *",
            "workload": "incident-demo",
            "release": "operations-2.0.2",
            "existingClaim": "reviewed-overnight-state",
        },
    }


def test_cronjob_is_opt_in_and_requires_explicit_state_claim(tmp_path):
    assert "kind: CronJob" not in render({}, tmp_path).stdout
    values = cron_values()
    values["overnight"]["existingClaim"] = ""
    result = render(values, tmp_path)
    assert result.returncode != 0 and "existingClaim" in result.stderr


@pytest.mark.parametrize("missing", ["gateway", "networkPolicy", "target"])
def test_cronjob_requires_gateway_network_and_target(missing, tmp_path):
    values = cron_values()
    values[missing] = {"registryJson": ""} if missing == "target" else {"enabled": False}
    assert render(values, tmp_path).returncode != 0


def test_cronjob_has_no_api_credentials_and_uses_retained_bounded_worker(tmp_path):
    result = render(cron_values(), tmp_path)
    assert result.returncode == 0, result.stderr
    objects = [row for row in yaml.safe_load_all(result.stdout) if row]
    cron = next(row for row in objects if row["kind"] == "CronJob")
    assert cron["spec"]["suspend"] is True
    assert cron["spec"]["concurrencyPolicy"] == "Forbid"
    job = cron["spec"]["jobTemplate"]["spec"]
    assert job["backoffLimit"] == 0 and job["activeDeadlineSeconds"] == 180
    pod = job["template"]["spec"]
    assert pod["automountServiceAccountToken"] is False
    assert pod["serviceAccountName"] == "ops-overnight"
    assert job["template"]["metadata"]["labels"]["app"] == "ops-investigator"
    container = pod["containers"][0]
    assert container["command"] == ["python", "-m", "market_explorer.investigation_job"]
    assert (
        "--scheduled" in container["args"] and "/var/lib/bluecrest/overnight" in container["args"]
    )
    assert container["securityContext"]["readOnlyRootFilesystem"] is True
    env = {row["name"]: row for row in container["env"]}
    assert env["OPS_AGENT_MODE"]["value"] == "scripted"
    assert env["OPS_TARGET_REGISTRY"]["value"] == "/etc/bluecrest-target/registry.json"
    assert env["OPS_GATEWAY_TOKEN"]["valueFrom"]["secretKeyRef"]["name"] == "ops-gateway-auth"
    assert not any("AZURE" in name or "OPENAI" in name for name in env)
    volumes = {row["name"]: row for row in pod["volumes"]}
    assert volumes["state"]["persistentVolumeClaim"]["claimName"] == "reviewed-overnight-state"
    assert all("hostPath" not in row for row in volumes.values())
    assert (
        next(row for row in container["volumeMounts"] if row["name"] == "target")["readOnly"]
        is True
    )
    account = next(
        row
        for row in objects
        if row["kind"] == "ServiceAccount" and row["metadata"]["name"] == "ops-overnight"
    )
    assert account["automountServiceAccountToken"] is False


@pytest.mark.asyncio
async def test_overnight_hosted_inference_is_rejected_before_release_loading(monkeypatch):
    monkeypatch.setenv("OPS_AGENT_MODE", "live")
    with pytest.raises(ValueError, match="Hosted inference is disabled"):
        await worker.run("incident-demo", overnight=True)


def test_cronjob_opt_in_can_be_unsuspended_explicitly_and_has_gateway_route(tmp_path):
    values = cron_values()
    values["overnight"]["suspend"] = False
    result = render(values, tmp_path)
    assert result.returncode == 0, result.stderr
    objects = [row for row in yaml.safe_load_all(result.stdout) if row]
    cron = next(row for row in objects if row["kind"] == "CronJob")
    assert cron["spec"]["suspend"] is False
    policies = {row["metadata"]["name"]: row for row in objects if row["kind"] == "NetworkPolicy"}
    assert any(
        rule.get("from", [{}])[0].get("podSelector", {}).get("matchLabels", {}).get("app")
        == "ops-investigator"
        for rule in policies["ops-gateway"]["spec"]["ingress"]
    )
    assert [
        port["port"]
        for rule in policies["ops-investigator"]["spec"]["egress"]
        for port in rule["ports"]
    ] == [8080, 53, 53]
