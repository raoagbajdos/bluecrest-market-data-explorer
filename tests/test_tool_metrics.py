"""Tool attempt outcomes stay separate from business failures and unsafe labels."""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema.exceptions import ValidationError

from market_explorer.budget import BudgetExceeded
from market_explorer.metric_catalogue import CATALOGUE
from market_explorer.metrics import OPERATIONS, Instruments, tool_failure_outcome


@pytest.mark.parametrize(
    "failure,outcome",
    [
        (asyncio.CancelledError(), "cancelled"),
        (TimeoutError(), "timeout"),
        (BudgetExceeded("tool budget"), "budget_exhausted"),
        (ValueError("rejected arguments"), "policy_denied"),
        (ValidationError("invalid schema"), "policy_denied"),
        (PermissionError("scope denied"), "policy_denied"),
        (RuntimeError("unexpected dependency failure"), "error"),
        (
            BaseExceptionGroup(
                "cleanup", [BaseExceptionGroup("nested", [asyncio.CancelledError()])]
            ),
            "cancelled",
        ),
        (
            ExceptionGroup(
                "cleanup", [ExceptionGroup("nested", [ValueError()]), PermissionError()]
            ),
            "policy_denied",
        ),
        (BaseExceptionGroup("mixed", [asyncio.CancelledError(), RuntimeError()]), "error"),
        (ExceptionGroup("mixed controlled outcomes", [ValueError(), TimeoutError()]), "error"),
    ],
)
def test_tool_failure_classification_preserves_nested_outcomes(failure, outcome):
    assert tool_failure_outcome(failure) == outcome


def sample(instruments, status):
    return instruments.registry.get_sample_value(
        "market_agent_tool_calls_total", {"tool": "compare_symbols", "status": status}
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "failure,outcome,termination",
    [
        (ValueError("tool policy rejection"), "policy_denied", "rejected"),
        (TimeoutError(), "timeout", "timeout"),
        (BudgetExceeded("tool budget"), "budget_exhausted", "budget_exhausted"),
        (RuntimeError("source failed"), "error", "source_unavailable"),
        (ExceptionGroup("wrapped denial", [ValueError()]), "policy_denied", "rejected"),
    ],
)
async def test_production_market_loop_counts_actual_attempt_by_outcome(
    monkeypatch, failure, outcome, termination
):
    from market_explorer import agent

    instruments = Instruments()
    monkeypatch.setattr(agent, "record_tool", instruments.record_tool)
    calls = []

    async def call(*arguments):
        calls.append(arguments)
        raise failure

    context = {
        "symbols": ["CREST_A"],
        "start": "2025-01-01",
        "end": "2025-12-31",
        "metrics": ["price_change"],
    }
    result = await agent.run_loop(
        "Compare selected instruments", context, call, agent.ScriptedProvider(), "a" * 64
    )
    assert result["status"] == termination
    assert result["tool_calls"] == len(calls) == 1
    assert sample(instruments, outcome) == 1
    if outcome != "error":
        assert sample(instruments, "error") is None


def test_every_fixed_gateway_route_has_its_own_finite_metric_label():
    from market_explorer.ops_service import OPERATIONS as service_operations

    assert OPERATIONS == service_operations
    instruments = Instruments()
    for operation in service_operations:
        instruments.record_gateway(operation, "success", 0.001)
        assert (
            instruments.registry.get_sample_value(
                "ops_gateway_requests_total", {"operation": operation, "status": "success"}
            )
            == 1
        )
    assert (
        instruments.registry.get_sample_value(
            "ops_gateway_requests_total", {"operation": "other", "status": "success"}
        )
        is None
    )


