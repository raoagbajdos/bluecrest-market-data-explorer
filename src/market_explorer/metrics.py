"""Process-owned Prometheus instruments; no registration or binding on UI redraw."""

import asyncio
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram, start_http_server

from market_explorer.budget import BudgetExceeded

OPERATIONS = frozenset(
    {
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
)
TOOLS = OPERATIONS | {"describe_dataset", "calculate_metrics", "compare_symbols"}
MODES = {"market_scripted", "market_live", "ops_scripted", "ops_live"}
STATUSES = {
    "success",
    "error",
    "completed",
    "rejected",
    "timeout",
    "tool_budget",
    "model_budget",
    "unauthorized",
    "bad_request",
    "unavailable",
    "source_unavailable",
    "budget_exhausted",
    "cancelled",
    "policy_denied",
    "dependency_failure",
}


def controlled(value: str, allowed: set | frozenset) -> str:
    """Never turn questions, paths, resources or exception strings into labels."""
    return value if value in allowed else "other"


def tool_failure_outcome(exc: BaseException) -> str:
    """Count an attempted tool's outcome without exposing exception messages.

    MCP cleanup can wrap one cancellation in several exception groups. Classify
    leaves so that transport structure cannot turn a cancelled call into a real
    execution failure. A mixed cancellation/error group remains an error rather
    than hiding the real failing leaf behind the cancellation.
    """
    if isinstance(exc, BaseExceptionGroup):
        outcomes = {tool_failure_outcome(child) for child in exc.exceptions}
        return next(iter(outcomes)) if len(outcomes) == 1 else "error"
    if isinstance(exc, asyncio.CancelledError):
        return "cancelled"
    if isinstance(exc, TimeoutError):
        return "timeout"
    # BudgetExceeded subclasses ValueError, so budgets must precede denials.
    if isinstance(exc, BudgetExceeded):
        return "budget_exhausted"
    if isinstance(exc, (ValueError, PermissionError)):
        return "policy_denied"
    # Gateway spawn workers import this metrics module on every call but never
    # classify model/tool failures. Keep jsonschema's package initialization off
    # that bounded hot path; agent loops already load it for proposal validation.
    from jsonschema.exceptions import ValidationError

    return "policy_denied" if isinstance(exc, ValidationError) else "error"


class Instruments:
    def __init__(self):
        self.registry = CollectorRegistry()
        self.csv_loads = Counter(
            "market_csv_load_total", "Actual CSV load attempts", ["status"], registry=self.registry
        )
        self.csv_duration = Histogram(
            "market_csv_load_duration_seconds",
            "Actual CSV read and validation duration",
            registry=self.registry,
        )
        self.rows = Gauge(
            "market_dataset_rows", "Rows in the latest successful snapshot", registry=self.registry
        )
        self.loaded_at = Gauge(
            "market_dataset_loaded_timestamp_seconds",
            "Unix time of latest successful CSV load",
            registry=self.registry,
        )
        self.calculation = Histogram(
            "market_calculation_duration_seconds",
            "Uncached analytical operation duration",
            ["operation"],
            registry=self.registry,
        )
        self.agent_runs = Counter(
            "market_agent_runs_total",
            "Submitted agent runs, never answer redraws",
            ["mode", "status"],
            registry=self.registry,
        )
        self.agent_duration = Histogram(
            "market_agent_run_duration_seconds",
            "Submitted agent run duration",
            ["mode"],
            registry=self.registry,
        )
        self.tool_calls = Counter(
            "market_agent_tool_calls_total",
            "Attempted allowlisted tool calls",
            ["tool", "status"],
            registry=self.registry,
        )
        self.gateway_requests = Counter(
            "ops_gateway_requests_total",
            "Gateway operation responses",
            ["operation", "status"],
            registry=self.registry,
        )
        self.gateway_duration = Histogram(
            "ops_gateway_request_duration_seconds",
            "Gateway operation duration",
            ["operation"],
            registry=self.registry,
        )
        self._lock = threading.RLock()
        self._server: Any = None
        self._thread: Any = None
        self._port: int | None = None

    def ensure_server(self, port: int = 9100):
        """Bind once per process. A mismatched requested port is an explicit error."""
        if not 0 <= port <= 65535:
            raise ValueError("Metrics port must be 0..65535")
        with self._lock:
            if self._server is None:
                self._server, self._thread = start_http_server(
                    port, addr="0.0.0.0", registry=self.registry
                )
                self._port = port
            elif self._port != port:
                raise RuntimeError("Metrics server already bound to a different port")
            return self._server

    def close(self):
        """Explicit process/test lifecycle cleanup; no background restart loops."""
        with self._lock:
            if self._server is not None:
                self._server.shutdown()
                self._server.server_close()
                self._thread.join(timeout=2)
                self._server = self._thread = self._port = None

    @contextmanager
    def csv_load(self) -> Iterator[dict]:
        started = time.monotonic()
        outcome: dict = {}
        try:
            yield outcome
        except Exception:
            self.csv_loads.labels("error").inc()
            raise
        else:
            self.csv_loads.labels("success").inc()
            self.rows.set(outcome["rows"])
            self.loaded_at.set(time.time())
        finally:
            self.csv_duration.observe(time.monotonic() - started)

    @contextmanager
    def agent_run(self, mode: str) -> Iterator[dict]:
        mode = controlled(mode, MODES)
        started = time.monotonic()
        outcome = {"status": "error"}
        try:
            yield outcome
        except asyncio.CancelledError:
            outcome["status"] = "cancelled"
            raise
        except TimeoutError:
            outcome["status"] = "timeout"
            raise
        finally:
            self.agent_runs.labels(mode, controlled(outcome["status"], STATUSES)).inc()
            self.agent_duration.labels(mode).observe(time.monotonic() - started)

    def record_tool(self, tool: str, status: str):
        self.tool_calls.labels(controlled(tool, TOOLS), controlled(status, STATUSES)).inc()

    def record_gateway(self, operation: str, status: str, duration: float):
        operation = controlled(operation, OPERATIONS)
        self.gateway_requests.labels(operation, controlled(status, STATUSES)).inc()
        self.gateway_duration.labels(operation).observe(max(0.0, duration))


# Imported by modules in the same process. Streamlit reruns app.py, not this module.
METRICS = Instruments()
ensure_server = METRICS.ensure_server
record_gateway = METRICS.record_gateway
agent_run = METRICS.agent_run
record_tool = METRICS.record_tool
