"""Explicit owned-kind operator command; no API credential reaches the worker."""

import argparse
import json
import runpy
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def execute(demo, workload: str) -> dict:
    evidence = demo.root / ".local/evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    for name in ("investigation-job.json", "investigation-network.json"):
        (evidence / name).write_text('{"passed":false,"status":"not_verified"}\n')
    state = demo.owned()
    if state.get("status") != "installed" or state.get("profile") != "full":
        raise ValueError("An installed owned full profile is required")
    image = state["image"]
    repository, tag = image.rsplit(":", 1)
    rendered = demo.command(
        "helm",
        "template",
        "market-explorer",
        "infra/helm/market-explorer",
        "--namespace",
        "bluecrest",
        "--set",
        "gateway.enabled=true",
        "--set",
        "networkPolicy.enabled=true",
        "--set",
        "investigation.enabled=true",
        "--set",
        f"image.repository={repository}",
        "--set",
        f"image.tag={tag}",
        "--set",
        f"investigation.workload={workload}",
        timeout=30,
    )
    resources = [
        r
        for r in yaml.safe_load_all(rendered)
        if r
        and (
            r["metadata"]["name"] == "ops-investigator"
            or (r["kind"] == "NetworkPolicy" and r["metadata"]["name"] == "ops-gateway")
        )
    ]
    job = next(r for r in resources if r["kind"] == "Job")
    job["metadata"]["labels"]["bluecrest.demo/owner"] = state["owner"]
    previous = demo.kube(
        "-n", "bluecrest", "get", "job", "ops-investigator", "--ignore-not-found", "-o", "json"
    )
    if previous:
        labels = json.loads(previous).get("metadata", {}).get("labels", {})
        if (
            labels.get("bluecrest.demo/owner") != state["owner"]
            or labels.get("demo-purpose") != "investigation"
        ):
            raise ValueError("Refusing foreign investigation Job")
        demo.kube(
            "-n",
            "bluecrest",
            "delete",
            "job",
            "ops-investigator",
            "--wait=true",
            "--timeout=30s",
            timeout=35,
        )
    demo.kube(
        "-n", "bluecrest", "apply", "-f", "-", input=yaml.safe_dump_all(resources), timeout=30
    )
    demo.kube(
        "-n",
        "bluecrest",
        "wait",
        "--for=condition=complete",
        "job/ops-investigator",
        "--timeout=120s",
        timeout=125,
    )
    raw = demo.kube(
        "-n", "bluecrest", "logs", "job/ops-investigator", "-c", "investigator", timeout=10
    )
    if len(raw.encode()) > 128000:
        raise ValueError("Worker output exceeds budget")
    # Kubernetes combines container stdout/stderr. MCP emits protocol diagnostics
    # on stderr; select exactly one bounded report, never export those raw lines.
    reports = []
    for line in raw.splitlines():
        try:
            candidate = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, dict) and "status" in candidate:
            reports.append(candidate)
    if len(reports) != 1:
        raise ValueError("Worker did not emit exactly one report")
    result = reports[0]
    if result.get("status") != "completed" or not result.get("execution", {}).get("release"):
        raise ValueError("Worker did not produce completed release evidence")
    path = demo.root / ".local/evidence/investigation-job.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    verify_network(demo, state, job)
    return result


NETWORK_PROBE = r"""import json, os, socket
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
checks = {'api_token_absent': not Path('/var/run/secrets/kubernetes.io/serviceaccount/token').exists()}
headers = {'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPS_GATEWAY_TOKEN']}
with urlopen(Request('http://ops-gateway:8080/v1/get_workload_health',data=b'{}',headers=headers),timeout=10) as r:
    checks['gateway_allowed'] = r.status == 200 and json.loads(r.read(128000)).get('state') == 'connected'
try:
    urlopen(Request('http://ops-gateway:8080/v1/get_deployment_details',data=b'{"workload_id":"forbidden"}',headers=headers),timeout=10)
except HTTPError as e:
    checks['workload_rejected'] = e.code == 400
for name, host, port in [('api_denied','kubernetes.default.svc',443),('cross_namespace_denied','desk-feed.desk-aurora.svc',8501),('unexpected_destination_denied','bluecrest-monitoring-kube-prometheus.monitoring.svc',9090)]:
    address = socket.gethostbyname(host)
    try:
        with socket.create_connection((address,port),timeout=3):
            checks[name] = False
    except (TimeoutError, OSError):
        checks[name] = True
print(json.dumps(checks))
if len(checks) != 6 or not all(checks.values()): raise SystemExit(1)
"""


def verify_network(demo, state, job):
    """A second finite Job uses the same identity/selectors, never a host probe."""
    import copy

    probe = copy.deepcopy(job)
    name = "ops-investigator-network-proof"
    probe["metadata"]["name"] = name
    previous = demo.kube("-n", "bluecrest", "get", "job", name, "--ignore-not-found", "-o", "json")
    if previous:
        labels = json.loads(previous).get("metadata", {}).get("labels", {})
        if (
            labels.get("bluecrest.demo/owner") != state["owner"]
            or labels.get("demo-purpose") != "investigation"
        ):
            raise ValueError("Refusing foreign network proof Job")
        demo.kube(
            "-n", "bluecrest", "delete", "job", name, "--wait=true", "--timeout=30s", timeout=35
        )
    probe["spec"]["activeDeadlineSeconds"] = 60
    probe["spec"]["template"]["spec"]["containers"][0]["command"] = ["python", "-c", NETWORK_PROBE]
    probe["spec"]["template"]["spec"]["containers"][0].pop("args", None)
    demo.kube("-n", "bluecrest", "create", "-f", "-", input=json.dumps(probe), timeout=20)
    demo.kube(
        "-n",
        "bluecrest",
        "wait",
        "--for=condition=complete",
        "job/" + name,
        "--timeout=75s",
        timeout=80,
    )
    checks = json.loads(demo.kube("-n", "bluecrest", "logs", "job/" + name, timeout=10))
    expected = {
        "api_token_absent",
        "gateway_allowed",
        "workload_rejected",
        "api_denied",
        "cross_namespace_denied",
        "unexpected_destination_denied",
    }
    if set(checks) != expected or any(type(v) is not bool or not v for v in checks.values()):
        raise ValueError("Worker network boundary was not established")
    output = demo.root / ".local/evidence/investigation-network.json"
    output.write_text(json.dumps({"passed": True, "checks": checks}, indent=2) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workload", choices=["market-explorer", "incident-demo"], default="market-explorer"
    )
    args = parser.parse_args()
    demo = runpy.run_path(str(ROOT / "scripts/demo.py"))["Demo"]()
    try:
        execute(demo, args.workload)
    except Exception:
        print("Investigation Job failed; no passing evidence is inferred")
        return 1
    print("Completed scripted investigation saved under .local/evidence/investigation-job.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
