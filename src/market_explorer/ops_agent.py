"""Separate diagnostic tool loop: proposals select tools, facts come from evidence."""

import asyncio
import json
import math
import os
import re
import sys
import time
from datetime import UTC, datetime, timedelta

from jsonschema import ValidationError, validate
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from market_explorer.agent_memory import MemoryScope, empty_snapshot
from market_explorer.agent_release import load_release, provider_configuration, verify_tool_contract
from market_explorer.budget import BudgetExceeded, ExecutionBudget
from market_explorer.data_release import digest, release_evidence
from market_explorer.execution import finish, record, stamp, tool_event
from market_explorer.metrics import agent_run, record_tool, tool_failure_outcome
from market_explorer.ops_service import METRICS
from market_explorer.provider import SDKProvider
from market_explorer.result_models import validate_incident_output, verify_incident_evidence
from market_explorer.sre import classify
from market_explorer.targets import load_target

ALLOWLIST = {
    "get_deployment_details",
    "get_recent_events",
    "get_recent_logs",
    "get_metric_series",
    "get_active_alerts",
    "get_pod_details",
    "get_rollout_status",
    "get_endpoints",
    "get_termination_summaries",
    "get_pod_conditions",
    "get_recovery_proposals",
}


class LiveProvider(SDKProvider):
    mode = "Live OpenAI operations model"

    def __init__(self, client=None, *, stream=False, progress=None, release=None):
        self.release = release or load_release("operations", validate_environment=False)
        super().__init__(
            self.release.prompt,
            client,
            stream=stream,
            progress=progress,
        )


class ScriptedProvider:
    mode = "Scripted operations demonstration — no LLM used."

    def __init__(self, strategy="baseline"):
        if strategy not in {"baseline", "deployment_events", "metrics_first"}:
            raise ValueError("Unsupported diagnostic strategy")
        self.strategy = strategy

    async def propose(self, question, context, evidence):
        step = len(evidence)
        if self.strategy != "baseline":
            # Ownership is always established first. Alternative reviewed plans
            # change only which subsequent observations are useful, not rights.
            workload = {"workload_id": context["workload_id"]}
            if step == 0:
                return {"tool": "get_deployment_details", "arguments": workload}
            order = (
                ["events"]
                if self.strategy == "deployment_events"
                else ["memory", "memory_requests", "events"]
            )
            if step > len(order):
                return {"final": True}
            selected = order[step - 1]
            if selected == "events":
                return {"tool": "get_recent_events", "arguments": workload}
            return {
                "tool": "get_metric_series",
                "arguments": {
                    **workload,
                    "metric_id": selected,
                    "start": context["start"],
                    "end": context["end"],
                },
            }
        workload = {"workload_id": context["workload_id"]}
        if step == 0:
            return {"tool": "get_deployment_details", "arguments": workload}
        if step == 1:
            return {"tool": "get_recent_events", "arguments": workload}
        metrics = ["memory", "memory_requests", "restarts"]
        if step < 5:
            return {
                "tool": "get_metric_series",
                "arguments": {
                    **workload,
                    "metric_id": metrics[step - 2],
                    "start": context["start"],
                    "end": context["end"],
                },
            }
        if step == 5:
            # Logs only when actual container readiness/restart evidence warrants it.
            for pod in context["pods"]:
                for container in pod["containers"]:
                    if container["restarts"] or not container["ready"]:
                        return {
                            "tool": "get_recent_logs",
                            "arguments": {
                                "pod_id": pod["name"],
                                "container_id": container["name"],
                                "max_lines": 60,
                            },
                        }
            return {"tool": "get_active_alerts", "arguments": {}}
        return {"final": True}


