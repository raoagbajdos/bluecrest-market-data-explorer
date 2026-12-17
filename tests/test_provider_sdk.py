import json

import httpx
import pytest
from openai import AsyncOpenAI

from market_explorer.agent import OpenAIProvider, run_loop
from market_explorer.analytics import describe
from market_explorer.data import load_dataset
from market_explorer.provider import ScriptedSteps


@pytest.mark.asyncio
async def test_real_sdk_http_adapter_usage_next_step_and_cleanup():
    requests = []

    def handler(request):
        payload = json.loads(request.content)
        requests.append(payload)
        content = (
            {"tool": "describe_dataset", "arguments": {}} if len(requests) == 1 else {"final": True}
        )
        return httpx.Response(
            200,
            json={
                "id": "test",
                "object": "chat.completion",
                "created": 1,
                "model": "test-model",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": json.dumps(content)},
                    }
                ],
                "usage": {"prompt_tokens": 12, "completion_tokens": 3, "total_tokens": 15},
            },
        )

    transport = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    client = AsyncOpenAI(api_key="test-only", http_client=transport, max_retries=0)
    provider = OpenAIProvider(client)
    snapshot = load_dataset()
    context = {
        "symbols": ["CREST_A"],
        "start": "2025-01-02",
        "end": "2025-12-31",
        "metrics": ["price_change"],
    }

    async def call(name, args):
        return describe(snapshot)

    try:
        result = await run_loop("Describe", context, call, provider, snapshot.dataset_id)
        assert result["status"] == "completed" and len(requests) == 2
        assert json.loads(requests[1]["messages"][1]["content"])["tool_results"]
        assert result["execution"]["usage"]["input_tokens"] == 24
        assert requests[0]["max_completion_tokens"] == 600
    finally:
        await client.close()
    assert transport.is_closed


@pytest.mark.asyncio
async def test_normalized_steps_are_consumed_by_production_loop():
    snapshot = load_dataset()
    provider = ScriptedSteps([{"tool": "describe_dataset", "arguments": {}}, {"final": True}])

    async def call(name, args):
        return describe(snapshot)

    result = await run_loop(
        "Describe",
        {"symbols": ["CREST_A"], "start": "2025-01-02", "end": "2025-12-31"},
        call,
        provider,
        snapshot.dataset_id,
    )
    provider.assert_consumed()
    assert (
        result["status"] == "completed" and result["execution"]["usage"]["state"] == "unavailable"
    )
    with pytest.raises(AssertionError):
        await provider.propose("", {}, [])
