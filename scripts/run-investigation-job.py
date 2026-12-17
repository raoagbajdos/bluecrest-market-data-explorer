"""Explicit owned-kind operator command; no API credential reaches the worker."""

import argparse
import json
import runpy
from datetime import UTC, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def execute(demo, workload: str, *, overnight: bool = False) -> dict:
    evidence = demo.root / ".local/evidence"
    evidence.mkdir(parents=True, exist_ok=True)
    for name in (
        "investigation-job.json",
        "investigation-network.json",
        "investigation-cancellation.json",
    ):
        (evidence / name).write_text('{"passed":false,"status":"not_verified"}\n')
    state = demo.owned()
    if state.get("status") != "installed" or state.get("profile") != "full":
        raise ValueError("An installed owned full profile is required")
    image = state["image"]
    deployed = json.loads(
        demo.kube("-n", "bluecrest", "get", "deployment", "market-explorer", "-o", "json")
    )
    if [c["image"] for c in deployed["spec"]["template"]["spec"]["containers"]] != [image]:
        raise ValueError("Recorded application image does not match deployment")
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
        "--set",
        f"investigation.overnight={str(overnight).lower()}",
        "--set-file",
        "target.registryJson=" + str(demo.directory / "target-registry.json"),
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
    for resource in resources:
        kind, name = resource["kind"], resource["metadata"]["name"]
        if kind != "Job":
            verify_existing_resource(demo, kind, name, state["owner"])
        if name == "ops-investigator":
            resource["metadata"].setdefault("labels", {}).update(
                {"bluecrest.demo/owner": state["owner"], "demo-purpose": "investigation"}
            )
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
    validate_worker_report(result, workload, state)
    pods = json.loads(
        demo.kube("-n", "bluecrest", "get", "pods", "-l", "job-name=ops-investigator", "-o", "json")
    )["items"]
    if len(pods) != 1 or [c["image"] for c in pods[0]["spec"]["containers"]] != [image]:
        raise ValueError("Worker image differs from owned build")
    actual_job = json.loads(
        demo.kube("-n", "bluecrest", "get", "job", "ops-investigator", "-o", "json")
    )
    uid = actual_job.get("metadata", {}).get("uid")
    if not uid or not any(
        r.get("kind") == "Job" and r.get("uid") == uid
        for r in pods[0]["metadata"].get("ownerReferences", [])
    ):
        raise ValueError("Worker Pod ownership mismatch")
    app_pods = json.loads(
        demo.kube("-n", "bluecrest", "get", "pods", "-l", "app=market-explorer", "-o", "json")
    )["items"]
    expected_ids = {
        c.get("imageID")
        for pod in app_pods
        for c in pod.get("status", {}).get("containerStatuses", [])
        if c.get("ready")
    }
    actual_ids = {c.get("imageID") for c in pods[0].get("status", {}).get("containerStatuses", [])}
    if not actual_ids or None in actual_ids or actual_ids != expected_ids:
        raise ValueError("Worker runtime image digest differs from ready application")
    path = demo.root / ".local/evidence/investigation-job.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    verify_network(demo, state, job)
    verify_cancellation(demo, state, job)
    return result


def verify_existing_resource(
    demo, kind: str, name: str, owner: str, *, namespace: str = "bluecrest"
) -> None:
    raw = demo.kube("-n", namespace, "get", kind, name, "--ignore-not-found", "-o", "json")
    if not raw:
        return
    metadata = json.loads(raw).get("metadata", {})
    if namespace == "bluecrest" and name == "ops-gateway" and kind == "NetworkPolicy":
        annotations = metadata.get("annotations", {})
        if (
            annotations.get("meta.helm.sh/release-name") == "market-explorer"
            and annotations.get("meta.helm.sh/release-namespace") == "bluecrest"
            and metadata.get("labels", {}).get("app.kubernetes.io/managed-by") == "Helm"
        ):
            return
    elif (
        metadata.get("labels", {}).get("bluecrest.demo/owner") == owner
        and metadata.get("labels", {}).get("demo-purpose") == "investigation"
    ):
        return
    raise ValueError("Refusing unrelated investigation resource")


