import json
import sys
from datetime import timedelta

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@pytest.mark.asyncio
async def test_real_protocol():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "market_explorer.market_mcp"]
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write, read_timeout_seconds=timedelta(seconds=10)) as session,
    ):
        await session.initialize()
        tools = await session.list_tools()
        assert {t.name for t in tools.tools} == {
            "describe_dataset",
            "calculate_metrics",
            "compare_symbols",
        }
        result = await session.call_tool("describe_dataset", {})
        assert not result.isError
        data = result.structuredContent or json.loads(result.content[0].text)
        assert data["dataset_id"]
        args = {
            "symbol": data["symbols"][0],
            "start": data["start"],
            "end": data["end"],
            "metrics": ["price_change"],
        }
        valid = await session.call_tool("calculate_metrics", {"request": args})
        assert not valid.isError
        extra = await session.call_tool(
            "calculate_metrics", {"request": args, "path": "/etc/passwd"}
        )
        assert extra.isError
        extra_description = await session.call_tool("describe_dataset", {"path": "/etc/passwd"})
        assert extra_description.isError
        for change in ({"symbol": "UNKNOWN"}, {"start": "1900-01-01", "end": "1900-01-02"}):
            invalid = await session.call_tool("calculate_metrics", {"request": {**args, **change}})
            assert invalid.isError
        bad = await session.call_tool("calculate_metrics", {"request": {"path": "/etc/passwd"}})
        assert bad.isError
        unknown = await session.call_tool("execute_shell", {"command": "ls"})
        assert unknown.isError