def validate_proposal(proposal, context, schemas):
    if not isinstance(proposal, dict) or set(proposal) != {"tool", "arguments"}:
        raise ValueError("Unexpected proposal fields or unsupported claims")
    name = proposal["tool"]
    args = proposal["arguments"]
    if name not in ALLOWLIST or name not in schemas:
        raise ValueError("Unsupported operations tool")
    validate(args, schemas[name])
    if not isinstance(args, dict) or any(
        k in args for k in ("namespace", "query", "context", "url", "command")
    ):
        raise ValueError("Forbidden arguments")
    if (
        name
        in {
            "get_deployment_details",
            "get_recent_events",
            "get_metric_series",
            "get_rollout_status",
            "get_endpoints",
            "get_termination_summaries",
            "get_recovery_proposals",
        }
        and args.get("workload_id") != context["workload_id"]
    ):
        raise ValueError("Workload outside investigation scope")
    if name == "get_metric_series" and (
        args["metric_id"] not in METRICS
        or datetime.fromisoformat(args["start"]) < datetime.fromisoformat(context["start"])
        or datetime.fromisoformat(args["end"]) > datetime.fromisoformat(context["end"])
        or datetime.fromisoformat(args["start"]) >= datetime.fromisoformat(args["end"])
    ):
        raise ValueError("Metric query outside investigation scope")
    if name in {"get_recent_logs", "get_pod_details", "get_pod_conditions"}:
        pod = next((p for p in context["pods"] if p["name"] == args.get("pod_id")), None)
        if pod is None:
            raise ValueError("Pod outside observed workload ownership")
        if name == "get_recent_logs" and (
            args.get("container_id") not in [c["name"] for c in pod["containers"]]
            or not 1 <= args.get("max_lines", 100) <= 200
        ):
            raise ValueError("Logs outside approved container/line scope")
    return name, args


def findings(evidence):
    facts = []
    series = {}
    for item in evidence:
        data = item.get("data")
        try:
            observed = datetime.fromisoformat(item.get("observed_at", ""))
            current = (
                item.get("state") == "connected"
                and observed.tzinfo is not None
                and 0 <= (datetime.now(UTC) - observed).total_seconds() <= 120
            )
        except (ValueError, TypeError):
            current = False
        if current and isinstance(data, dict) and "desired" in data:
            facts.append(
                f"{data['name']}: {data['ready']} ready of {data['desired']} desired replicas; {data['updated']} updated."
            )
            # Deployment availability does not prove the newest revision works.
            current = data.get("generation") is not None and data.get("generation") == data.get(
                "observed_generation"
            )
            failed = any(
                c.get("type") == "Progressing"
                and c.get("status") == "False"
                and c.get("reason") == "ProgressDeadlineExceeded"
                for c in data.get("conditions", [])
            )
            if current and failed:
                facts.append(
                    f"{data['name']}: latest observed rollout exceeded its progress deadline."
                )
                if data.get("available", 0) > 0:
                    facts.append(
                        f"{data['name']}: {data['available']} replica(s) remain available; endpoint and client connectivity require separate checks."
                    )
        if item.get("metric_id") and item.get("state") == "connected" and isinstance(data, dict):
            series[item["metric_id"]] = data
    # Match actual container identities, never totals across unrelated workloads.
    if any(item.get("metric_id") in {"memory", "memory_requests"} for item in evidence):
        facts.extend(memory_comparisons(evidence))
    if "restarts" in series:
        values = [
            v
            for row in series["restarts"]["series"]
            for _, v in row["values"][-1:]
            if v is not None and math.isfinite(v)
        ]
        if values:
            facts.append(
                f"Latest observed cumulative restarts across returned series: {sum(values):.0f}."
            )
    return facts


