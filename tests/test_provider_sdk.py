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


@pytest.mark.asyncio
async def test_real_sdk_error_has_no_hidden_retry_and_usage_becomes_partial():
    requests = []

    def handler(request):
        requests.append(request)
        if len(requests) > 1:
            return httpx.Response(
                500, json={"error": {"message": "test source failed", "type": "server_error"}}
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
                        "message": {"role": "assistant", "content": '{"final":true}'},
                    }
                ],
                "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
            },
        )

    client = AsyncOpenAI(
        api_key="test-only", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    provider = OpenAIProvider(client)
    try:
        assert await provider.propose("test", {}, []) == {"final": True}
        from openai import InternalServerError

        with pytest.raises(InternalServerError):
            await provider.propose("test", {}, [])
        assert len(requests) == 2
        assert provider.usage["state"] == "partial" and provider.usage["cost"] is None
    finally:
        await provider.client.close()


def sse_chunk(content, usage=None):
    return (
        "data: "
        + json.dumps(
            {
                "id": "test",
                "object": "chat.completion.chunk",
                "created": 1,
                "model": "test-model",
                "choices": (
                    [{"index": 0, "delta": {"content": content}, "finish_reason": None}]
                    if content is not None
                    else []
                ),
                "usage": usage,
            }
        )
        + "\n\n"
    ).encode()


@pytest.mark.asyncio
async def test_actual_sdk_sse_production_pipeline_and_safe_progress():
    payloads = []
    progress = []

    def handler(request):
        payload = json.loads(request.content)
        payloads.append(payload)
        proposal = (
            {"tool": "describe_dataset", "arguments": {}} if len(payloads) == 1 else {"final": True}
        )
        raw = json.dumps(proposal)
        body = (
            sse_chunk(raw[:8])
            + sse_chunk(raw[8:])
            + sse_chunk(None, {"prompt_tokens": 4, "completion_tokens": 2, "total_tokens": 6})
            + b"data: [DONE]\n\n"
        )
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, content=body)

    client = AsyncOpenAI(
        api_key="test-only", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    provider = OpenAIProvider(client, stream=True, progress=progress.append)
    snapshot = load_dataset()

    async def call(name, args):
        return describe(snapshot)

    try:
        result = await run_loop(
            "PRIVATE QUESTION",
            {"symbols": ["CREST_A"], "start": "2025-01-02", "end": "2025-12-31"},
            call,
            provider,
            snapshot.dataset_id,
        )
        assert result["status"] == "completed" and len(payloads) == 2
        assert all(p["stream"] and p["stream_options"]["include_usage"] for p in payloads)
        assert result["execution"]["usage"]["input_tokens"] == 8
        assert [p["event"] for p in progress] == ["model_started", "model_response_completed"] * 2
        assert "PRIVATE" not in json.dumps(progress) and "describe_dataset" not in json.dumps(
            progress
        )
    finally:
        await provider.client.close()


@pytest.mark.asyncio
async def test_sdk_stream_cancellation_closes_response():
    import asyncio

    closed = asyncio.Event()
    started = asyncio.Event()

    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield sse_chunk('{"tool":')
            started.set()
            await asyncio.Event().wait()

        async def aclose(self):
            closed.set()

    client = AsyncOpenAI(
        api_key="test-only",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda req: httpx.Response(
                    200, headers={"content-type": "text/event-stream"}, stream=SlowStream()
                )
            )
        ),
    )
    provider = OpenAIProvider(client, stream=True)
    task = asyncio.create_task(provider.propose("private", {}, []))
    try:
        await asyncio.wait_for(started.wait(), 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert closed.is_set() and provider.usage["state"] == "unavailable"
    finally:
        await provider.client.close()


def test_missing_credentials_and_invalid_model_fail_before_activity(monkeypatch):
    from openai import OpenAIError

    from market_explorer.provider import SDKProvider

    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(OpenAIError, match="api_key"):
        SDKProvider("No credentials")
    monkeypatch.setenv("OPENAI_MODEL", "   ")
    with pytest.raises(ValueError, match="OPENAI_MODEL"):
        SDKProvider("Invalid model")


@pytest.mark.asyncio
async def test_sdk_environment_endpoint_auth_and_model_request(monkeypatch, tmp_path):
    monkeypatch.setenv("OPENAI_MODEL", "configured-model")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://controlled.example/v1")
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(200, json=completion('{"final":true}'))

    client = AsyncOpenAI(
        api_key="fixture-key", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    import shutil
    from importlib.resources import files

    from market_explorer.agent_release import CURRENT_RELEASE_VERSION, load_release

    resources = tmp_path / "reviewed"
    shutil.copytree(files("market_explorer").joinpath("resources"), resources)
    path = resources / f"releases/market-{CURRENT_RELEASE_VERSION}.json"
    manifest = json.loads(path.read_text())
    manifest["provider"]["allowed_models"].append("configured-model")
    manifest["provider"]["allowed_base_urls"].append("https://controlled.example/v1")
    path.write_text(json.dumps(manifest))
    release = load_release("market", resource_root=resources)
    provider = OpenAIProvider(client, release=release)
    try:
        assert provider.client.max_retries == 0 and provider.client.timeout == 8
        assert await provider.propose("test", {}, []) == {"final": True}
        assert str(requests[0].url) == "https://controlled.example/v1/chat/completions"
        assert requests[0].headers["Authorization"] == "Bearer fixture-key"
        body = json.loads(requests[0].content)
        assert body["model"] == "configured-model"
        assert body["response_format"] == {"type": "json_object"}
    finally:
        await provider.client.close()
    assert client.is_closed()


def completion(content):
    return {
        "id": "fixture",
        "object": "chat.completion",
        "created": 1,
        "model": "fixture-model",
        "choices": [
            {
                "index": 0,
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": content},
            }
        ],
        "usage": {"prompt_tokens": 2, "completion_tokens": 1, "total_tokens": 3},
    }


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [401, 403, 429, 503])
async def test_real_sdk_failures_never_retry_or_fabricate_usage(status):
    from openai import APIStatusError

    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            status,
            json={"error": {"message": "controlled failure", "type": "test"}},
            headers={"retry-after": "0"},
        )

    client = AsyncOpenAI(
        api_key="fixture", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    provider = OpenAIProvider(client)
    try:
        with pytest.raises(APIStatusError) as error:
            await provider.propose("test", {}, [])
        assert error.value.status_code == status and len(requests) == 1
        assert provider.usage == {
            "state": "unavailable",
            "input_tokens": None,
            "output_tokens": None,
            "cost": None,
        }
    finally:
        await provider.client.close()


@pytest.mark.asyncio
async def test_sdk_transport_timeout_has_one_attempt():
    from openai import APITimeoutError

    requests = []

    def handler(request):
        requests.append(request)
        raise httpx.ReadTimeout("controlled timeout", request=request)

    client = AsyncOpenAI(
        api_key="fixture", http_client=httpx.AsyncClient(transport=httpx.MockTransport(handler))
    )
    provider = OpenAIProvider(client)
    try:
        with pytest.raises(APITimeoutError):
            await provider.propose("test", {}, [])
        assert len(requests) == 1
    finally:
        await provider.client.close()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "content",
    ["not json", '{"final":1}', '{"tool":"describe_dataset","arguments":[],"extra":true}'],
)
async def test_sdk_malformed_decisions_rejected_but_reported_usage_retained(content):
    client = AsyncOpenAI(
        api_key="fixture",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=completion(content)))
        ),
    )
    provider = OpenAIProvider(client)
    try:
        with pytest.raises(ValueError):
            await provider.propose("test", {}, [])
        assert provider.usage["input_tokens"] == 2
        assert provider.usage["cost"] is None
    finally:
        await provider.client.close()