def test_real_promql_failure_query_excludes_control_outcomes(tmp_path):
    """Execute the catalogue query in Prometheus' evaluator, not a Python copy."""
    template = CATALOGUE["tool_failures"].query
    assert template is not None
    query = template.replace("{selector,", '{namespace="bluecrest",service="market-explorer",')
    series = [
        {
            "series": f'market_agent_tool_calls_total{{namespace="bluecrest",service="market-explorer",status="{status}"}}',
            "values": str(value),
        }
        for status, value in [
            ("error", 3),
            ("dependency_failure", 4),
            ("cancelled", 100),
            ("timeout", 200),
            ("policy_denied", 300),
            ("budget_exhausted", 400),
        ]
    ]
    fixture = {
        "rule_files": [],
        "tests": [
            {
                "input_series": series,
                "promql_expr_test": [
                    {
                        "expr": f"sum({query})",
                        "eval_time": "0m",
                        "exp_samples": [{"labels": "{}", "value": 7}],
                    }
                ],
            }
        ],
    }
    path = tmp_path / "tool-outcomes.json"
    path.write_text(json.dumps(fixture))
    binary = Path(".local/bin/promtool")
    if not binary.is_file():
        raise RuntimeError("Install pinned tools with bash scripts/install-demo-tools.sh")
    result = subprocess.run(
        [str(binary), "test", "rules", str(path)], capture_output=True, text=True, timeout=20
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert re.search(r"SUCCESS", result.stdout)


@pytest.mark.asyncio
async def test_real_mcp_attempt_cancellation_is_not_an_execution_error(monkeypatch):
    """Run real stdio discovery/calculation, then cancel before accepting its result.

    The wrapper holds a real response at the client boundary. Cancelling that
    caller must record a cancelled attempt, preserve cancellation, and clean up
    the real MCP child; it must not increment the execution-error series.
    """
    from market_explorer import agent
    from market_explorer.data import load_dataset

    monkeypatch.setenv("MARKET_AGENT_MODE", "scripted")
    instruments = Instruments()
    monkeypatch.setattr(agent, "record_tool", instruments.record_tool)
    monkeypatch.setattr(agent, "agent_run", instruments.agent_run)
    original = agent.ClientSession.call_tool
    received = asyncio.Event()
    wait_forever = asyncio.Event()
    snapshot = load_dataset()

    async def hold_real_response(session, *args, **kwargs):
        response = await original(session, *args, **kwargs)
        assert not response.isError
        # The installed MCP server may use text JSON instead of structuredContent;
        # both are supported production transports for the same real calculation.
        payload = response.structuredContent or json.loads(response.content[0].text)
        assert payload["dataset_id"] == snapshot.dataset_id
        received.set()
        await wait_forever.wait()
        return response

    monkeypatch.setattr(agent.ClientSession, "call_tool", hold_real_response)
    task = asyncio.create_task(
        agent.investigate(
            "Compare selected instruments", snapshot, ["CREST_A"], "2025-01-01", "2025-12-31"
        )
    )
    waiting = asyncio.create_task(received.wait())
    try:
        done, _ = await asyncio.wait(
            {task, waiting}, timeout=15, return_when=asyncio.FIRST_COMPLETED
        )
        if task in done:
            await task  # Surface discovery/release errors, not a misleading wait failure.
            pytest.fail("Investigation completed before cancellation control")
        assert received.is_set(), "Real MCP calculation did not reach the client boundary"
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(task, timeout=10)
        assert sample(instruments, "cancelled") == 1
        assert sample(instruments, "error") is None
    finally:
        for pending in (task, waiting):
            if not pending.done():
                pending.cancel()
        await asyncio.gather(task, waiting, return_exceptions=True)


def test_fresh_gateway_import_does_not_load_jsonschema():
    """Measure the real dependency graph in a new interpreter, without mocks."""
    code = """
import sys
import market_explorer.ops_gateway
assert 'jsonschema' not in sys.modules
from market_explorer.metrics import tool_failure_outcome
from jsonschema.exceptions import ValidationError
assert tool_failure_outcome(ValidationError('invalid proposal')) == 'policy_denied'
"""
    result = subprocess.run(
        [sys.executable, "-c", code],
        env={**os.environ, "PYTHONPATH": str(Path("src").resolve())},
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert result.returncode == 0, result.stdout + result.stderr
