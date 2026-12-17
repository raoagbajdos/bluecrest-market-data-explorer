import json
import os
import signal
import subprocess
import sys
import time
from datetime import timedelta
from types import SimpleNamespace

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from market_explorer import python_tools


class FakeContext:
    def __init__(self, process):
        self.process = process

    def __enter__(self):
        return self.process

    def __exit__(self, *args):
        return False


@pytest.mark.parametrize("check", python_tools.COMMANDS)
def test_fixed_commands_and_bounded_output(monkeypatch, check):
    def run(command, **kwargs):
        assert command == [sys.executable, "-m", *python_tools.COMMANDS[check]]
        assert kwargs["cwd"] == python_tools.ROOT
        assert kwargs["stdin"] == subprocess.DEVNULL
        assert kwargs["shell"] is False
        assert kwargs["start_new_session"] is True
        kwargs["stdout"].write(b"a" * 12001)
        kwargs["stderr"].write(b"failed")
        process = SimpleNamespace(wait=lambda timeout: 1)
        return FakeContext(process)

    monkeypatch.setattr(python_tools.subprocess, "Popen", run)
    result = python_tools.run_python_check(check)
    assert not result["passed"]
    assert result["exit_code"] == 1
    assert len(result["stdout"]) == 12000
    assert result["stdout_truncated"]
    assert result["stderr"] == "failed"
    assert not result["stderr_truncated"]
    assert not result["timed_out"]


def test_timeout_is_not_success(monkeypatch):
    waits = []
    kills = []

    def wait(timeout=None):
        waits.append(timeout)
        if timeout is not None:
            raise subprocess.TimeoutExpired("fixed check", timeout)
        return -9

    def run(command, **kwargs):
        kwargs["stderr"].write(b"before timeout")
        return FakeContext(SimpleNamespace(wait=wait, pid=1234))

    monkeypatch.setattr(python_tools.subprocess, "Popen", run)
    monkeypatch.setattr(python_tools.os, "killpg", lambda pid, sig: kills.append((pid, sig)))
    result = python_tools.run_python_check("tests")
    assert result["timed_out"]
    assert not result["passed"]
    assert result["exit_code"] is None
    assert result["stderr"] == "before timeout"
    assert waits == [60, None]
    assert kills == [(1234, signal.SIGKILL)]


def test_rejects_unsupported_process_cleanup(monkeypatch):
    monkeypatch.setattr(python_tools.os, "name", "nt")
    with pytest.raises(RuntimeError, match="POSIX"):
        python_tools.run_python_check("startup")


@pytest.mark.skipif(os.name != "posix", reason="POSIX process groups")
def test_timeout_stops_real_descendant(monkeypatch, tmp_path):
    # A surviving descendant would write escaped.txt after the deadline.
    script = tmp_path / "hanging_check.py"
    script.write_text(
        "import subprocess, sys, time\n"
        "child = subprocess.Popen([sys.executable, '-c', "
        '"import time; from pathlib import Path; time.sleep(1.5); '
        "Path('escaped.txt').write_text('survived')\"])\n"
        "from pathlib import Path\n"
        "Path('spawned.txt').write_text(str(child.pid))\n"
        "time.sleep(30)\n"
    )
    monkeypatch.setattr(python_tools, "ROOT", tmp_path)
    monkeypatch.setitem(python_tools.COMMANDS, "startup", ("hanging_check",))
    monkeypatch.setattr(python_tools, "TIMEOUT_SECONDS", 0.8)
    result = python_tools.run_python_check("startup")
    assert result["timed_out"]
    assert (tmp_path / "spawned.txt").exists()
    time.sleep(2)
    assert not (tmp_path / "escaped.txt").exists()


def test_rejects_unapproved_command():
    with pytest.raises(ValueError, match="Unsupported"):
        python_tools.run_python_check("exec")