def validate_worker_report(result: dict, workload: str, state: dict) -> None:
    from market_explorer.agent_release import CURRENT_RELEASE_VERSION, load_release
    from market_explorer.result_models import validate_incident_output

    if result.get("status") != "completed" or result.get("termination_reason") != "completed":
        raise ValueError("Worker did not complete")
    expected = load_release(
        role="operations", release_id=f"operations-{CURRENT_RELEASE_VERSION}"
    ).identity()
    if result.get("release") != expected or result.get("execution", {}).get("release") != expected:
        raise ValueError("Worker release identity mismatch")
    if result["execution"].get("commit") != state.get("commit"):
        raise ValueError("Worker build commit mismatch")
    from market_explorer.targets import load_target

    target = load_target()
    if (
        target.environment != "kind-bluecrest-demo"
        or not target.configured
        or result.get("target") != target.safe_identity(verified=True)
    ):
        raise ValueError("Worker target identity mismatch")
    execution = result["execution"]
    if execution.get("target") != result["target"]:
        raise ValueError("Worker execution target mismatch")
    assessed = datetime.fromisoformat(result["assessment_at"])
    started = datetime.fromisoformat(execution["start"])
    ended = datetime.fromisoformat(execution["end"])
    if not all(
        t.tzinfo is not None for t in (assessed, started, ended)
    ) or not started <= assessed <= ended <= datetime.now(UTC):
        raise ValueError("Worker assessment time is not bound to execution")
    if not 0 <= (datetime.now(UTC) - ended).total_seconds() <= 120:
        raise ValueError("Worker report is stale; current Job acceptance requires a fresh result")
    period = result.get("observation_period", {})
    validate_incident_output(
        result,
        workload,
        {
            "start": period.get("start"),
            "end": period.get("end"),
            "assessment_at": result["assessment_at"],
            "target": target.safe_identity(verified=True),
        },
    )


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
    except TimeoutError:
        checks[name] = True
    except OSError:
        checks[name] = False
print(json.dumps(checks))
if len(checks) != 6 or not all(checks.values()): raise SystemExit(1)
"""


CONTROL_PROBE = """import json,socket
checks={}
for name,host,port in [('api','kubernetes.default.svc',443),('desk','desk-feed.desk-aurora.svc',8501),('prometheus','bluecrest-monitoring-kube-prometheus.monitoring.svc',9090)]:
    try:
        with socket.create_connection((socket.gethostbyname(host),port),timeout=3): checks[name]=True
    except OSError:
        checks[name]=False
