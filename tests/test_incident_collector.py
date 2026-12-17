"""Controlled collector checks; these do not claim actual cluster connectivity."""

import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("incident_report", Path("scripts/incident-report.py"))
assert spec and spec.loader
collector = importlib.util.module_from_spec(spec)
spec.loader.exec_module(collector)


@pytest.mark.parametrize(
    "missing",
    ["connected", "dataplane", "ready_endpoints", "available", "expected_phase", "matching_fact"],
)
def test_every_availability_observation_is_required(missing):
    observations = dict(
        connected=True,
        dataplane=True,
        ready_endpoints=1,
        available=1,
        expected_phase=True,
        matching_fact=True,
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
