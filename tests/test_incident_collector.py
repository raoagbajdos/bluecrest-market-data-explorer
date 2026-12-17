"""Controlled collector checks; these do not claim actual cluster connectivity."""

import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("incident_report", Path("scripts/incident-report.py"))
assert spec and spec.loader
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


@pytest.mark.parametrize(
    "missing",
    [
        "connected",
        "dataplane",
        "ready_endpoints",
        "available",
        "expected_phase",
        "matching_fact",
        "agent_status",
        "agent_termination",
    ],
)
def test_every_availability_observation_is_required(missing):
    observations = dict(
        connected=True,
        dataplane=True,
        ready_endpoints=1,
        available=1,
        expected_phase=True,
        matching_fact=True,
        agent_status="completed",
        agent_termination="completed",
    )
    assert collector.verified_observation(**observations)
    observations[missing] = 0
    assert not collector.verified_observation(**observations)


def test_foreign_probe_job_is_not_deleted(monkeypatch):
    monkeypatch.setattr(
        collector.subprocess,
        "check_output",
        lambda *a, **k: b'{"metadata":{"labels":{"owner":"someone-else"}}}',
    )
    monkeypatch.setattr(
        collector.subprocess, "run", lambda *a, **k: pytest.fail("Foreign Job must not be deleted")
    )
    with pytest.raises(ValueError, match="unrelated"):
        collector.service_dataplane("trusted-image:build")


def test_failed_http_probe_never_passes_and_has_no_api_credentials(monkeypatch):
    monkeypatch.setattr(collector.subprocess, "check_output", lambda *a, **k: b"")
    calls = []

    def run(command, **kwargs):
        calls.append(command)
        if "create" in command:
            job = json.loads(kwargs["input"])
            pod = job["spec"]["template"]["spec"]
            assert pod["automountServiceAccountToken"] is False
            assert job["spec"]["activeDeadlineSeconds"] == 30
            assert (
                "incident-demo.bluecrest.svc.cluster.local:8080"
                in pod["containers"][0]["command"][-1]
            )
            return SimpleNamespace(returncode=0)
        return SimpleNamespace(returncode=1)

    monkeypatch.setattr(collector.subprocess, "run", run)
    assert collector.service_dataplane("trusted-image:build") is False
    assert len(calls) == 2


def test_recovery_counts_cannot_hide_old_ready_replica():
    deployment = {
        "metadata": {"generation": 2},
        "spec": {"replicas": 1},
        "status": {
            "observedGeneration": 2,
            "replicas": 2,
            "updatedReplicas": 1,
            "readyReplicas": 1,
            "conditions": [
                {"type": "Progressing", "status": "False", "reason": "ProgressDeadlineExceeded"}
            ],
        },
    }
    assert collector.phase_matches(deployment, False)
    assert not collector.phase_matches(deployment, True)
    deployment["status"]["replicas"] = 1
    deployment["status"]["conditions"] = [
        {"type": "Progressing", "status": "True", "reason": "NewReplicaSetAvailable"}
    ]
    assert collector.phase_matches(deployment, True)
    deployment["status"]["observedGeneration"] = 1
    assert not collector.phase_matches(deployment, True)


@pytest.mark.parametrize(
    "status", ["timeout", "source_unavailable", "budget_exhausted", "rejected"]
)
def test_partial_agent_facts_cannot_pass_incident_gate(status):
    assert not collector.verified_observation(
        connected=True,
        dataplane=True,
        ready_endpoints=1,
        available=1,
        expected_phase=True,
        matching_fact=True,
        agent_status=status,
        agent_termination=status,
    )


@pytest.mark.asyncio
async def test_rollout_specialist_uses_real_production_mcp_roundtrip(monkeypatch, tmp_path):
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    from threading import Thread

    from market_explorer.ops_service import envelope
    from market_explorer.targets import load_target

    registry = tmp_path / "targets.json"
    registry.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "targets": {
                    "kind-bluecrest-demo": {
                        "environment": "kind-bluecrest-demo",
                        "platform": "kind",
                        "context": "kind-bluecrest-demo",
                        "namespace": "bluecrest",
                        "cluster_resource_id": "kind://bluecrest-demo",
                        "cluster_uid": "fixture-cluster",
                        "namespace_uid": "fixture-namespace",
                        "api_server": "https://fixture.invalid:6443",
                    }
                },
            }
        )
    )
    monkeypatch.setenv("OPS_TARGET_REGISTRY", str(registry))
    target = load_target()
    calls = []

    class Gateway(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.headers.get("Authorization") == "Bearer fixture-only"
            arguments = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert arguments == {"workload_id": "incident-demo"}
            calls.append(self.path)
            data = (
                {
                    "name": "incident-demo",
                    "desired": 1,
                    "ready": 1,
                    "updated": 1,
                    "available": 1,
                    "generation": 2,
                    "observed_generation": 2,
                    "pods": [],
                    "conditions": [
                        {
                            "type": "Progressing",
                            "status": "False",
                            "reason": "ProgressDeadlineExceeded",
                        }
                    ],
                }
                if self.path.endswith("get_deployment_details")
                else []
            )
            body = json.dumps(
                envelope(
                    data=data,
                    observed_at=datetime.now(UTC).isoformat(),
                    target=target.safe_identity(verified=True),
                )
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Gateway)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("OPS_GATEWAY_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "fixture-only")
    monkeypatch.setenv("OPS_AGENT_MODE", "scripted")
    try:
        answer = await collector.investigate_rollout()
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    assert answer["status"] == answer["termination_reason"] == "completed"
    assert calls == ["/v1/get_deployment_details", "/v1/get_recent_events"]
    assert len(answer["trace"]) == 2
    assert any("progress deadline" in fact for fact in answer["facts"])