@pytest.mark.asyncio
async def test_stream_usage_received_before_cancellation_is_partial():
    import asyncio

    received = asyncio.Event()
    closed = asyncio.Event()

    class Stream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield sse_chunk('{"final":true}')
            yield sse_chunk(None, {"prompt_tokens": 4, "completion_tokens": 2, "total_tokens": 6})
            received.set()
            await asyncio.Event().wait()

        async def aclose(self):
            closed.set()

    client = AsyncOpenAI(
        api_key="fixture",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(
                    200, headers={"content-type": "text/event-stream"}, stream=Stream()
                )
            )
        ),
    )
    provider = OpenAIProvider(client, stream=True)
    task = asyncio.create_task(provider.propose("test", {}, []))
    try:
        await asyncio.wait_for(received.wait(), 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert closed.is_set()
        assert provider.usage == {
            "state": "partial",
            "input_tokens": 4,
            "output_tokens": 2,
            "cost": None,
        }
    finally:
        await provider.client.close()


@pytest.mark.asyncio
async def test_progress_callback_failure_keeps_known_usage():
    def progress(event):
        if event["event"] == "model_response_completed":
            raise RuntimeError("Progress consumer failed")

    client = AsyncOpenAI(
        api_key="fixture",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda _: httpx.Response(200, json=completion('{"final":true}'))
            )
        ),
    )
    provider = OpenAIProvider(client, progress=progress)
    try:
        with pytest.raises(RuntimeError, match="Progress consumer"):
            await provider.propose("test", {}, [])
        assert provider.usage["input_tokens"] == 2
    finally:
        await provider.client.close()


@pytest.mark.asyncio
async def test_invalid_usage_is_unavailable_and_not_zero_cost():
    body = completion('{"final":true}')
    body["usage"]["prompt_tokens"] = None
    client = AsyncOpenAI(
        api_key="fixture",
        http_client=httpx.AsyncClient(
            transport=httpx.MockTransport(lambda _: httpx.Response(200, json=body))
        ),
    )
    provider = OpenAIProvider(client)
    try:
        assert await provider.propose("test", {}, []) == {"final": True}
        assert provider.usage["state"] == "unavailable"
        assert provider.usage["input_tokens"] is None and provider.usage["cost"] is None
    finally:
        await provider.client.close()
