"""Host-only real alert acceptance; no agent capability or model calls.

A rule's evaluation time is not its input sample time. Recovery requires a fresh
positive Progressing=true source as well as absence of pending/firing instances.
"""

import argparse
import contextlib
import json
import math
import os
import re
import runpy
import selectors
import subprocess
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

import requests

JSON = dict[str, Any]  # External JSON has heterogeneous fields checked below.
AlertState = Literal["firing", "resolved"]

ROOT = Path(__file__).resolve().parents[1]
NAME = "DeploymentRolloutStalled"
EXPR = 'kube_deployment_status_condition{namespace="bluecrest",deployment=~"market-explorer|incident-demo",condition="Progressing",status="false"} == 1'
SELECTOR = 'kube_deployment_status_condition{namespace="bluecrest",deployment="incident-demo",condition="Progressing",status="%s"}'


def exact_query(query: object) -> bool:
    # Prometheus may stringify matcher order differently; permit only the same
    # four fixed matchers, fixed metric and exact comparison, never another query.
    if not isinstance(query, str):
        return False
    match = re.fullmatch(r"\s*kube_deployment_status_condition\s*\{([^{}]+)\}\s*==\s*1\s*", query)
    if not match:
        return False

    def matchers(text: str) -> list[tuple[str, ...]] | None:
        tokens = text.split(",")
        parsed = [
            re.fullmatch(r'\s*([a-z_]+)\s*(=~|=)\s*("[^"\\]*")\s*', token) for token in tokens
        ]
        return sorted(token.groups() for token in parsed) if all(parsed) else None

    expected = EXPR.split("{", 1)[1].split("}", 1)[0]
    return matchers(match[1]) == matchers(expected)


def inspect(rules: JSON, values: JSON, stamps: JSON, state: AlertState, now: float) -> str:
    """Inspect only the fixed rule and fixed scoped metric vector; fail closed.

    Example: a query evaluated at epoch 1,000 may still return a source sampled
    at 800. Its query response time looks current, but timestamp(metric) returns
    800: the 200-second source age exceeds 90 seconds and must be source_stale.
    """
    if rules.get("status") != "success":
        return "rule_missing"
    matches = [
        r
        for g in rules.get("data", {}).get("groups", [])
        for r in g.get("rules", [])
        if r.get("name") == NAME
    ]
    if len(matches) != 1:
        return "rule_missing"
    rule = matches[0]
    if not exact_query(rule.get("query")) or rule.get("duration") != 120:
        return "rule_definition"
    if (
        rule.get("type", "alerting") != "alerting"
        or rule.get("health") != "ok"
        or rule.get("lastError")
    ):
        return "rule_unhealthy"
    evaluated = datetime.fromisoformat(rule["lastEvaluation"].replace("Z", "+00:00"))
    if evaluated.tzinfo is None or not 0 <= now - evaluated.timestamp() <= 90:
        return "rule_stale"
    desired = "false" if state == "firing" else "true"
    for payload, timestamp in ((values, False), (stamps, True)):
        if payload.get("status") != "success":
            return "source_missing"
        data = payload.get("data", {})
        rows = data.get("result", [])
        if data.get("resultType") != "vector" or not rows:
            return "source_missing"
        for row in rows:
            labels = row.get("metric", {})
            if any(
                labels.get(k) != v
                for k, v in {
                    "namespace": "bluecrest",
                    "deployment": "incident-demo",
                    "condition": "Progressing",
                    "status": desired,
                }.items()
            ):
                return "source_scope"
            value = float(row["value"][1])
            if not math.isfinite(value):
                return "source_missing"
            if timestamp and not 0 <= now - value <= 90:
                return "source_stale"
            if not timestamp and value != 1:
                return "source_inactive"
    alerts = rule.get("alerts")
    if not isinstance(alerts, list):
        return "instance_missing"
    matching = []
    for alert in alerts:
        labels = alert.get("labels", {})
        if labels.get("alertname") != NAME:
            return "instance_scope"
        if labels.get("deployment") == "incident-demo":
            if labels.get("namespace") != "bluecrest":
                return "instance_scope"
            matching.append(alert)
    if any(a.get("state") not in {"pending", "firing"} for a in matching):
        return "instance_invalid"
    if state == "firing":
        return "verified" if any(a["state"] == "firing" for a in matching) else "not_firing"
    return "verified" if not matching else "not_resolved"


def target_uid(deployment: JSON) -> str:
    metadata = deployment.get("metadata", {})
    if (
        metadata.get("name") != "incident-demo"
        or metadata.get("namespace") != "bluecrest"
        or metadata.get("labels", {}).get("demo-purpose") != "controlled-incident"
        or not metadata.get("uid")
    ):
        raise ValueError("Incident target ownership unavailable")
    return metadata["uid"]