print(json.dumps(checks))
if not all(checks.values()): raise SystemExit(1)
"""


def verify_network(demo, state, job):
    """A second finite Job uses the same identity/selectors, never a host probe."""
    import copy

    output = demo.root / ".local/evidence/investigation-network.json"
    output.parent.mkdir(parents=True, exist_ok=True)

    # Retain the attempted stage even when kubectl wait raises. Stage names are
    # fixed metadata; raw Pod messages, logs, credentials and manifests stay out.
    def stage(name):
        output.write_text(
            json.dumps({"passed": False, "status": "not_verified", "stage": name}) + "\n"
        )

    stage("positive_control")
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
    control = copy.deepcopy(probe)
    control["metadata"]["name"] = "ops-investigator-control-proof"
    # Desk ingress explicitly admits monitoring, not arbitrary bluecrest Pods.
    # The positive control tests target availability from that approved source;
    # it is not the restricted worker and receives neither token nor credential.
    control["metadata"]["namespace"] = "monitoring"
    control["spec"]["template"]["spec"]["serviceAccountName"] = "default"
    control["spec"]["template"]["spec"]["automountServiceAccountToken"] = False
    verify_existing_resource(
        demo, "Job", control["metadata"]["name"], state["owner"], namespace="monitoring"
    )
    previous_control = demo.kube(
        "-n",
        "monitoring",
        "get",
        "job",
        control["metadata"]["name"],
        "--ignore-not-found",
        "-o",
        "json",
    )
    if previous_control:
        demo.kube(
            "-n",
            "monitoring",
            "delete",
            "job",
            control["metadata"]["name"],
            "--wait=true",
            "--timeout=30s",
            timeout=35,
        )
    control["spec"]["template"]["metadata"]["labels"] = {"app": "ops-investigator-control"}
    container = control["spec"]["template"]["spec"]["containers"][0]
    container["command"] = ["python", "-c", CONTROL_PROBE]
    container.pop("args", None)
    container["env"] = [{"name": "HOME", "value": "/tmp"}]
    # This availability control runs in monitoring, where bluecrest's target
    # ConfigMap does not exist. It needs only sockets and scratch space: carrying
    # the worker mount would prevent startup, rather than test network availability.
    control["spec"]["template"]["spec"]["volumes"] = [
        v
        for v in control["spec"]["template"]["spec"].get("volumes", [])
        if v.get("name") == "tmp" and "emptyDir" in v
    ]
    container["volumeMounts"] = [
        m for m in container.get("volumeMounts", []) if m.get("name") == "tmp"
    ]
    demo.kube("-n", "monitoring", "create", "-f", "-", input=json.dumps(control), timeout=20)
    demo.kube(
        "-n",
        "monitoring",
        "wait",
        "--for=condition=complete",
        "job/" + control["metadata"]["name"],
        "--timeout=60s",
        timeout=65,
    )
    positive = json.loads(
        demo.kube("-n", "monitoring", "logs", "job/" + control["metadata"]["name"], timeout=10)
    )
    if positive != {"api": True, "desk": True, "prometheus": True}:
        raise ValueError("Destination positive controls unavailable")
    stage("restricted_worker_probe")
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


def verify_cancellation(demo, state, job):
    """Prove operator cancellation stops a finite Pod, not just deletes its Job.

    This sleeping control has no gateway credential and performs no external
    action. It tests controller cleanup separately from MCP timeout semantics.
    """
    import copy

    name = "ops-investigator-cancel-proof"
    output = demo.root / ".local/evidence/investigation-cancellation.json"
    output.write_text('{"passed":false}\n')
    verify_existing_resource(demo, "Job", name, state["owner"])
    previous = demo.kube("-n", "bluecrest", "get", "job", name, "--ignore-not-found", "-o", "json")
    if previous:
        demo.kube(
            "-n",
            "bluecrest",
            "delete",
            "job",
            name,
            "--cascade=foreground",
            "--wait=true",
            "--timeout=30s",
            timeout=35,
        )
    control = copy.deepcopy(job)
    control["metadata"]["name"] = name
    container = control["spec"]["template"]["spec"]["containers"][0]
    container["command"] = ["python", "-c", "import time; time.sleep(60)"]
    container.pop("args", None)
    container["env"] = [{"name": "HOME", "value": "/tmp"}]
    # This availability control runs in monitoring, where bluecrest's target
    # ConfigMap does not exist. It needs only sockets and scratch space: carrying
    # the worker mount would prevent startup, rather than test network availability.
    control["spec"]["template"]["spec"]["volumes"] = [
        v
        for v in control["spec"]["template"]["spec"].get("volumes", [])
        if v.get("name") == "tmp" and "emptyDir" in v
    ]
    container["volumeMounts"] = [
        m for m in container.get("volumeMounts", []) if m.get("name") == "tmp"
    ]
    demo.kube("-n", "bluecrest", "create", "-f", "-", input=json.dumps(control), timeout=20)
    demo.kube(
        "-n",
        "bluecrest",
        "wait",
        "--for=condition=Ready",
        "pod",
        "-l",
        "job-name=" + name,
        "--timeout=30s",
        timeout=35,
    )
    demo.kube(
        "-n",
        "bluecrest",
        "delete",
        "job",
        name,
        "--cascade=foreground",
        "--wait=true",
        "--timeout=45s",
        timeout=50,
    )
    remaining = json.loads(
        demo.kube("-n", "bluecrest", "get", "pods", "-l", "job-name=" + name, "-o", "json")
    )
    if remaining.get("items") != []:
        raise ValueError("Cancelled worker control Pod is still present")
    output.write_text(json.dumps({"passed": True, "job_deleted": True, "pods_absent": True}) + "\n")


def retain_failure(demo) -> None:
    """Keep finite failure metadata before teardown; never copy raw logs/messages.

    A timed-out Job may still print a useful bounded runtime report. Capture its
    status and last tool, rather than losing that evidence when wait raises.
    Ownership is checked before reading any Job or Pod, including failure paths.
    """
    allowed_status = {
        "completed",
        "rejected",
        "timeout",
        "source_unavailable",
        "budget_exhausted",
        "model_budget",
        "tool_budget",
        "failed",
    }
    allowed_outcomes = allowed_status | {
        "success",
        "error",
        "cancelled",
        "policy_denied",
        "dependency_failure",
        "unavailable",
    }
    allowed_reasons = {
        "Completed",
        "Error",
        "OOMKilled",
        "ContainerCannotRun",
        "CreateContainerConfigError",
        "CreateContainerError",
        "ContainerCreating",
        "PodInitializing",
        "ImagePullBackOff",
        "ErrImagePull",
        "CrashLoopBackOff",
        "DeadlineExceeded",
    }
    report = {"passed": False, "jobs": []}
    try:
        state = demo.owned()
        from market_explorer.ops_service import OPERATIONS

        for namespace, name in [
            ("bluecrest", "ops-investigator"),
            ("monitoring", "ops-investigator-control-proof"),
            ("bluecrest", "ops-investigator-network-proof"),
            ("bluecrest", "ops-investigator-cancel-proof"),
        ]:
            try:
                raw = demo.kube(
                    "-n",
                    namespace,
                    "get",
                    "job",
                    name,
                    "--ignore-not-found",
                    "-o",
                    "json",
                    timeout=5,
                )
                if not raw:
                    continue
                job = json.loads(raw)
                labels = job.get("metadata", {}).get("labels", {})
                if (
                    labels.get("bluecrest.demo/owner") != state["owner"]
                    or labels.get("demo-purpose") != "investigation"
                ):
                    continue
                row = {"namespace": namespace, "job": name, "pods": []}
                pods = json.loads(
                    demo.kube(
                        "-n",
                        namespace,
                        "get",
                        "pods",
                        "-l",
                        "job-name=" + name,
                        "-o",
                        "json",
                        timeout=5,
                    )
                )
                for pod in pods.get("items", [])[:4]:
                    status = pod.get("status", {})
                    phase = status.get("phase")
                    safe = {
                        "phase": (
                            phase
                            if phase in {"Pending", "Running", "Succeeded", "Failed", "Unknown"}
                            else "unavailable"
                        ),
                        "containers": [],
                    }
                    for container in status.get("containerStatuses", [])[:2]:
                        current = container.get("state", {})
                        value = current.get("terminated") or current.get("waiting") or {}
                        reason = value.get("reason")
                        item = {"reason": reason if reason in allowed_reasons else "unavailable"}
                        if type(value.get("exitCode")) is int and 0 <= value["exitCode"] <= 255:
                            item["exit_code"] = value["exitCode"]
                        safe["containers"].append(item)
                    row["pods"].append(safe)
                report["jobs"].append(row)
                try:
                    logs = demo.kube(
                        "-n",
                        namespace,
                        "logs",
                        "job/" + name,
                        "--tail=20",
                        "--limit-bytes=128000",
                        timeout=5,
                    )
                    if len(logs.encode()) > 128000:
                        continue
                    for line in logs.splitlines():
                        try:
                            payload = json.loads(line)
                        except ValueError:
                            continue
                        if not isinstance(payload, dict):
                            continue
                        if payload.get("status") in allowed_status:
                            row["worker_status"] = payload["status"]
                            execution = payload.get("execution", {})
                            if isinstance(execution, dict):
                                budget = execution.get("budget", {})
                                row["budget"] = {
                                    k: v
                                    for k, v in budget.items()
                                    if k in {"model", "tool", "retry", "active"}
                                    and type(v) is int
                                    and 0
                                    <= v
                                    <= {"model": 7, "tool": 6, "retry": 0, "active": 1}[k]
                                }
                                row["tools"] = [
                                    {"tool": e["tool"], "outcome": e["outcome"]}
                                    for e in execution.get("events", [])[:8]
                                    if isinstance(e, dict)
                                    and e.get("tool") in OPERATIONS
                                    and e.get("outcome") in allowed_outcomes
                                ]
                            row["observation_states"] = [
                                e["state"]
                                for e in payload.get("evidence", [])[:8]
                                if isinstance(e, dict)
                                and e.get("state")
                                in {"connected", "unavailable", "stale", "warming_up", "withheld"}
                            ]
                        checks = {
                            k: v
                            for k, v in payload.items()
                            if k
                            in {
                                "api",
                                "desk",
                                "prometheus",
                                "api_token_absent",
                                "gateway_allowed",
                                "workload_rejected",
                                "api_denied",
                                "cross_namespace_denied",
                                "unexpected_destination_denied",
                            }
                            and type(v) is bool
                        }
                        if checks:
                            row["checks"] = checks
                except Exception:
                    row["structured_logs"] = "unavailable"
            except Exception:
                continue
    except Exception:
        report["ownership"] = "unavailable"
    output = demo.root / ".local/evidence/investigation-failure.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, sort_keys=True, allow_nan=False) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--workload", choices=["market-explorer", "incident-demo"], default="market-explorer"
    )
    parser.add_argument(
        "--overnight", action="store_true", help="Run the bounded five-read SRE plan"
    )
    args = parser.parse_args()
    demo = runpy.run_path(str(ROOT / "scripts/demo.py"))["Demo"]()
    try:
        execute(demo, args.workload, overnight=args.overnight)
    except Exception:
        retain_failure(demo)
        print("Investigation Job failed; no passing evidence is inferred")
        return 1
    print("Completed scripted investigation saved under .local/evidence/investigation-job.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
