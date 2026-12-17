"""Actual SDK wire and MCP boundaries, with synthetic private material only."""

import copy
import json
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import httpx
import pytest
from openai import AsyncOpenAI

from market_explorer import ops_agent
from market_explorer.agent import OpenAIProvider
from market_explorer.agent_memory import MemoryScope, MemoryStore
from market_explorer.agent_release import load_release
from market_explorer.data_release import digest
from market_explorer.ops_agent import LiveProvider
from market_explorer.ops_service import envelope
from market_explorer.provider import ScriptedSteps
from market_explorer.targets import load_target

PRIVATE = "sk-confidentialplantedcredential123 customer order buy 300"
PRIVATE_NUMBER = 987654321.125


@pytest.mark.asyncio
@pytest.mark.parametrize("provider_type", [OpenAIProvider, LiveProvider])
async def test_actual_runtime_sdk_dispatch_minimises_observed_content(provider_type):
    requests = []

    def respond(request):
        requests.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "id": "controlled",
                "object": "chat.completion",
                "created": 1,
                "model": "gpt-4.1-mini",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "stop",
                        "message": {"role": "assistant", "content": '{"final":true}'},
                    }
                ],
            },
        )

    transport = httpx.AsyncClient(transport=httpx.MockTransport(respond))
    client = AsyncOpenAI(api_key="fixture-only", http_client=transport)
    provider = provider_type(client)
    observation = envelope(
        data={
            "name": "incident-demo",
            "ready": 0,
            "desired": 1,
            "message": PRIVATE,
            "annotations": {"customer": PRIVATE},
            "labels": {"ready": PRIVATE_NUMBER, "customer": PRIVATE},
            "unit": "MiB",
            "series": [
                {
                    "labels": {
                        "pod": "incident-demo-abcde",
                        "container": "app",
                        "position": PRIVATE,
                    },
                    "values": [[1, 32.0]],
                }
            ],
            "symbol": "CREST_A",
            "metrics": {"price_change": {"value": -1.0, "unit": "%"}},
        }
    )
    try:
        result = await provider.propose(
            PRIVATE,
            {"workload_id": "incident-demo", "symbols": ["CREST_A"], "message": PRIVATE},
            [observation, envelope(data=PRIVATE)],
        )
        assert result == {"final": True}
        assert len(requests) == 1
        wire = json.dumps(requests[0])
        assert PRIVATE not in wire and str(PRIVATE_NUMBER) not in wire
        user = json.loads(requests[0]["messages"][1]["content"])
        assert user["question"] in {"inspect_workload", "compare_instruments"}
        approved = user["tool_results"][0]
        if provider_type is LiveProvider:
            assert approved["data"]["ready"] == 0
            assert approved["data"]["series"][0]["values"] == [[1, 32.0]]
        else:
            assert approved["data"]["metrics"]["price_change"]["value"] == -1.0
        assert approved["source_evidence_id"] == observation["evidence_id"]
        assert approved["evidence_id"] != observation["evidence_id"]
        assert user["tool_results"][1]["state"] == "withheld"
    finally:
        await client.close()
    assert transport.is_closed


@pytest.mark.asyncio
async def test_policy_rejection_prevents_actual_sdk_dispatch():
    calls = []
    transport = httpx.AsyncClient(
        transport=httpx.MockTransport(lambda request: calls.append(request))
    )
    client = AsyncOpenAI(api_key="fixture-only", http_client=transport)
    provider = LiveProvider(client)
    try:
        with pytest.raises(ValueError):
            await provider.propose("Inspect", {"value": float("nan")}, [])
        assert not calls
    finally:
        await client.close()


class CaptureSteps(ScriptedSteps):
    def __init__(self):
        super().__init__(
            [
                {"tool": "get_deployment_details", "arguments": {"workload_id": "incident-demo"}},
                {"final": True},
            ]
        )
        self.contexts = []

    async def propose(self, question, context, evidence):
        self.contexts.append(copy.deepcopy(context))
        return await super().propose(question, context, evidence)