def wait_alert(
    fetch: Callable[[AlertState], tuple[JSON, JSON, JSON]],
    read: Callable[[], JSON],
    state: AlertState,
    observe: Callable[[JSON], None],
    *,
    timeout: float = 360,
    clock: Callable[[], float] = time.monotonic,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], float] = time.time,
) -> None:
    deadline = clock() + timeout
    uid = target_uid(read())
    attempts = 0
    while clock() < deadline:
        if target_uid(read()) != uid:
            raise ValueError("Incident target identity changed")
        attempts += 1
        try:
            reason = inspect(*fetch(state), state, now())
        except (requests.RequestException, ValueError, TypeError, KeyError, AttributeError):
            reason = "response_unavailable"
        observe({"reason": reason, "attempts": attempts})
        if target_uid(read()) != uid:
            raise ValueError("Incident target identity changed")
        if clock() >= deadline:
            break
        if reason == "verified":
            return
        sleep(min(2, max(0, deadline - clock())))
    raise TimeoutError("Incident alert acceptance deadline exceeded")


@contextlib.contextmanager
def prometheus_forward(demo):
    """Let our child bind an unused port; never connect to an existing listener."""
    args = [
        "kubectl",
        "--kubeconfig",
        str(demo.kubeconfig),
        "--context",
        "kind-bluecrest-demo",
        "-n",
        "monitoring",
        "port-forward",
        "--address",
        "127.0.0.1",
        "service/bluecrest-monitoring-kube-prometheus",
        ":9090",
    ]
    child = subprocess.Popen(
        args, env=demo.env, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True
    )
    try:
        with selectors.DefaultSelector() as selector:
            selector.register(child.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + 20
            pending = bytearray()
            while b"\n" not in pending:
                remaining = deadline - time.monotonic()
                if remaining <= 0 or not selector.select(remaining):
                    raise TimeoutError("Owned port-forward readiness timeout")
                chunk = os.read(child.stdout.fileno(), 512)
                if not chunk or len(pending) + len(chunk) > 1024:
                    raise ValueError("Owned port-forward readiness unavailable")
                pending.extend(chunk)
            line = bytes(pending).split(b"\n", 1)[0].decode("ascii").strip()
        match = re.fullmatch(r"Forwarding from 127\.0\.0\.1:([0-9]+) -> 9090", line)
        if not match or child.poll() is not None or not 1 <= int(match[1]) <= 65535:
            raise ValueError("Owned port-forward readiness unavailable")
        yield f"http://127.0.0.1:{match[1]}", child
    finally:
        child.terminate()
        try:
            child.wait(timeout=3)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=3)
        if child.stdout:
            child.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", choices=["firing", "resolved"], required=True)
    args = parser.parse_args()
    report = {"passed": False, "state": args.state, "reason": "initializing", "attempts": 0}
    path = ROOT / f".local/evidence/incidents/alert-{args.state}.json"
    path.parent.mkdir(parents=True, exist_ok=True)

    def record(update):
        report.update(update)
        path.write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")

    record({})
    try:
        demo = runpy.run_path(str(ROOT / "scripts/demo.py"))["Demo"]()
        record({"phase": "ownership"})
        demo.owned()

        def read():
            return json.loads(
                demo.kube(
                    "-n", "bluecrest", "get", "deployment", "incident-demo", "-o", "json", timeout=5
                )
            )

        target_uid(read())
        record({"phase": "forward"})
        with prometheus_forward(demo) as (base, child), requests.Session() as session:
            session.trust_env = False

            def get(route, params=None):
                if child.poll() is not None:
                    raise ValueError("Owned forward exited")
                response = session.get(
                    base + route, params=params, timeout=5, allow_redirects=False
                )
                if response.status_code != 200 or len(response.content) > 2_000_000:
                    raise ValueError("Monitoring response unavailable")
                return response.json()

            def fetch(state):
                expr = SELECTOR % ("false" if state == "firing" else "true")
                return (
                    get("/api/v1/rules", {"type": "alert"}),
                    get("/api/v1/query", {"query": expr}),
                    get("/api/v1/query", {"query": f"timestamp({expr})"}),
                )

            record({"phase": "observation"})
            wait_alert(fetch, read, args.state, record)
        demo.owned()
        record({"passed": True, "reason": "verified"})
        return 0
    except (RuntimeError, ValueError, TimeoutError, OSError, requests.RequestException):
        record(
            {
                "passed": False,
                "last_observation_reason": report["reason"],
                "reason": "acceptance_failed",
            }
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
