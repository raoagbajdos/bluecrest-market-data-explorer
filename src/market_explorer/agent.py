"""Bounded model/tool loop. Model prose is never presented as numeric evidence."""

import asyncio
import hashlib
import json
import logging
import os
import sys
import time
import uuid
from datetime import timedelta

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.types import TextContent

from market_explorer.agent_release import load_release, provider_configuration, verify_tool_contract
from market_explorer.budget import BudgetExceeded, ExecutionBudget
from market_explorer.data_release import release_evidence, release_payload
from market_explorer.execution import finish, record, stamp, tool_event
from market_explorer.market_mcp import validate_request
from market_explorer.metrics import agent_run, record_tool, tool_failure_outcome
from market_explorer.provider import SDKProvider
from market_explorer.result_models import validate_market_output

logger = logging.getLogger(__name__)


class ScriptedProvider:
    """Deterministic offline demonstration; does not interpret natural language."""

    mode = "Scripted demonstration — no LLM used."

    async def propose(self, question, context, results):
        if results:
            return {"final": True}
        return {"tool": "compare_symbols", "arguments": context}


class OpenAIProvider(SDKProvider):
    mode = "Live OpenAI model"

    def __init__(self, client=None, *, stream=False, progress=None, release=None):
        self.release = release or load_release("market", validate_environment=False)
        super().__init__(
            self.release.prompt,
            client,
            stream=stream,
            progress=progress,
            role="market",
        )


async def run_loop(
    question,
    context,
    call_tool,
    provider,
    dataset_id,
    max_models=3,
    max_tools=4,
    deadline=30,
    call_timeout=8,
    budget=None,
    case_id=None,
    release=None,
):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        raise ValueError("Question must contain 1–1000 characters")
    budget = budget or ExecutionBudget()
    budget.assert_scope(context)
    budget.check_size(context, budget.limits.context_bytes)
    if hasattr(provider, "max_output_tokens"):
        provider.max_output_tokens = min(provider.max_output_tokens, budget.limits.generated_tokens)
    release = (
        release
        or getattr(provider, "release", None)
        or load_release("market", validate_environment=False)
    )
    if release.manifest.role != "market":
        raise ValueError("Market runner requires a market release")
    release.validate_budget(budget.limits)
    release.validate_provider(provider)
    execution = record(
        "market",
        provider.mode,
        budget,
        case_id,
        release=release,
        requested_model=getattr(provider, "model", None),
        runtime_configuration={
            **provider_configuration(provider),
            "max_models": max_models,
            "max_tools": max_tools,
            "deadline": deadline,
            "call_timeout": call_timeout,
        },
    )
    request_id = str(uuid.uuid4())
    trace: list[dict] = []
    evidence: list[dict] = []
    models = tools = 0
    reason = "model_budget"

    async def bounded():
        nonlocal models, tools, reason
        for _ in range(max_models):
            models += 1
            proposal = await budget.call(
                "model",
                lambda: provider.propose(question, context, evidence),
                context={"question": question, "context": context, "evidence": evidence},
            )
            if not isinstance(proposal, dict):
                raise TypeError("Malformed model proposal")
            if proposal == {"final": True}:
                if not evidence:
                    raise ValueError("Final answer has no validated evidence")
                reason = "completed"
                return
            if set(proposal) != {"tool", "arguments"}:
                raise ValueError("Unexpected proposal fields or unsupported claims")
            name = proposal["tool"]
            args = validate_request(name, proposal["arguments"])
            # The model may narrow context, but cannot investigate unapproved instruments/windows.
            symbols = args.get("symbols", [args["symbol"]] if "symbol" in args else [])
            if any(s not in context["symbols"] for s in symbols):
                raise ValueError("Symbol outside approved context")
            if args and (args["start"] < context["start"] or args["end"] > context["end"]):
                raise ValueError("Dates outside approved context")
            if tools >= max_tools:
                reason = "tool_budget"
                return
            tools += 1
            started = time.monotonic()
            started_at = stamp()
            try:
                result = await budget.call(
                    "tool",
                    lambda name=name, args=args: asyncio.wait_for(
                        call_tool(name, args), call_timeout
                    ),
                )
                if len(json.dumps(result)) > 32000:
                    raise ValueError("Tool result too large")
                raw = {key: value for key, value in result.items() if key != "evidence_id"}
                if hashlib.sha256(json.dumps(raw, sort_keys=True).encode()).hexdigest()[
                    :20
                ] != result.get("evidence_id"):
                    raise ValueError("Fabricated evidence identifier")
                if result.get("dataset_id") != dataset_id or not result.get("evidence_id"):
                    raise ValueError("Missing or mismatched evidence provenance")
                result = release_evidence(result, role="market", scope=context)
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
            else:
                record_tool(name, "success")
            tool_event(execution, budget, name, args, started_at, "success", result["evidence_id"])
            evidence.append(result)
            trace.append(
                {
                    "tool": name,
                    "arguments": release_payload("trace", args, role="market"),
                    "evidence_id": result["evidence_id"],
                    "duration_seconds": time.monotonic() - started,
                }
            )
            logger.info(
                json.dumps(
                    {
                        "event": "agent_tool",
                        "observation_period": {"start": context["start"], "end": context["end"]},
                        "request_id": request_id,
                        "dataset_id": dataset_id,
                        **trace[-1],
                    }
                )
            )

    try:
        await asyncio.wait_for(bounded(), deadline)
    except BudgetExceeded:
        reason = "budget_exhausted"
    except TimeoutError:
        reason = "timeout"
    except Exception as exc:  # noqa: BLE001 - provider failures become bounded trace records
        reason = {
            "policy_denied": "rejected",
            "timeout": "timeout",
            "budget_exhausted": "budget_exhausted",
        }.get(tool_failure_outcome(exc), "source_unavailable")
        trace.append({"error": type(exc).__name__, "message": "Provider or tool execution ended"})
    answer = {
        "observation_period": {"start": context["start"], "end": context["end"]},
        "request_id": request_id,
        "dataset_id": dataset_id,
        "mode": provider.mode,
        "provider_model": getattr(provider, "model", None),
        "evidence": evidence,
        "trace": trace,
        "model_calls": models,
        "tool_calls": tools,
        "status": reason,
        "explanation": (
            "Approved calculations are shown below directly from tool evidence. "
            "Price changes exclude dividends. No trading recommendation."
            if reason == "completed"
            else f"Investigation ended: {reason}."
        ),
    }

    return finish(execution, validate_market_output(answer, dataset_id, context), budget, provider)


