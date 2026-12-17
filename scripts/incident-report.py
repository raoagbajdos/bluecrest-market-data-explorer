"""Operator evidence collector: fixed local resources, bounded probe Job, no model credential."""

import asyncio
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

from market_explorer.budget import ExecutionBudget, Limits
from market_explorer.ops_agent import investigate
from market_explorer.provider import ScriptedSteps

ROOT = Path(__file__).resolve().parents[1]
K = [
    "kubectl",
    "--kubeconfig",
    str(ROOT / ".local/demo/kubeconfig"),
    "--context",
    "kind-bluecrest-demo",
    "-n",
    "bluecrest",
]


class RolloutProvider(ScriptedSteps):
    """Scenario-specific choices, using the unchanged production MCP/tool runner."""

    mode = "Scripted rollout investigation — no LLM used."

    def __init__(self):
        super().__init__(
            [
                {"tool": "get_deployment_details", "arguments": {"workload_id": "incident-demo"}},
                {"tool": "get_recent_events", "arguments": {"workload_id": "incident-demo"}},
                {"final": True},
            ]
        )


async def investigate_rollout():
    provider = RolloutProvider()
    answer = await investigate(
        "Explain the incident-demo rollout from permitted deployment and event evidence",
        workload_id="incident-demo",
        provider=provider,
        budget=ExecutionBudget(
            Limits(model_requests=3, tool_calls=2), scope={"workload_id": "incident-demo"}
        ),
    )
    if answer["status"] == "completed":
        provider.assert_consumed()
    return answer


def resource(kind, name):
    raw = subprocess.check_output([*K, "get", kind, name, "-o", "json"], timeout=15)
    return json.loads(raw)


def service_dataplane(image):
    """A real Pod must reach Service DNS/ClusterIP; port-forward is a separate check."""
    name = "incident-service-proof"
    raw = subprocess.check_output(
        [*K, "get", "job", name, "--ignore-not-found", "-o", "json"], timeout=15
    )
    if raw.strip():
        previous = json.loads(raw)
        if (
            previous.get("metadata", {}).get("labels", {}).get("demo-purpose")
            != "controlled-incident"
        ):
            raise ValueError("Refusing unrelated incident proof Job")
        subprocess.run(
            [*K, "delete", "job", name, "--wait=true", "--timeout=30s"], check=True, timeout=35
        )
    job = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": name, "labels": {"demo-purpose": "controlled-incident"}},
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": 30,
            "template": {
                "metadata": {"labels": {"app": name, "access": "market-explorer"}},
                "spec": {
                    "restartPolicy": "Never",
                    "automountServiceAccountToken": False,
                    "securityContext": {
                        "runAsNonRoot": True,
                        "runAsUser": 10001,
                        "runAsGroup": 10001,
                    },
                    "containers": [
                        {
                            "name": "http-proof",
                            "image": image,
                            "imagePullPolicy": "Never",
                            "resources": {
                                "requests": {"cpu": "25m", "memory": "32Mi"},
                                "limits": {"cpu": "100m", "memory": "64Mi"},
                            },
                            "securityContext": {
                                "readOnlyRootFilesystem": True,
                                "allowPrivilegeEscalation": False,
                                "capabilities": {"drop": ["ALL"]},
                            },
                            "command": [
                                "python",
                                "-c",
                                "from urllib.request import urlopen; r=urlopen('http://incident-demo.bluecrest.svc.cluster.local:8080/',timeout=8); assert r.status==200; r.read(100); r.close()",
                            ],
                        }
                    ],
                },
            },
        },
    }
    subprocess.run(
        [*K, "create", "-f", "-"], input=json.dumps(job), text=True, check=True, timeout=20
    )
    result = subprocess.run(
        [*K, "wait", "--for=condition=complete", "job/" + name, "--timeout=45s"], timeout=50
    )
    return result.returncode == 0


def verified_observation(
    *,
    connected,
    dataplane,
    ready_endpoints,
    available,
    expected_phase,
    matching_fact,
    agent_status,
    agent_termination,
):
    """Every independent observation is required; endpoint presence cannot replace HTTP."""
    return bool(
        connected
        and dataplane
        and ready_endpoints > 0
        and available > 0
        and expected_phase
        and matching_fact
        and agent_status == "completed"
        and agent_termination == "completed"
    )


def phase_matches(deployment, recovered):
    """Require current controller observations; counts alone can describe old Pods."""
    status = deployment.get("status", {})
    generation = deployment.get("metadata", {}).get("generation")
    if generation is None or status.get("observedGeneration") != generation:
        return False
    conditions = status.get("conditions", [])
    if not recovered:
        return any(
            c.get("type") == "Progressing"
            and c.get("status") == "False"
            and c.get("reason") == "ProgressDeadlineExceeded"
            for c in conditions
        )
    desired = deployment["spec"].get("replicas", 1)
    return (
        status.get("updatedReplicas", 0) == desired
        and status.get("readyReplicas", 0) == desired
        and status.get("replicas", 0) == desired
        and any(
            c.get("type") == "Progressing"
            and c.get("status") == "True"
            and c.get("reason") == "NewReplicaSetAvailable"
            for c in conditions
        )
    )


