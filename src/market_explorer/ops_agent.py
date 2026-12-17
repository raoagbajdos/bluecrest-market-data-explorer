"""Separate diagnostic tool loop: proposals select tools, facts come from evidence."""

import asyncio
import json
import math
import os
import sys
import time
from datetime import UTC, datetime, timedelta

from jsonschema import validate
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from market_explorer.agent_memory import MemoryScope, empty_snapshot
from market_explorer.agent_release import load_release, provider_configuration, verify_tool_contract
from market_explorer.budget import BudgetExceeded, ExecutionBudget
from market_explorer.data_release import release_evidence
from market_explorer.execution import finish, record, stamp, tool_event
from market_explorer.metrics import agent_run, record_tool
from market_explorer.ops_service import METRICS
from market_explorer.provider import SDKProvider
from market_explorer.result_models import validate_incident_output, verify_incident_evidence

ALLOWLIST = {
    "get_deployment_details",
    "get_recent_events",
    "get_recent_logs",
    "get_metric_series",
    "get_active_alerts",
    "get_pod_details",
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
        name in {"get_deployment_details", "get_recent_events", "get_metric_series"}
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
    if name in {"get_recent_logs", "get_pod_details"}:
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
        if isinstance(data, dict) and "desired" in data:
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
    if workload_id not in os.environ.get("OPS_WORKLOADS", "market-explorer,incident-demo").split(
        ","
    ):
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
    memory = (
        memory_store.retrieve(MemoryScope("kind-bluecrest-demo", workload_id), limit=3)
        if memory_store is not None
        else empty_snapshot()
    )
    end = datetime.now(UTC)
    context = {
        "workload_id": workload_id,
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
        runtime_configuration=provider_configuration(provider),
    )
    evidence: list[dict] = []
    trace = []
    reason = "tool_budget"
    with agent_run("ops_live" if isinstance(provider, LiveProvider) else "ops_scripted") as outcome:
        try:
            async with asyncio.timeout(30):
                env = {
                    k: os.environ[k]
                    for k in ("OPS_GATEWAY_URL", "OPS_GATEWAY_TOKEN")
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
                                "cancelled" if isinstance(exc, asyncio.CancelledError) else "error",
                            )
                            record_tool(name, "error")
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
                            "error" if data["state"] in {"unavailable", "withheld"} else "success",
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
                        if data["state"] in {"unavailable", "withheld"}:
                            reason = "source_unavailable"
                            break
        except BudgetExceeded:
            reason = "budget_exhausted"
        except TimeoutError:
            reason = "timeout"
        except Exception:  # noqa: BLE001 - malformed proposals fail closed
            reason = "rejected"
        finally:
            if isinstance(provider, LiveProvider):
                await provider.client.close()
        outcome["status"] = reason
    answer = {
        "workload_id": workload_id,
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