def memory_comparisons(evidence):
    """Compare one unambiguous usage/request series for the same Pod/container.

    The returned matrix times are query evaluations; current_source_observed_at
    separately establishes raw-source freshness. Neither implies an atomic pair
    of observations, so we explicitly describe the timing limitation.
    """
    sources = {}
    for metric in ("memory", "memory_requests"):
        candidates = [item for item in evidence if item.get("metric_id") == metric]
        if len(candidates) != 1:
            return ["Memory/request comparison unavailable: missing or ambiguous metric evidence."]
        item = candidates[0]
        data = item.get("data")
        if (
            item.get("state") != "connected"
            or not isinstance(data, dict)
            or data.get("state") != "connected"
            or data.get("unit") != "MiB"
        ):
            return [
                "Memory/request comparison unavailable: both sources must be connected with MiB units."
            ]
        grouped: dict[tuple[str, str], list[dict]] = {}
        for row in data.get("series", []):
            labels = row.get("labels", {})
            key = (labels.get("pod"), labels.get("container"))
            if all(isinstance(value, str) and value for value in key):
                grouped.setdefault(key, []).append(row)
        sources[metric] = grouped
    keys = sorted(set(sources["memory"]) | set(sources["memory_requests"]))
    if not keys:
        return ["Memory/request comparison unavailable: no identified Pod/container series."]
    facts = []
    for pod, container in keys:
        matched = [
            sources[metric].get((pod, container), []) for metric in ("memory", "memory_requests")
        ]
        if any(len(rows) != 1 for rows in matched):
            facts.append(
                f"Memory/request comparison unavailable for {pod}/{container}: missing or duplicate series; an unset request is not zero."
            )
            continue
        latest = [rows[0].get("values", [])[-1:] for rows in matched]
        if any(not points for points in latest):
            facts.append(
                f"Memory/request comparison unavailable for {pod}/{container}: missing selected-window sample."
            )
            continue
        usage, request = (points[0][1] for points in latest)
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or value < 0
            for value in (usage, request)
        ):
            facts.append(
                f"Memory/request comparison unavailable for {pod}/{container}: nonfinite or invalid sample."
            )
            continue
        relationship = "exceeds" if usage > request else "is at or below"
        facts.append(
            f"{pod}/{container}: memory working set {usage:.3f} MiB {relationship} its configured request {request:.3f} MiB. Latest selected-window values are compared; raw-source freshness is checked separately and this is not an atomic observation."
        )
    return facts


def _failure_status(error: BaseException) -> str:
    """MCP task groups preserve failures as nested ExceptionGroups.

    Example: a scope ValueError raised inside the stdio context may emerge as
    ExceptionGroup(ExceptionGroup(ValueError)). Classify its leaves, otherwise
    the same safety refusal would be counted as an infrastructure outage merely
    because protocol cleanup wrapped it. Mixed/unexpected failures remain errors.
    """
    if isinstance(error, BaseExceptionGroup):
        kinds = {_failure_status(child) for child in error.exceptions}
        return next(iter(kinds)) if len(kinds) == 1 else "error"
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, (ValueError, ValidationError)):
        return "rejected"
    return "error"


