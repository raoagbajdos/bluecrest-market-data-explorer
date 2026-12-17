"""Read-only, ownership-scoped Kubernetes and Prometheus operations."""

import hashlib
import inspect
import json
import math
import os
import re
from datetime import UTC, datetime

import requests
from kubernetes import client, config

from market_explorer.metric_catalogue import CATALOGUE
from market_explorer.targets import load_target, verify_api_target

OPERATIONS = {
    "get_workload_health",
    "get_deployment_details",
    "get_pod_details",
    "get_metric_series",
    "get_recent_events",
    "get_recent_logs",
    "get_active_alerts",
    "get_rollout_status",
    "get_endpoints",
    "get_termination_summaries",
    "get_pod_conditions",
    "get_recovery_proposals",
}

METRICS = {
    name: (entry.query, entry.unit) for name, entry in CATALOGUE.items() if entry.query is not None
}


def now():
    return datetime.now(UTC).isoformat()


def envelope(data=None, state="connected", observed_at=None, error=None, *, target=None):
    result = {
        "state": state,
        "source": "Read-only Kubernetes / Prometheus observation",
        "observed_at": observed_at,
        "fetched_at": now(),
        "data": data,
        "error": error,
    }
    if target is not None:
        result["target"] = target
    result["evidence_id"] = hashlib.sha256(
        json.dumps(result, sort_keys=True, default=str).encode()
    ).hexdigest()[:20]
    return result


class Operations:
    def __init__(self, api=None):
        self.target = load_target()
        self.namespace = self.target.namespace
        self.workloads = self.target.workloads
        self.api = api
        # Injection is a test seam, not an HTTP/model capability. Unconfigured
        # fixtures remain explicitly unverified and cannot become runtime proof.
        self._injected_api = api is not None
        self._target_verified = False
        self.prometheus = os.environ.get("OPS_PROMETHEUS_URL", "http://127.0.0.1:9090").rstrip("/")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        self._target_verified = False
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
                config.load_kube_config(path, context=self.target.context)
            cfg = client.Configuration.get_default_copy()
            cfg.retries = 0
            self._target_verified = False
            self.api = client.ApiClient(cfg)
        if not self._injected_api and not self._target_verified:
            verify_api_target(self.api, self.target)
            self._target_verified = True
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
            "uid": deployment.metadata.uid,
            "resource_version": getattr(deployment.metadata, "resource_version", None),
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
            "conditions": [
                {"type": c.type, "status": c.status, "reason": getattr(c, "reason", None)}
                for c in pod.status.conditions or []
            ],
            "containers": [
                {
                    "name": s.name,
                    "ready": s.ready,
                    "restarts": s.restart_count,
                    "waiting_reason": s.state.waiting.reason if s.state.waiting else None,
                    "termination_reason": (
                        s.state.terminated.reason
                        if s.state.terminated
                        else (
                            s.last_state.terminated.reason
                            if getattr(s, "last_state", None) and s.last_state.terminated
                            else None
                        )
                    ),
                    "termination_time": (
                        str(s.state.terminated.finished_at)
                        if s.state.terminated
                        else (
                            str(s.last_state.terminated.finished_at)
                            if getattr(s, "last_state", None) and s.last_state.terminated
                            else None
                        )
                    ),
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

    def get_rollout_status(self, workload_id):
        return self.get_deployment_details(workload_id)

    def get_pod_conditions(self, pod_id):
        return self.get_pod_details(pod_id)

    def get_termination_summaries(self, workload_id):
        _, pods = self.workload(workload_id)
        return {
            "pods": [self.describe_pod(p) for p in pods],
            "historical_ownership": "current owned Pods only; deleted Pod history unavailable",
        }

    def get_endpoints(self, workload_id):
        deployment, pods = self.workload(workload_id)
        _, core = self.connect()
        service = core.read_namespaced_service(workload_id, self.namespace, _request_timeout=5)
        # Service selectors discover candidates; actual target Pod UIDs authorize them.
        owned = {p.metadata.uid for p in pods}
        endpoints = core.read_namespaced_endpoints(workload_id, self.namespace, _request_timeout=5)
        ready = sum(
            1
            for subset in endpoints.subsets or []
            for address in subset.addresses or []
            if address.target_ref
            and address.target_ref.kind == "Pod"
            and address.target_ref.uid in owned
        )
        return {
            "name": workload_id,
            "ready_endpoints": ready,
            "service_uid": service.metadata.uid,
            "deployment_uid": deployment.metadata.uid,
        }

    def get_recovery_proposals(self, workload_id):
        from market_explorer.sre import classify, propose_recovery

        data = self.get_deployment_details(workload_id)
        observation = envelope(
            data,
            observed_at=now(),
            target=self.target.safe_identity(verified=self._target_verified),
        )
        target = getattr(self, "target", None)
        if target is None:
            return {"state": "unavailable", "reason": "verified_target_required", "executed": False}
        proposal = propose_recovery(
            target.safe_identity(verified=self._target_verified), data, classify([observation])
        )
        return {
            "proposal": proposal.model_dump(mode="json"),
            "basis": observation,
            "executed": False,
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
        entry = CATALOGUE[metric_id]
        if not pods and entry.source not in {"application", "gateway"}:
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
        entry = CATALOGUE[metric_id]
        if entry.source in {"gateway", "application"}:
            if entry.source == "application" and workload_id != "market-explorer":
                return {
                    "state": "unavailable",
                    "series": [],
                    "unit": entry.unit,
                    "observed_at": None,
                    "reason": "application_metric_not_attributable_to_workload",
                }
            service = "ops-gateway" if entry.source == "gateway" else "market-explorer"
            selector = "namespace=" + json.dumps(self.namespace) + ",service=" + json.dumps(service)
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
            else (
                "stale"
                if datetime.now(UTC).timestamp() - min(raw_times) > 120
                or max(raw_times) > datetime.now(UTC).timestamp() + 30
                else "connected"
            )
        )
        return {
            "state": state,
            "series": series,
            "unit": unit,
            "query": query,
            "metric_id": metric_id,
            "scope": (
                "gateway service aggregate, not workload attribution"
                if entry.source == "gateway"
                else entry.scope
            ),
            "step_seconds": step,
            "observed_at": observed,
            "current_source_observed_at": observed,
            "freshness_reference": "Latest raw source scrape as of fetch; not a selected-range sample timestamp",
            "historical_ownership": "Current owned Pods only; replaced/deleted Pod history is unavailable, not proof of no incident",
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
        method = getattr(self, operation)
        inspect.signature(method).bind(**(arguments or {}))
        # Even service-wide Prometheus queries require the selected cluster's
        # identity probe first. Checking only workload lookups would leave an
        # alternate path around target verification.
        self.connect()
        data = method(**(arguments or {}))
        if len(json.dumps(data, default=str)) > 240000:
            raise RuntimeError("Operation response exceeds byte budget")
        return envelope(
            data,
            state=data.get("state", "connected") if isinstance(data, dict) else "connected",
            observed_at=(data.get("observed_at", now()) if isinstance(data, dict) else now()),
            target=self.target.safe_identity(verified=self._target_verified),
        )
