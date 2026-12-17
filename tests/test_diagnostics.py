"""Development diagnostic boundaries are checked without cluster credentials."""

import sys
from datetime import timedelta

import pytest
from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client

from market_explorer import diagnostics


def test_diagnostic_identity_required(monkeypatch):
    monkeypatch.delenv("DIAGNOSTIC_KUBECONFIG", raising=False)
    with pytest.raises(ValueError, match="restricted local identity"):
        diagnostics.deployment_status()


def test_diagnostic_input_boundaries():
    with pytest.raises(ValueError, match="identifier"):
        diagnostics.pod_logs("../../etc/passwd")
    with pytest.raises(ValueError, match="limit"):
        diagnostics.pod_logs("market-explorer-demo", 201)


@pytest.mark.asyncio
async def test_diagnostic_protocol(monkeypatch):
    monkeypatch.delenv("DIAGNOSTIC_KUBECONFIG", raising=False)
    parameters = StdioServerParameters(
        command=sys.executable, args=["-m", "market_explorer.diagnostics"]
    )
    async with (
        stdio_client(parameters) as (read, write),
        ClientSession(read, write, read_timeout_seconds=timedelta(seconds=5)) as session,
    ):
        await session.initialize()
        assert {t.name for t in (await session.list_tools()).tools} == {
            "deployment_status",
            "recent_events",
            "pod_logs",
        }
        for tool, arguments in [
            ("pod_logs", {"pod_id": "../../etc/passwd"}),
            ("deployment_status", {}),
            ("exec", {"command": "id"}),
        ]:
            result = await session.call_tool(tool, arguments)
            assert result.isError