async def investigate(
    question,
    workload_id="market-explorer",
    provider=None,
    *,
    budget=None,
    case_id=None,
    release=None,
    memory_store=None,
):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        raise ValueError("Question must contain 1–1000 characters")
    target = load_target()
    if workload_id not in target.workloads:
        raise ValueError("Workload outside approved scope")
    mode = os.environ.get("OPS_AGENT_MODE", "scripted")
    if mode not in {"live", "scripted"}:
        raise ValueError("Unsupported operations agent mode")
    release = release or load_release("operations", validate_environment=mode == "live")
    if release.manifest.role != "operations":
        raise ValueError("Operations runner requires an operations release")
    provider = provider or (
        LiveProvider(release=release)
        if mode == "live"
        else ScriptedProvider(release.manifest.strategy)
    )
    release.validate_provider(provider)
    # Lessons can suggest what to inspect, but stay separate from current evidence.
    # A stored incident cannot establish the health of today's running workload.
    memory = empty_snapshot()
    end = datetime.now(UTC)
    context = {
        "workload_id": workload_id,
        "target": target.safe_identity(),
        "start": (end - timedelta(minutes=15)).isoformat(),
        "end": end.isoformat(),
        "pods": [],
        "advisory_memory": memory.as_context(),
    }
    budget = budget or ExecutionBudget()
    budget.assert_scope({"workload_id": workload_id})
    if hasattr(provider, "max_output_tokens"):
        provider.max_output_tokens = min(provider.max_output_tokens, budget.limits.generated_tokens)
    release.validate_budget(budget.limits)
    execution = record(
        "operations",
        provider.mode,
        budget,
        case_id,
        release=release,
        memory_snapshot=memory,
        requested_model=getattr(provider, "model", None),
        runtime_configuration={
            **provider_configuration(provider),
            "target": target.safe_identity(),
        },
    )
    initial_configuration_id = execution["configuration_id"]
    execution["target"] = target.safe_identity()
    evidence: list[dict] = []
    trace = []
    reason = "tool_budget"
    execution_failed = False
    with agent_run("ops_live" if isinstance(provider, LiveProvider) else "ops_scripted") as outcome:
        try:
            async with asyncio.timeout(30):
                env = {
                    k: os.environ[k]
                    for k in (
                        "OPS_GATEWAY_URL",
                        "OPS_GATEWAY_TOKEN",
                        "OPS_TARGET",
                        "OPS_TARGET_REGISTRY",
                        "OPS_NAMESPACE",
                        "OPS_KUBE_CONTEXT",
                        "OPS_WORKLOADS",
                        "MARKET_PROJECT_ROOT",
                    )
                    if k in os.environ
                }
                params = StdioServerParameters(
                    command=sys.executable, args=["-m", "market_explorer.ops_mcp"], env=env
                )
                async with (
                    stdio_client(params) as (read, write),
                    ClientSession(
                        read, write, read_timeout_seconds=timedelta(seconds=8)
                    ) as session,
                ):
                    await session.initialize()
                    discovered = (await session.list_tools()).tools
                    # Compare the real server's tool schemas with the reviewed
                    # release before accepting proposals. A familiar tool name
                    # alone does not prove its arguments still mean the same thing.
                    verify_tool_contract(release, discovered)
                    schemas = {t.name: t.inputSchema for t in discovered}
                    for index in range(7):
                        proposal = await budget.call(
                            "model",
                            lambda: provider.propose(question, context, evidence),
                            context={
                                "question": question,
                                "context": context,
                                "evidence": evidence,
                            },
                        )
                        if proposal == {"final": True}:
                            if not evidence:
                                raise ValueError("Final answer without evidence")
                            reason = "completed"
                            break
                        if index == 6:
                            break
                        # The model proposes a call; deterministic code checks its
                        # name, arguments and scope. The gateway then independently
                        # enforces Kubernetes ownership and read permissions.
                        name, args = validate_proposal(proposal, context, schemas)
                        if not evidence and name != "get_deployment_details":
                            raise ValueError("Workload ownership must be observed first")
                        started = time.monotonic()
                        started_at = stamp()
                        try:
                            result = await budget.call(
                                "tool", lambda name=name, args=args: session.call_tool(name, args)
                            )
                            if result.isError:
                                raise ValueError("MCP rejected diagnostic request")
                            data = result.structuredContent or json.loads(result.content[0].text)
                            # Verify the source envelope before creating its safe
                            # disclosure view. Only that approved view enters the
                            # next model context, execution trace and final report.
                            verify_incident_evidence(data)
                            observed_target = data.get("target")
                            if observed_target is None and (
                                data.get("state") not in {"unavailable", "withheld"}
                                or data.get("data") not in (None, {}, [])
                            ):
                                raise ValueError("Observation lacks trusted target identity")
                            if observed_target is not None:
                                if (
                                    not target.configured
                                    or observed_target != target.safe_identity(verified=True)
                                ):
                                    raise ValueError("Evidence target differs from trusted runtime")
                                context["target"] = target.safe_identity(verified=True)
                                execution["target"] = context["target"]
                            if data.get("state") == "connected":
                                if observed_target is None or not target.configured:
                                    raise ValueError(
                                        "Current evidence requires matching verified target"
                                    )
                                observed_at = datetime.fromisoformat(data.get("observed_at", ""))
                                if (
                                    observed_at.tzinfo is None
                                    or not 0
                                    <= (datetime.now(UTC) - observed_at).total_seconds()
                                    <= 120
                                ):
                                    raise ValueError(
                                        "Current target evidence is stale or future-dated"
                                    )
                                if name == "get_deployment_details" and memory_store is not None:
                                    uid = data.get("data", {}).get("uid")
                                    if (
                                        data["data"].get("name") != workload_id
                                        or not isinstance(uid, str)
                                        or not re.fullmatch(r"[A-Za-z0-9-]{1,128}", uid)
                                    ):
                                        raise ValueError(
                                            "Observed workload lifetime required for memory"
                                        )
                                    memory = memory_store.retrieve(
                                        MemoryScope(
                                            target.environment,
                                            workload_id,
                                            cluster_ref=target.cluster_ref,
                                            workload_ref=digest(uid),
                                        ),
                                        limit=3,
                                    )
                                    context["advisory_memory"] = memory.as_context()
                                    execution["memory"] = {
                                        "snapshot_digest": memory.digest,
                                        "record_ids": list(memory.record_ids),
                                    }
                                    execution["configuration_id"] = digest(
                                        {
                                            "initial_configuration": initial_configuration_id,
                                            "observed_memory": execution["memory"],
                                        }
                                    )
                            data = release_evidence(data, role="operations", scope=context)
                            if (
                                len(json.dumps(data)) > 64000
                                or not data.get("evidence_id")
                                or "fetched_at" not in data
                            ):
                                raise ValueError("Invalid evidence provenance or size")
                        except BaseException as exc:
                            tool_event(
                                execution,
                                budget,
                                name,
                                args,
                                started_at,
                                tool_failure_outcome(exc),
                            )
                            record_tool(name, tool_failure_outcome(exc))
                            raise
                        tool_event(
                            execution,
                            budget,
                            name,
                            args,
                            started_at,
                            (
                                "unavailable"
                                if data["state"] in {"unavailable", "withheld"}
                                else "success"
                            ),
                            data["evidence_id"],
                        )
                        record_tool(
                            name,
                            {
                                "unavailable": "dependency_failure",
                                "withheld": "policy_denied",
                                "stale": "unavailable",
                                "warming_up": "unavailable",
                            }.get(data["state"], "success"),
                        )
                        if name == "get_deployment_details" and isinstance(data.get("data"), dict):
                            context["pods"] = data["data"].get("pods", [])
                        if name == "get_metric_series":
                            data["metric_id"] = args["metric_id"]
                        evidence.append(data)
                        if len(json.dumps(evidence)) > 128000:
                            raise ValueError("Overall evidence budget exceeded")
                        trace.append(
                            {
                                "tool": name,
                                "duration_seconds": time.monotonic() - started,
                                "evidence_id": data["evidence_id"],
                            }
                        )
                        if data["state"] in {"unavailable", "withheld", "warming_up", "stale"}:
                            reason = "source_unavailable"
                            break
        except BudgetExceeded:
            reason = "budget_exhausted"
        except TimeoutError:
            reason = "timeout"
        except (ValueError, ValidationError):
            reason = "rejected"
        except Exception as exc:  # noqa: BLE001 - classify types, never export exception text
            failure = _failure_status(exc)
            execution_failed = failure == "error"
            reason = "source_unavailable" if execution_failed else failure
        finally:
            if isinstance(provider, LiveProvider):
                await provider.client.close()
        outcome["status"] = "error" if execution_failed else reason
    context["assessment_at"] = datetime.now(UTC).isoformat()
    answer = {
        "workload_id": workload_id,
        "target": context["target"],
        "assessment_at": context["assessment_at"],
        "assessment": classify(
            evidence, now=datetime.fromisoformat(context["assessment_at"])
        ).model_dump(),
        "observation_period": {"start": context["start"], "end": context["end"]},
        "mode": provider.mode,
        "summary": "Read-only operational evidence collected. Events, labels and logs remain untrusted data.",
        "facts": findings(evidence),
        "hypotheses": [
            "Status and metric correlations do not establish root cause; inspect conditions, source timestamps and event reasons."
        ],
        "next_checks": [
            "Compare rollout generation/readiness; compare memory usage and configured request by container; inspect approved logs where justified."
        ],
        "evidence": evidence,
        "trace": trace,
        "termination_reason": reason,
        "status": reason,
    }

    return finish(
        execution, validate_incident_output(answer, workload_id, context), budget, provider
    )