def main():
    os.chdir(ROOT)
    os.environ["PATH"] = str(ROOT / ".local/bin") + os.pathsep + os.environ.get("PATH", "")
    subprocess.run([sys.executable, "scripts/demo.py", "assert-owned"], check=True, timeout=20)
    recovered = "--recovered" in sys.argv
    deployment = resource("deployment", "incident-demo")
    deployment_retrieved_at = datetime.now(UTC).isoformat()
    status = deployment.get("status", {})
    healthy_image = resource("deployment", "market-explorer")["spec"]["template"]["spec"][
        "containers"
    ][0]["image"]
    dataplane = service_dataplane(healthy_image)
    endpoints = json.loads(
        subprocess.check_output(
            [
                *K,
                "get",
                "endpointslice",
                "-l",
                "kubernetes.io/service-name=incident-demo",
                "-o",
                "json",
            ],
            timeout=15,
        )
    )
    ready_endpoints = sum(
        endpoint.get("conditions", {}).get("ready") is True
        for item in endpoints["items"]
        for endpoint in item.get("endpoints", [])
    )
    forward = subprocess.Popen(
        [*K, "port-forward", "--address", "127.0.0.1", "service/incident-demo", "18081:8080"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    gateway = None
    time.sleep(0.3)
    if forward.poll() is not None:
        raise SystemExit("Incident port-forward failed; check occupied local port 18081")
    connected = False
    try:
        for _ in range(20):
            try:
                with urlopen("http://127.0.0.1:18081/", timeout=2) as response:
                    connected = response.status == 200
                break
            except OSError:
                time.sleep(0.5)
        if not os.environ.get("OPS_GATEWAY_URL"):
            gateway = subprocess.Popen(
                [*K, "port-forward", "--address", "127.0.0.1", "service/ops-gateway", "18080:8080"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            os.environ["OPS_GATEWAY_URL"] = "http://127.0.0.1:18080"
            time.sleep(1)
            if gateway.poll() is not None:
                raise SystemExit("Gateway port-forward failed; check occupied local port 18080")
        if not os.environ.get("OPS_GATEWAY_TOKEN"):
            os.environ["OPS_GATEWAY_TOKEN"] = Path(".local/ops-token").read_text().strip()
        os.environ["OPS_AGENT_MODE"] = "scripted"
        answer = asyncio.run(investigate_rollout())
    finally:
        for process in (forward, gateway):
            if process:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
    # Export selected fields only; no raw logs, tokens or full Kubernetes objects.
    report = {
        "generated_at": datetime.now(UTC).isoformat(),
        "deployment_retrieved_at": deployment_retrieved_at,
        "deployment_generation": deployment.get("metadata", {}).get("generation"),
        "healthy_build_image": healthy_image,
        "mode": "scripted decisions, real local observations; no live LLM",
        "image": deployment["spec"]["template"]["spec"]["containers"][0]["image"],
        "observation": {
            key: status.get(key)
            for key in (
                "observedGeneration",
                "replicas",
                "updatedReplicas",
                "readyReplicas",
                "availableReplicas",
            )
        },
        "conditions": [
            {key: row.get(key) for key in ("type", "status", "reason", "lastUpdateTime")}
            for row in status.get("conditions", [])
        ],
        "ready_service_endpoints": ready_endpoints,
        "operator_port_forward_http": connected,
        "service_dataplane_http": dataplane,
        "connectivity_limit": "Separate operator port-forward and in-cluster Service DNS/HTTP checks",
        "agent_scope": "Rollout deployment and events only; this scenario does not collect metrics or logs",
        "agent_status": answer["status"],
        "agent_termination": answer.get("termination_reason"),
        "agent_facts": answer.get("facts", []),
        "agent_evidence_ids": [row.get("evidence_id") for row in answer.get("evidence", [])],
        "recovery_requested_by_human": recovered,
        "dataset": "Not used by synthetic incident HTTP server",
    }
    desired = deployment["spec"].get("replicas", 1)
    expected_fact = (
        f"incident-demo: {status.get('readyReplicas', 0)} ready of {desired} desired replicas; "
        f"{status.get('updatedReplicas', 0)} updated."
    )
    report["agent_deployment_claim_matches_observation"] = expected_fact in answer.get("facts", [])
    failed_revision = any(
        row.get("type") == "Progressing" and row.get("status") == "False"
        for row in status.get("conditions", [])
    )
    report["failed_new_revision"] = failed_revision
    expected_phase = phase_matches(deployment, recovered)
    report["verified"] = verified_observation(
        connected=connected,
        dataplane=dataplane,
        ready_endpoints=ready_endpoints,
        available=status.get("availableReplicas", 0),
        expected_phase=expected_phase,
        matching_fact=report["agent_deployment_claim_matches_observation"],
        agent_status=answer["status"],
        agent_termination=answer.get("termination_reason"),
    )
    output = Path(".local/evidence/incidents")
    output.mkdir(parents=True, exist_ok=True)
    path = output / ("recovered.json" if recovered else "broken-revision.json")
    path.write_text(json.dumps(report, indent=2) + "\n")
    print(path)
    if not report["verified"]:
        raise SystemExit("Remaining service availability was not verified; see report")


if __name__ == "__main__":
    main()
