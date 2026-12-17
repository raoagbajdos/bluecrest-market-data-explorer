"""Operator-only app Service proof and actual application-to-gateway routing proof.

No new Pod joins the application's Service selector. No model receives kubectl
exec. Gateway tokens stay inside the existing Pod and never enter CLI arguments.
"""

import argparse
import json
import runpy
import time
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def probe_program(profile):
    # All destinations and capabilities are repository-owned constants. Neither
    # a question nor a model-supplied URL can select this operator network probe.
    return (
        """import json, os
from urllib.request import Request, urlopen
checks = {'application_service_http': False}
try:
    with urlopen('http://market-explorer:8501/_stcore/health', timeout=8) as response:
        checks['application_service_http'] = response.status == 200 and response.read(64).strip() == b'ok'
except Exception:
    pass
"""
        + (
            """
checks['application_to_gateway_service'] = False
try:
    token = os.environ.get('OPS_GATEWAY_TOKEN', '')
    if not token or os.environ.get('OPS_GATEWAY_URL') != 'http://ops-gateway:8080':
        raise ValueError('Gateway configuration mismatch')
    request = Request('http://ops-gateway:8080/v1/get_workload_health', data=b'{}', headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token}, method='POST')
    with urlopen(request, timeout=12) as response:
        raw = response.read(256001)
        if len(raw) > 256000:
            raise ValueError('Response exceeds budget')
        body = json.loads(raw)
        checks['application_to_gateway_service'] = response.status == 200 and body.get('state') == 'connected' and isinstance(body.get('data'), list) and any(isinstance(row, dict) and row.get('name') == 'market-explorer' and type(row.get('ready')) is int and row['ready'] >= 1 for row in body['data'])
except Exception:
    pass
"""
            if profile == "full"
            else ""
        )
        + "\nprint(json.dumps(checks, sort_keys=True))\n"
    )


def application_job(demo, state):
    """An allowed-client Pod proves the app Service without joining its selector."""
    name = "bluecrest-service-routing-proof"
    labels = {
        "access": "market-explorer",
        "demo-purpose": "service-routing",
        "bluecrest.demo/owner": state["owner"],
    }
    previous = demo.kube("-n", "bluecrest", "get", "job", name, "--ignore-not-found", "-o", "json")
    if previous:
        old = json.loads(previous)
        old_labels = old.get("metadata", {}).get("labels", {})
        if any(old_labels.get(k) != labels[k] for k in ["demo-purpose", "bluecrest.demo/owner"]):
            raise ValueError("Refusing foreign routing proof Job")
        demo.kube(
            "-n", "bluecrest", "delete", "job", name, "--wait=true", "--timeout=30s", timeout=35
        )
    pod = {
        "restartPolicy": "Never",
        "automountServiceAccountToken": False,
        "securityContext": {
            "runAsNonRoot": True,
            "runAsUser": 10001,
            "runAsGroup": 10001,
            "seccompProfile": {"type": "RuntimeDefault"},
        },
        "containers": [
            {
                "name": "proof",
                "image": state["image"],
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
                    probe_program("app") + "\nif not all(checks.values()): raise SystemExit(1)\n",
                ],
            }
        ],
    }
    job = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": name, "namespace": "bluecrest", "labels": labels},
        "spec": {
            "backoffLimit": 0,
            "activeDeadlineSeconds": 30,
            "template": {"metadata": {"labels": labels}, "spec": pod},
        },
    }
    demo.kube("-n", "bluecrest", "create", "-f", "-", input=json.dumps(job), timeout=20)
    demo.kube(
        "-n",
        "bluecrest",
        "wait",
        "--for=condition=complete",
        "job/" + name,
        "--timeout=45s",
        timeout=50,
    )
    result = json.loads(demo.kube("-n", "bluecrest", "get", "job", name, "-o", "json"))
    if (
        result.get("metadata", {}).get("labels", {}).get("bluecrest.demo/owner") != state["owner"]
        or result.get("status", {}).get("succeeded") != 1
    ):
        raise ValueError("Routing proof Job did not succeed under the recorded owner")
    return True


def gateway_program():
    code = probe_program("full")
    start = code.index("checks['application_to_gateway_service']")
    return (
        "import json, os\nfrom urllib.request import Request, urlopen\nchecks = {}\n" + code[start:]
    )


def verify(demo, profile, output=None):
    """Use the production ownership guard and command boundary, not a fake runner."""
    path = Path(output) if output else demo.root / ".local/evidence/service-routing.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "at": datetime.now(UTC).isoformat(),
                "profile": profile,
                "passed": False,
                "checks": {},
            },
            indent=2,
        )
        + "\n"
    )
    state = demo.owned()
    if state.get("status") != "installed" or state.get("profile") != profile:
        raise ValueError("Installed owned profile required for routing verification")
    deployment = json.loads(
        demo.kube("-n", "bluecrest", "get", "deployment", "market-explorer", "-o", "json")
    )
    images = [c["image"] for c in deployment["spec"]["template"]["spec"]["containers"]]
    if not state.get("image") or images != [state["image"]]:
        raise ValueError("Application image differs from the recorded owned build")
    path = Path(output) if output else demo.root / ".local/evidence/service-routing.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    expected = {"application_service_http"}
    if profile == "full":
        expected.add("application_to_gateway_service")
    report = {
        "at": datetime.now(UTC).isoformat(),
        "profile": profile,
        "image": state["image"],
        "commit": state.get("commit"),
        "operator_exec": profile == "full",
        "application_probe_job": True,
        "passed": False,
        "checks": {key: False for key in sorted(expected)},
    }
    path.write_text(json.dumps(report, indent=2) + "\n")
    # The outer deadline includes transport/startup; inner fixed HTTP deadlines
    # bound the individual operations. Captured output contains booleans only.
    try:
        report["checks"]["application_service_http"] = application_job(demo, state)
        if profile == "full":
            raw = demo.kube(
                "-n",
                "bluecrest",
                "exec",
                "deployment/market-explorer",
                "-c",
                "app",
                "--",
                "python",
                "-c",
                gateway_program(),
                timeout=35,
            )
            body = json.loads(raw)
            if (
                not isinstance(body, dict)
                or set(body) != {"application_to_gateway_service"}
                or any(type(v) is not bool for v in body.values())
            ):
                raise ValueError("Malformed bounded gateway observation")
            report["checks"].update(body)
        report["passed"] = all(report["checks"].values())
    except Exception:
        report["error"] = (
            "Routing command failed or returned an invalid observation; raw output omitted"
        )
    path.write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        raise ValueError("Required Service routing proof failed; inspect selected boolean report")
    return report


def bounded_runner(runner, clock=time.monotonic):
    """A shared deadline covers ownership, waits and exec under outer180s."""
    deadline = clock() + 165

    def call(args, **kwargs):
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("Service routing overall deadline exhausted")
        kwargs["timeout"] = min(kwargs.get("timeout", 30), remaining)
        return runner(args, **kwargs)

    return call


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=["app", "full"], required=True)
    args = parser.parse_args()
    module = runpy.run_path(str(ROOT / "scripts/demo.py"))
    demo = module["Demo"]()
    demo.run = bounded_runner(demo.run)
    try:
        report = verify(demo, args.profile)
    except Exception:
        print(
            "Service routing verification failed; ownership/image/API or network proof unavailable"
        )
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
