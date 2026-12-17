"""Reviewed telemetry definitions; a metric identifier is never submitted PromQL.

Counter example: samples 8, 2, 5 contain a reset. A raw subtraction gives -3;
Prometheus increase/rate accounts for the reset before aggregation. Histogram
quantiles retain ``le`` while summing buckets and require sufficient observations.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class MetricSpec:
    group: str
    source: str
    query: str | None
    unit: str
    interpretation: str
    prerequisite: str
    threshold: float | None = None
    window: str = "5m"
    freshness_seconds: int = 120
    scope: str = "verified namespace and currently owned Pods"
    runbook: str = "docs/RUNBOOK.md"


def spec(
    group, source, query, unit, meaning, prerequisite="exporter and selected labels", threshold=None
):
    scope = {
        "application": "verified namespace and fixed market-explorer Service; application aggregate",
        "gateway": "verified namespace and fixed ops-gateway Service; gateway aggregate",
    }.get(source, "verified namespace and currently owned Pods")
    if group in {"nodes", "storage", "autoscaling"}:
        scope = "unavailable: collector not configured"
    elif group == "monitoring":
        scope = "configured application/gateway scrape and rule targets"
    # This is the aggregation window encoded by the reviewed query, distinct
    # from the caller's chart range. A raw gauge is an instantaneous observation.
    window = "not collected" if query is None else "instantaneous"
    if query is not None:
        if "[2m]" in query:
            window = "2m"
        elif "[5m]" in query:
            window = "5m"
    return MetricSpec(
        group, source, query, unit, meaning, prerequisite, threshold, window=window, scope=scope
    )


CATALOGUE = {
    "cpu": spec(
        "cpu",
        "cAdvisor",
        'rate(container_cpu_usage_seconds_total{selector,container!="",container!="POD"}[2m]) * 1000',
        "millicores",
        "250 millicores is 0.25 cores",
    ),
    "memory": spec(
        "memory",
        "cAdvisor",
        'container_memory_working_set_bytes{selector,container!="",container!="POD"} / 1048576',
        "MiB",
        "Working set, not Python heap",
    ),
    "cpu_requests": spec(
        "cpu",
        "kube-state-metrics",
        'kube_pod_container_resource_requests{selector,resource="cpu"}',
        "cores",
        "Configured requests, not usage",
    ),
    "cpu_limits": spec(
        "cpu",
        "kube-state-metrics",
        'kube_pod_container_resource_limits{selector,resource="cpu"}',
        "cores",
        "Unset limits remain missing",
    ),
    "memory_requests": spec(
        "memory",
        "kube-state-metrics",
        'kube_pod_container_resource_requests{selector,resource="memory"} / 1048576',
        "MiB",
        "Configured requests",
    ),
    "memory_limits": spec(
        "memory",
        "kube-state-metrics",
        'kube_pod_container_resource_limits{selector,resource="memory"} / 1048576',
        "MiB",
        "Unset limits remain missing",
    ),
    "restarts": spec(
        "stability",
        "kube-state-metrics",
        "kube_pod_container_status_restarts_total{selector}",
        "cumulative restarts",
        "Lifetime counter, not interval incidents",
    ),
    "restart_increase": spec(
        "stability",
        "kube-state-metrics",
        "sum by (pod,container) (increase(kube_pod_container_status_restarts_total{selector}[5m]))",
        "restarts / 5m",
        "Reset-aware interval increase",
        threshold=3,
    ),
    "cpu_throttling": spec(
        "cpu",
        "cAdvisor",
        "sum by (pod,container) (rate(container_cpu_cfs_throttled_periods_total{selector}[5m])) / (sum by (pod,container) (rate(container_cpu_cfs_periods_total{selector}[5m])) > 0)",
        "ratio",
        "Throttled scheduling periods; missing denominator is unknown",
        threshold=0.2,
    ),
    "memory_trend": spec(
        "memory",
        "cAdvisor",
        'deriv(container_memory_working_set_bytes{selector,container!="",container!="POD"}[5m]) / 1048576',
        "MiB/second",
        "Linear interval trend, not a prediction",
    ),
    "calculation_duration": spec(
        "service",
        "application",
        "rate(market_calculation_duration_seconds_sum{selector}[5m]) / (rate(market_calculation_duration_seconds_count{selector}[5m]) > 0)",
        "seconds, mean",
        "Mean requires actual observations",
    ),
    "agent_duration": spec(
        "agent",
        "application",
        "rate(market_agent_run_duration_seconds_sum{selector}[5m]) / (rate(market_agent_run_duration_seconds_count{selector}[5m]) > 0)",
        "seconds, mean",
        "Mean submitted-run duration",
    ),
    "agent_errors": spec(
        "agent",
        "application",
        'market_agent_runs_total{selector,status="error"}',
        "cumulative runs",
        "Execution failures only; safety denials are separate",
    ),
    "agent_denials": spec(
        "agent",
        "application",
        'market_agent_runs_total{selector,status="rejected"}',
        "cumulative runs",
        "Successful safety blocks are not service outages",
    ),
    "agent_timeouts": spec(
        "agent",
        "application",
        'market_agent_runs_total{selector,status="timeout"}',
        "cumulative runs",
        "Deadline exhaustion",
    ),
    "agent_budget_exhaustion": spec(
        "agent",
        "application",
        'market_agent_runs_total{selector,status="budget_exhausted"}',
        "cumulative runs",
        "Budget termination, separately classified",
    ),
    "tool_calls": spec(
        "agent",
        "application",
        "market_agent_tool_calls_total{selector}",
        "cumulative calls",
        "Attempted allowlisted operations",
    ),
    "tool_failures": spec(
        "agent",
        "application",
        'market_agent_tool_calls_total{selector,status=~"error|dependency_failure"}',
        "cumulative calls",
        "Execution and dependency errors, excluding cancellation, timeout and controlled denials",
    ),
    "request_rate": spec(
        "service",
        "gateway",
        "sum(rate(ops_gateway_requests_total{selector}[5m]))",
        "requests/second",
        "Counter rates summed after reset handling",
    ),
    "gateway_errors": spec(
        "service",
        "gateway",
        'sum(rate(ops_gateway_requests_total{selector,status=~"error|unavailable"}[5m]))',
        "errors/second",
        "Authentication/policy denials excluded",
    ),
    "gateway_p95": spec(
        "service",
        "gateway",
        "histogram_quantile(0.95, sum by (le) (rate(ops_gateway_request_duration_seconds_bucket{selector}[5m]))) and on() (sum(increase(ops_gateway_request_duration_seconds_count{selector}[5m])) >= 20)",
        "seconds, p95",
        "At least twenty requests; retain bucket le",
        threshold=2,
    ),
    "gateway_p99": spec(
        "service",
        "gateway",
        "histogram_quantile(0.99, sum by (le) (rate(ops_gateway_request_duration_seconds_bucket{selector}[5m]))) and on() (sum(increase(ops_gateway_request_duration_seconds_count{selector}[5m])) >= 100)",
        "seconds, p99",
        "At least one hundred requests; retain bucket le",
        threshold=5,
    ),
    "last_ingestion": spec(
        "market",
        "application",
        "market_dataset_loaded_timestamp_seconds{selector}",
        "Unix seconds",
        "Load freshness is distinct from historical prices",
    ),
    "load_duration": spec(
        "market",
        "application",
        "rate(market_csv_load_duration_seconds_sum{selector}[5m]) / (rate(market_csv_load_duration_seconds_count{selector}[5m]) > 0)",
        "seconds",
        "Actual validation/read duration",
    ),
    "load_failures": spec(
        "market",
        "application",
        'increase(market_csv_load_total{selector,status="error"}[5m])',
        "failures / 5m",
        "Reset-aware file validation failures",
    ),
    "availability": spec(
        "availability",
        "Kubernetes API",
        None,
        "replicas",
        "Use typed deployment/endpoint operations",
        "deployment and endpoint read permissions",
    ),
    "scheduling": spec(
        "scheduling",
        "Kubernetes API",
        None,
        "seconds",
        "Pending age and owned scheduling events",
        "owned Pod/event observations",
    ),
    "nodes": spec(
        "nodes",
        "separate node collector",
        None,
        "condition",
        "Unavailable: no node inventory permission granted",
        "separately scoped collector not configured",
    ),
    "storage": spec(
        "storage",
        "PVC/volume exporter",
        None,
        "bytes/inodes",
        "Unavailable until PVC/volume collector configured",
        "no volume collector currently configured",
    ),
    "autoscaling": spec(
        "autoscaling",
        "HPA API",
        None,
        "replicas",
        "Intentional absence is not failure",
        "HPA disabled in demo; collector not configured",
    ),
    "monitoring": spec(
        "monitoring",
        "Prometheus/operator",
        None,
        "health",
        "Use actual scrape/rule acceptance checks",
        "notification delivery remains mocked/unconfigured",
    ),
}


def ratio(usage: float | None, denominator: float | None) -> float | None:
    """An unset request/limit cannot turn into an infinite or healthy-zero ratio."""
    import math

    if usage is None or denominator is None or not all(map(math.isfinite, (usage, denominator))):
        return None
    return usage / denominator if usage >= 0 and denominator > 0 else None
