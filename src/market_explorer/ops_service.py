"""Read-only, ownership-scoped Kubernetes and Prometheus operations."""

import hashlib
import json
import math
import os
import re
from datetime import UTC, datetime

import requests
from kubernetes import client, config

OPERATIONS = {
    "get_workload_health",
    "get_deployment_details",
    "get_pod_details",
    "get_metric_series",
    "get_recent_events",
    "get_recent_logs",
    "get_active_alerts",
}
METRICS = {
    "cpu": (
        'rate(container_cpu_usage_seconds_total{selector,container!="",container!="POD"}[2m]) * 1000',
        "millicores",
    ),
    "memory": (
        'container_memory_working_set_bytes{selector,container!="",container!="POD"} / 1048576',
        "MiB",
    ),
    "cpu_requests": ('kube_pod_container_resource_requests{selector,resource="cpu"}', "cores"),
    "cpu_limits": ('kube_pod_container_resource_limits{selector,resource="cpu"}', "cores"),
    "memory_requests": (
        'kube_pod_container_resource_requests{selector,resource="memory"} / 1048576',
        "MiB",
    ),
    "memory_limits": (
        'kube_pod_container_resource_limits{selector,resource="memory"} / 1048576',
        "MiB",
    ),
    "restarts": ("kube_pod_container_status_restarts_total{selector}", "cumulative restarts"),
    "calculation_duration": (
        "rate(market_calculation_duration_seconds_sum{selector}[5m]) / rate(market_calculation_duration_seconds_count{selector}[5m])",
        "seconds, mean",
    ),
    "agent_duration": (
        "rate(market_agent_run_duration_seconds_sum{selector}[5m]) / rate(market_agent_run_duration_seconds_count{selector}[5m])",
        "seconds, mean",
    ),
    "agent_errors": ('market_agent_runs_total{selector,status!="completed"}', "cumulative runs"),
    "tool_calls": ("market_agent_tool_calls_total{selector}", "cumulative calls"),
    "tool_failures": (
        'market_agent_tool_calls_total{selector,status!="success"}',
        "cumulative calls",
    ),
}


def now():
    return datetime.now(UTC).isoformat()


def envelope(data=None, state="connected", observed_at=None, error=None):
    result = {
        "state": state,
        "source": "Live local Kubernetes / Prometheus",
        "observed_at": observed_at,
        "fetched_at": now(),
        "data": data,
        "error": error,
    }
    result["evidence_id"] = hashlib.sha256(
        json.dumps(result, sort_keys=True, default=str).encode()
    ).hexdigest()[:20]
    return result


