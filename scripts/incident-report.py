"""Operator evidence collector: fixed local resources, no mutation/model credential."""

import asyncio
import json
import os
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen

from market_explorer.ops_agent import ScriptedProvider, investigate

K = ["kubectl", "--context", "kind-bluecrest-demo", "-n", "bluecrest"]


def resource(kind, name):
    raw = subprocess.check_output([*K, "get", kind, name, "-o", "json"], timeout=15)
    return json.loads(raw)


def main():
    subprocess.run([sys.executable, "scripts/demo.py", "assert-owned"], check=True, timeout=20)
    recovered = "--recovered" in sys.argv
    deployment = resource("deployment", "incident-demo")
    status = deployment.get("status", {})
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
        answer = asyncio.run(
            investigate(
                "Explain the incident-demo rollout from permitted evidence",
                workload_id="incident-demo",
                provider=ScriptedProvider(),
            )
        )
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
        "connectivity_limit": "API-server port-forward; does not establish Service dataplane connectivity",
        "agent_status": answer["status"],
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
    expected_phase = (
        status.get("updatedReplicas", 0) == desired and status.get("readyReplicas", 0) == desired
        if recovered
        else failed_revision
    )
    report["verified"] = (
        connected
        and ready_endpoints > 0
        and status.get("availableReplicas", 0) > 0
        and expected_phase
        and report["agent_deployment_claim_matches_observation"]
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
