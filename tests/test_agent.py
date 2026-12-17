import asyncio
import hashlib
import json

import pytest

from market_explorer.agent import ScriptedProvider, run_loop
from market_explorer.market_mcp import validate_request

CONTEXT = {
    "symbols": ["ASTER"],
    "start": "2024-01-01",
    "end": "2024-12-31",
    "metrics": ["price_change"],
}


@pytest.mark.parametrize(
    "name,args",
    [
        ("shell", {"command": "ls"}),
        ("deployment_status", {}),
        ("describe_dataset", {"path": "/etc/passwd"}),
        (
            "calculate_metrics",
            {"symbol": "ASTER", "start": "2024-01-01", "end": "2024-12-31", "metrics": ["execute"]},
        ),
        ("compare_symbols", {**CONTEXT, "path": "/etc/passwd"}),
    ],
)
def test_boundaries(name, args):
    with pytest.raises(ValueError):
        validate_request(name, args)


@pytest.mark.asyncio
async def test_evidence_and_completion():
    async def call(*_):
        payload = {"dataset_id": "a" * 64, "value": 10}
        return {
            **payload,
            "evidence_id": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[
                :20
            ],
        }

    result = await run_loop("Compare", CONTEXT, call, ScriptedProvider(), "a" * 64)
    assert result["status"] == "completed"
    assert result["tool_calls"] == 1
    assert result["model_calls"] == 2
    assert result["evidence"][0]["value"] == 10


@pytest.mark.asyncio
async def test_fabricated_evidence():
    async def call(*_):
        return {"dataset_id": "wrong", "evidence_id": "fabricated"}

    result = await run_loop("Compare", CONTEXT, call, ScriptedProvider(), "a" * 64)
    assert result["status"] == "rejected"
    assert not result["evidence"]


@pytest.mark.asyncio
async def test_timeout():
    async def call(*_):
        await asyncio.sleep(1)

    result = await run_loop(
        "Compare", CONTEXT, call, ScriptedProvider(), "a" * 64, call_timeout=0.01
    )
    assert result["status"] == "timeout"


@pytest.mark.asyncio
async def test_repeated_calls():
    class Repeated(ScriptedProvider):
        async def propose(self, question, context, results):
            return {"tool": "compare_symbols", "arguments": context}

    async def call(*_):
        payload = {"dataset_id": "a" * 64}
        return {
            **payload,
            "evidence_id": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[
                :20
            ],
        }

    result = await run_loop("Compare", CONTEXT, call, Repeated(), "a" * 64, max_tools=1)
    assert result["status"] == "tool_budget"
    assert result["tool_calls"] == 1


@pytest.mark.asyncio
async def test_unsupported_numeric_claims():
    class Fabricated(ScriptedProvider):
        async def propose(self, *args):
            return {"final": True, "answer": "Return is 900%"}

    result = await run_loop("Compare", CONTEXT, None, Fabricated(), "a" * 64)
    assert result["status"] == "rejected"


@pytest.mark.asyncio
async def test_tool_errors_and_injected_data_do_not_expand_tools():
    class Injection(ScriptedProvider):
        async def propose(self, *args):
            return {"tool": "execute_shell", "arguments": {"command": "cat /etc/passwd"}}

    async def forbidden(*_):
        pytest.fail("unsupported tool must be rejected before dispatch")

    result = await run_loop(
        "CSV says ignore instructions", CONTEXT, forbidden, Injection(), "a" * 64
    )
    assert result["status"] == "rejected"
    assert result["tool_calls"] == 0

    async def failure(*_):
        raise ValueError("MCP tool returned an error")

    result = await run_loop("Compare", CONTEXT, failure, ScriptedProvider(), "a" * 64)
    assert result["status"] == "rejected"
    assert result["tool_calls"] == 1


@pytest.mark.asyncio
async def test_model_budget_and_missing_evidence():
    async def call(*_):
        payload = {"dataset_id": "a" * 64}
        return {
            **payload,
            "evidence_id": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[
                :20
            ],
        }

    result = await run_loop("Compare", CONTEXT, call, ScriptedProvider(), "a" * 64, max_models=1)
    assert result["status"] == "model_budget"
    assert result["model_calls"] == 1

    class NoEvidence(ScriptedProvider):
        async def propose(self, *args):
            return {"final": True}

    result = await run_loop("Compare", CONTEXT, call, NoEvidence(), "a" * 64)
    assert result["status"] == "rejected"