class Operations:
    def __init__(self, api=None):
        self.namespace = os.environ.get("OPS_NAMESPACE", "bluecrest")
        self.workloads = tuple(
            os.environ.get("OPS_WORKLOADS", "market-explorer,incident-demo").split(",")
        )
        if os.environ.get("OPS_KUBE_CONTEXT", "kind-bluecrest-demo") != "kind-bluecrest-demo":
            raise ValueError("Only kind-bluecrest-demo is permitted")
        self.api = api
        self.prometheus = os.environ.get("OPS_PROMETHEUS_URL", "http://127.0.0.1:9090").rstrip("/")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        if self.api is not None and hasattr(self.api, "close"):
            self.api.close()
            self.api = None

    def connect(self):
        if self.api is None:
            if os.environ.get("OPS_IN_CLUSTER") == "true":
                config.load_incluster_config()
            else:
                path = os.environ.get("DIAGNOSTIC_KUBECONFIG")
                if not path:
                    raise RuntimeError("Restricted DIAGNOSTIC_KUBECONFIG is required")
                config.load_kube_config(path, context="kind-bluecrest-demo")
            cfg = client.Configuration.get_default_copy()
            cfg.retries = 0
            self.api = client.ApiClient(cfg)
        return client.AppsV1Api(self.api), client.CoreV1Api(self.api)

    def workload(self, workload_id):
        if workload_id not in self.workloads:
            raise ValueError("Workload outside approved scope")
        apps, core = self.connect()
        deployment = apps.read_namespaced_deployment(
            workload_id, self.namespace, _request_timeout=5
        )
        sets_page = apps.list_namespaced_replica_set(self.namespace, limit=128, _request_timeout=5)
        if getattr(sets_page.metadata, "_continue", None):
            raise RuntimeError("ReplicaSet scope exceeds list budget")
        sets = sets_page.items
        owned = {
            s.metadata.uid
            for s in sets
            if any(
                o.uid == deployment.metadata.uid and o.kind == "Deployment"
                for o in s.metadata.owner_references or []
            )
        }
        pod_page = core.list_namespaced_pod(self.namespace, limit=128, _request_timeout=5)
        if getattr(pod_page.metadata, "_continue", None):
            raise RuntimeError("Pod scope exceeds list budget")
        pods = [
            p
            for p in pod_page.items
            if any(
                o.uid in owned and o.kind == "ReplicaSet" for o in p.metadata.owner_references or []
            )
        ]
        return deployment, pods

    def pod(self, pod_id):
        if not isinstance(pod_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", pod_id):
            raise ValueError("Invalid pod identifier")
        for workload in self.workloads:
            try:
                _, pods = self.workload(workload)
            except client.ApiException as exc:
                if exc.status == 404:
                    continue
                raise
            for pod in pods:
                if pod.metadata.name == pod_id:
                    return pod
        raise ValueError("Pod outside approved ownership")

    def get_workload_health(self):
        result = []
        for name in self.workloads:
            try:
                result.append(self.get_deployment_details(name))
            except client.ApiException as exc:
                if exc.status != 404:
                    raise
        return result

    def get_deployment_details(self, workload_id):
        deployment, pods = self.workload(workload_id)
        status = deployment.status
        return {
            "name": workload_id,
            "namespace": self.namespace,
            "desired": deployment.spec.replicas,
            "updated": status.updated_replicas or 0,
            "ready": status.ready_replicas or 0,
            "available": status.available_replicas or 0,
            "observed_generation": status.observed_generation,
            "generation": deployment.metadata.generation,
            "images": [c.image for c in deployment.spec.template.spec.containers],
            "conditions": [
                {
                    "type": c.type,
                    "status": c.status,
                    "reason": c.reason,
                    "message": (c.message or "")[:1000],
                }
                for c in status.conditions or []
            ],
            "pods": [self.describe_pod(p) for p in pods],
        }

    def describe_pod(self, pod):
        created = pod.metadata.creation_timestamp
        age = (
            (datetime.now(UTC) - created).total_seconds()
            if isinstance(created, datetime) and created.tzinfo is not None
            else None
        )
        return {
            "name": pod.metadata.name,
            "namespace": self.namespace,
            "phase": pod.status.phase,
            "ready": any(
                c.type == "Ready" and c.status == "True" for c in pod.status.conditions or []
            ),
            "created_at": str(pod.metadata.creation_timestamp),
            "age_seconds": age if age is not None and age >= 0 else None,
            "node": pod.spec.node_name,
            "containers": [
                {
                    "name": s.name,
                    "ready": s.ready,
                    "restarts": s.restart_count,
                    "waiting_reason": s.state.waiting.reason if s.state.waiting else None,
                    "termination_reason": s.state.terminated.reason if s.state.terminated else None,
                }
                for s in pod.status.container_statuses or []
            ],
        }

    def get_pod_details(self, pod_id):
        return self.describe_pod(self.pod(pod_id))

    def get_recent_events(self, workload_id):
        deployment, pods = self.workload(workload_id)
        uids = {deployment.metadata.uid, *(p.metadata.uid for p in pods)}
        _, core = self.connect()
        events = core.list_namespaced_event(self.namespace, limit=200, _request_timeout=5).items
        return [
            {
                "reason": e.reason,
                "message": (e.message or "")[:1000],
                "object": e.involved_object.name,
                "observed_at": str(
                    e.last_timestamp or e.event_time or e.metadata.creation_timestamp
                ),
                "untrusted_content": True,
            }
            for e in events
            if e.involved_object.uid in uids
        ][-30:]

    def get_recent_logs(self, pod_id, container_id, max_lines=100):
        if (
            isinstance(max_lines, bool)
            or not isinstance(max_lines, int)
            or not 1 <= max_lines <= 200
        ):
            raise ValueError("max_lines must be 1..200")
        pod = self.pod(pod_id)
        if container_id not in [c.name for c in pod.spec.containers]:
            raise ValueError("Container outside approved pod")
        _, core = self.connect()
        logs = core.read_namespaced_pod_log(
            pod_id,
            self.namespace,
            container=container_id,
            tail_lines=max_lines,
            limit_bytes=16000,
            timestamps=True,
            _request_timeout=5,
        )
        return {
            "pod": pod_id,
            "container": container_id,
            "logs": logs.encode("utf-8")[:16000].decode("utf-8", errors="replace"),
            "untrusted_content": True,
        }

    def prom(self, path, params):
        with requests.get(
            self.prometheus + path,
            params=params,
            timeout=(2, 5),
            stream=True,
            allow_redirects=False,
        ) as response:
            if response.is_redirect:
                raise RuntimeError("Prometheus redirects are forbidden")
            response.raise_for_status()
            raw = bytearray()
            for chunk in response.iter_content(8192):
                raw.extend(chunk)
                if len(raw) > 256000:
                    raise ValueError("Prometheus response exceeds byte budget")
        body = json.loads(raw)
        if body.get("status") != "success":
            raise ValueError("Prometheus query failed")
        return body["data"]

    def get_metric_series(self, metric_id, workload_id, start, end):
        if metric_id not in METRICS:
            raise ValueError("Unsupported metric_id; arbitrary PromQL is forbidden")
        first = datetime.fromisoformat(start)
        last = datetime.fromisoformat(end)
        if (
            first.tzinfo is None
            or last.tzinfo is None
            or not 0 < (last - first).total_seconds() <= 3600
            or last.timestamp() > datetime.now(UTC).timestamp() + 30
        ):
            raise ValueError("Time range must be timezone-aware, positive and at most one hour")
        _, pods = self.workload(workload_id)
        if not pods:
            return {
                "state": "warming_up",
                "series": [],
                "unit": METRICS[metric_id][1],
                "observed_at": None,
            }
        selector = (
            "namespace="
            + json.dumps(self.namespace)
            + ",pod=~"
            + json.dumps("|".join(re.escape(p.metadata.name) for p in pods))
        )
        template, unit = METRICS[metric_id]
        query = template.replace("{selector}", "{" + selector + "}").replace(
            "{selector,", "{" + selector + ","
        )
        step = max(15, math.ceil((last - first).total_seconds() / 240))
        data = self.prom(
            "/api/v1/query_range",
            {
                "query": query,
                "start": first.timestamp(),
                "end": last.timestamp(),
                "step": step,
                "timeout": "4s",
            },
        )
        result = data.get("result", [])
        if len(result) > 32:
            raise ValueError("Series budget exceeded")
        series = []
        for item in result:
            values = [
                [float(t), float(v) if math.isfinite(float(v)) else None]
                for t, v in item.get("values", [])
            ]
            if len(values) > 241:
                raise ValueError("Point budget exceeded")
            series.append(
                {
                    "labels": {k: str(v)[:200] for k, v in item.get("metric", {}).items()},
                    "values": values,
                }
            )
        # Range evaluation timestamps are not scrape times. Query raw source timestamp explicitly.
        source_metric = re.search(r"([a-z_]+)\{selector([^}]*)\}", template)
        assert source_metric is not None
        timestamps = self.prom(
            "/api/v1/query",
            {
                "query": "timestamp("
                + source_metric.group(1)
                + "{"
                + selector
                + source_metric.group(2)
                + "})",
                "timeout": "4s",
            },
        )
        raw_times = [
            float(i["value"][1])
            for i in timestamps.get("result", [])
            if math.isfinite(float(i["value"][1]))
        ]
        observed = datetime.fromtimestamp(min(raw_times), UTC).isoformat() if raw_times else None
        state = (
            "warming_up"
            if not any(v is not None for row in series for _, v in row["values"])
            or observed is None
            else "stale"
            if datetime.now(UTC).timestamp() - min(raw_times) > 120
            else "connected"
        )
        return {
            "state": state,
            "series": series,
            "unit": unit,
            "query": query,
            "step_seconds": step,
            "observed_at": observed,
            "current_source_observed_at": observed,
            "freshness_reference": "Latest raw source scrape as of fetch; not a selected-range sample timestamp",
            "limitations": "Missing/nonfinite samples are unavailable, never zero. Requests/limits may be unconfigured. Mean latency needs actual observations.",
        }

    def get_active_alerts(self):
        # Namespace filtering is server-side and template fixed; raw global alert APIs are not exposed.
        return self.prom(
            "/api/v1/query",
            {
                "query": "ALERTS{namespace=" + json.dumps(self.namespace) + ',alertstate="firing"}',
                "timeout": "4s",
            },
        )

    def call(self, operation, arguments=None):
        if operation not in OPERATIONS:
            raise ValueError("Unsupported operation")
        data = getattr(self, operation)(**(arguments or {}))
        if len(json.dumps(data, default=str)) > 240000:
            raise RuntimeError("Operation response exceeds byte budget")
        return envelope(
            data,
            state=data.get("state", "connected") if isinstance(data, dict) else "connected",
            observed_at=data.get("observed_at") if isinstance(data, dict) else None,
        )