@pytest.mark.asyncio
async def test_real_python_tools_protocol():
    params = StdioServerParameters(
        command=sys.executable, args=["-m", "market_explorer.python_tools"]
    )
    async with (
        stdio_client(params) as (read, write),
        ClientSession(read, write, read_timeout_seconds=timedelta(seconds=15)) as session,
    ):
        await session.initialize()
        discovered = await session.list_tools()
        assert {tool.name for tool in discovered.tools} == {
            "python_environment",
            "run_python_check",
        }
        schemas = {tool.name: tool.inputSchema for tool in discovered.tools}
        assert schemas["run_python_check"]["properties"]["check"]["enum"] == [
            "lint",
            "format",
            "types",
            "tests",
            "startup",
        ]
        assert schemas["run_python_check"].get("additionalProperties") is False
        environment = await session.call_tool("python_environment", {})
        assert not environment.isError
        data = environment.structuredContent or json.loads(environment.content[0].text)
        assert data["python"].startswith("3.12.")
        assert data["packages"]["black"] == "26.12.0"
        formatting = await session.call_tool("run_python_check", {"check": "format"})
        formatted = formatting.structuredContent or json.loads(formatting.content[0].text)
        assert "Black" in formatted["stderr"] or "files" in formatted["stderr"]
        assert "ruff format" not in formatted["stderr"]
        startup = await session.call_tool("run_python_check", {"check": "startup"})
        assert not startup.isError
        data = startup.structuredContent or json.loads(startup.content[0].text)
        assert data["passed"]
        for name, arguments in (
            ("run_python_check", {"check": "exec"}),
            ("run_python_check", {"check": "startup", "path": "/etc/passwd"}),
            ("python_environment", {"command": "env"}),
            ("execute_shell", {"command": "ls"}),
        ):
            result = await session.call_tool(name, arguments)
            assert result.isError


def test_formatter_policy_is_black_independent_of_command_dispatch():
    assert python_tools.COMMANDS["format"] == ("black", "--check", ".")


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["cancel", "timeout"])
async def test_protocol_cancellation_and_timeout_kill_descendants(tmp_path, mode):
    import asyncio

    (tmp_path / "hang.py").write_text(
        "import subprocess,sys,time\n"
        "from pathlib import Path\n"
        "subprocess.Popen([sys.executable,'-c',\"import time;from pathlib import Path;time.sleep(2);Path('escaped').write_text('bad')\"])\n"
        "Path('started').write_text('yes')\n"
        "time.sleep(30)\n"
    )
    bootstrap = tmp_path / "server.py"
    bootstrap.write_text(
        "from pathlib import Path\nfrom market_explorer import python_tools as t\n"
        f"t.ROOT=Path({str(tmp_path)!r})\n"
        "t.COMMANDS['startup']=('hang',)\n"
        + ("t.TIMEOUT_SECONDS=0.7\n" if mode == "timeout" else "")
        + "t.main()\n"
    )
    params = StdioServerParameters(command=sys.executable, args=[str(bootstrap)])
    async with stdio_client(params) as (r, w), ClientSession(r, w) as session:
        await session.initialize()
        request_id = session._request_id
        running = asyncio.create_task(session.call_tool("run_python_check", {"check": "startup"}))
        for _ in range(100):
            if (tmp_path / "started").exists():
                break
            await asyncio.sleep(0.05)
        assert (tmp_path / "started").exists()
        if mode == "timeout":
            result = await asyncio.wait_for(running, timeout=5)
            data = result.structuredContent or json.loads(result.content[0].text)
            assert data["timed_out"] and not data["passed"]
            assert data["exit_code"] is None
            await asyncio.sleep(2.3)
            assert not (tmp_path / "escaped").exists()
            return
        from mcp.types import CancelledNotification, CancelledNotificationParams, ClientNotification

        await session.send_notification(
            ClientNotification(
                CancelledNotification(params=CancelledNotificationParams(requestId=request_id))
            )
        )
        running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await running
        await asyncio.sleep(2.3)
        assert not (tmp_path / "escaped").exists()