@pytest.mark.asyncio
@pytest.mark.parametrize("wrong_name", [False, True])
async def test_real_ops_mcp_memory_is_advisory_and_never_current_health(
    tmp_path, monkeypatch, wrong_name
):
    registry = tmp_path / "targets.json"
    registry.write_text(
        json.dumps(
            {
                "schema_version": "1",
                "targets": {
                    "kind-bluecrest-demo": {
                        "environment": "kind-bluecrest-demo",
                        "platform": "kind",
                        "context": "kind-bluecrest-demo",
                        "namespace": "bluecrest",
                        "cluster_resource_id": "kind://bluecrest-demo",
                        "cluster_uid": "fixture-cluster",
                        "namespace_uid": "fixture-namespace",
                        "api_server": "https://fixture.invalid:6443",
                    }
                },
            }
        )
    )
    monkeypatch.setenv("OPS_TARGET_REGISTRY", str(registry))
    target = load_target()
    requests = []

    class Gateway(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append(self.path)
            assert self.headers.get("Authorization") == "Bearer fixture-only"
            size = int(self.headers["Content-Length"])
            assert json.loads(self.rfile.read(size)) == {"workload_id": "incident-demo"}
            raw = envelope(
                data={
                    "name": "market-explorer" if wrong_name else "incident-demo",
                    "uid": "deployment-lifetime-1",
                    "desired": 1,
                    "ready": 0,
                    "available": 0,
                    "updated": 1,
                    "generation": 2,
                    "observed_generation": 2,
                    "pods": [],
                    "conditions": [],
                },
                observed_at=datetime.now(UTC).isoformat(),
                target=target.safe_identity(verified=True),
            )
            body = json.dumps(raw).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Gateway)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("OPS_GATEWAY_URL", f"http://127.0.0.1:{server.server_port}")
    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "fixture-only")
    monkeypatch.setenv("OPS_AGENT_MODE", "scripted")
    scope = MemoryScope(
        "kind-bluecrest-demo",
        "incident-demo",
        cluster_ref=target.cluster_ref,
        workload_ref=digest("deployment-lifetime-1"),
    )
    store = MemoryStore(tmp_path / "lessons.json")
    now = datetime.now(UTC)
    lesson = store.propose(
        scope,
        symptom="rollout_stalled",
        advice_codes=["check_rollout_generation"],
        evidence_refs=["a" * 20],
        expires_at=now + timedelta(hours=1),
        now=now - timedelta(seconds=1),
    )
    store.review(lesson.identity, reviewer="demo-reviewer")
    frozen = store.path.read_bytes()
    snapshot = store.retrieve(scope)
    retrieved_scopes = []
    original_retrieve = MemoryStore.retrieve

    def capture_retrieve(self, scope, **kwargs):
        retrieved_scopes.append(scope)
        return original_retrieve(self, scope, **kwargs)

    monkeypatch.setattr(MemoryStore, "retrieve", capture_retrieve)
    first, second = CaptureSteps(), CaptureSteps()
    try:
        result = await ops_agent.investigate(
            "Review",
            workload_id="incident-demo",
            provider=first,
            memory_store=MemoryStore(store.path, readonly=True),
        )
        other = await ops_agent.investigate(
            "Review",
            workload_id="incident-demo",
            provider=second,
            memory_store=MemoryStore(tmp_path / "independent.json", readonly=True),
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
    if wrong_name:
        assert result["status"] == other["status"] == "rejected"
        assert retrieved_scopes == []  # Refuse before reading any advisory lessons.
        assert result["memory"]["record_ids"] == []
        assert store.path.read_bytes() == frozen
        return
    assert result["status"] == other["status"] == "completed"
    first.assert_consumed()
    second.assert_consumed()
    assert requests == ["/v1/get_deployment_details"] * 2
    assert first.contexts[0]["advisory_memory"]["advice_codes"] == []
    assert first.contexts[1]["advisory_memory"]["advice_codes"] == ["check_rollout_generation"]
    assert result["memory"]["snapshot_digest"] == snapshot.digest
    assert result["memory"]["record_ids"] == [lesson.identity]
    assert result["execution"]["memory"] == result["memory"]
    assert any("0 ready of 1" in fact for fact in result["facts"])
    assert not any("check_rollout_generation" in fact for fact in result["facts"])
    assert not second.contexts[0]["advisory_memory"]["record_ids"]
    assert store.path.read_bytes() == frozen


@pytest.mark.asyncio
async def test_wrong_role_release_rejected_before_mcp_or_provider(monkeypatch):
    release = load_release("market", validate_environment=False)
    calls = []
    monkeypatch.setattr(ops_agent, "stdio_client", lambda *a, **k: calls.append("mcp"))
    monkeypatch.setattr(ops_agent, "LiveProvider", lambda *a, **k: calls.append("provider"))
    with pytest.raises(ValueError):
        await ops_agent.investigate("Review", release=release)
    assert not calls