async def _investigate(
    question, snapshot, symbols, start, end, provider=None, budget=None, case_id=None, release=None
):
    release = release or load_release(
        "market",
        validate_environment=os.environ.get("MARKET_AGENT_MODE") == "live"
        and (provider is None or isinstance(provider, SDKProvider)),
    )
    if release.manifest.role != "market":
        raise ValueError("Market runner requires a market release")
    context = {
        "symbols": list(symbols),
        "start": str(start)[:10],
        "end": str(end)[:10],
        "metrics": ["price_change", "max_drawdown", "volatility"],
    }
    budget = budget or ExecutionBudget(scope=context)
    budget.assert_scope(context)
    budget.check_size({"question": question, "context": context}, budget.limits.context_bytes)
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "market_explorer.market_mcp"],
        env=(
            {"MARKET_DATA_PATH": snapshot.source_path}
            if getattr(snapshot, "source_path", None)
            else None
        ),
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write, read_timeout_seconds=timedelta(seconds=8)) as session,
    ):
        await session.initialize()
        verify_tool_contract(release, (await session.list_tools()).tools)
        provider = provider or (
            OpenAIProvider(release=release)
            if os.environ.get("MARKET_AGENT_MODE") == "live"
            else ScriptedProvider()
        )

        async def call(name, arguments):
            result = await session.call_tool(
                name, {} if name == "describe_dataset" else {"request": arguments}
            )
            if result.isError:
                raise ValueError("MCP tool returned an error")
            if result.structuredContent is not None:
                return result.structuredContent
            content = result.content[0]
            if not isinstance(content, TextContent):
                raise TypeError("Expected structured or text MCP content")
            return json.loads(content.text)

        try:
            return await run_loop(
                question,
                context,
                call,
                provider,
                snapshot.dataset_id,
                budget=budget,
                case_id=case_id,
                release=release,
            )
        finally:
            if isinstance(provider, OpenAIProvider):
                await provider.client.close()


async def investigate(
    question,
    snapshot,
    symbols,
    start,
    end,
    *,
    provider=None,
    budget=None,
    case_id=None,
    release=None,
):
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 1000:
        raise ValueError("Question must contain 1–1000 characters")
    if snapshot is not None:
        validate_request(
            "compare_symbols",
            {
                "symbols": list(symbols),
                "start": str(start),
                "end": str(end),
                "metrics": ["price_change"],
            },
        )
    if snapshot is not None and not set(symbols) <= set(snapshot.frame.symbol.unique()):
        raise ValueError("Unknown instrument")
    # Include subprocess discovery and cleanup in the same overall request deadline.
    mode = "market_live" if os.environ.get("MARKET_AGENT_MODE") == "live" else "market_scripted"
    with agent_run(mode) as outcome:
        async with asyncio.timeout(30):
            answer = await _investigate(
                question,
                snapshot,
                symbols,
                start,
                end,
                **(
                    {"provider": provider, "budget": budget, "case_id": case_id, "release": release}
                    if provider is not None
                    or budget is not None
                    or case_id is not None
                    or release is not None
                    else {}
                ),
            )
            outcome["status"] = (
                "error" if answer["status"] == "source_unavailable" else answer["status"]
            )
            return answer
