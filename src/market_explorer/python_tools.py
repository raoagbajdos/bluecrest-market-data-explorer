"""Fixed local Python development checks; this server is not a sandbox."""

import asyncio
import os
import platform
import signal
import subprocess
import sys
import tempfile
import threading
import time
from importlib.metadata import version
from pathlib import Path
from typing import Literal

from mcp.server.fastmcp import FastMCP

Check = Literal["lint", "format", "types", "tests", "startup"]
ROOT = Path(__file__).resolve().parents[2]
COMMANDS = {
    "lint": ("ruff", "check", "."),
    "format": ("black", "--check", "."),
    "types": ("mypy", "src"),
    "tests": ("pytest",),
    "startup": ("market_explorer.startup",),
}
TIMEOUT_SECONDS = 60
OUTPUT_BYTES = 12000
mcp = FastMCP("bluecrest-python-development")


@mcp.tool()
def python_environment() -> dict:
    """Describe Python and selected installed packages without exposing environment variables."""
    return {
        "python": platform.python_version(),
        "packages": {
            name: version(name) for name in ("streamlit", "mcp", "pytest", "black", "ruff", "mypy")
        },
    }


def run_python_check(check: Check, *, cancel_event: threading.Event | None = None) -> dict:
    """Run one fixed repository check, bounded to sixty seconds and limited output.

    Checks execute trusted repository code with this process's privileges. Review
    the checkout before enabling this development server. No shell or arbitrary
    file/command arguments are accepted. POSIX process groups are required to
    terminate the check and its ordinary descendants together on timeout.
    """
    if check not in COMMANDS:
        raise ValueError("Unsupported Python check")
    if os.name != "posix":
        raise RuntimeError("Python checks require POSIX process-group cleanup")
    command = [sys.executable, "-m", *COMMANDS[check]]
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        timed_out = False
        with subprocess.Popen(
            command,
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            shell=False,
            start_new_session=True,
        ) as process:
            try:
                if cancel_event is None:
                    exit_code = process.wait(timeout=TIMEOUT_SECONDS)
                else:
                    deadline = time.monotonic() + TIMEOUT_SECONDS
                    while True:
                        if cancel_event.is_set():
                            try:
                                os.killpg(process.pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass  # Process group exited before cancellation arrived.
                            process.wait()
                            raise InterruptedError("Development check cancelled")
                        remaining = deadline - time.monotonic()
                        if remaining <= 0:
                            raise subprocess.TimeoutExpired(command, TIMEOUT_SECONDS)
                        try:
                            exit_code = process.wait(timeout=min(0.1, remaining))
                            break
                        except subprocess.TimeoutExpired:
                            continue
            except subprocess.TimeoutExpired:
                timed_out = True
                exit_code = None
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass  # The entire group already exited.
                process.wait()
        output: dict[str, str | bool] = {}
        for name, stream in (("stdout", stdout), ("stderr", stderr)):
            size = stream.tell()
            stream.seek(0)
            output[name] = stream.read(OUTPUT_BYTES).decode("utf-8", errors="replace")
            output[f"{name}_truncated"] = size > OUTPUT_BYTES
    return {
        "check": check,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "passed": exit_code == 0 and not timed_out,
        "untrusted_content": True,
        **output,
    }


@mcp.tool(name="run_python_check")
async def check_tool(check: Check) -> dict:
    """Run a fixed development check; cancellation stops its process group.

    A cancelled await does not stop a Python thread. The event explicitly tells
    the polling worker to kill/reap the child and its descendants before returning.
    """
    cancelled = threading.Event()
    task = asyncio.create_task(asyncio.to_thread(run_python_check, check, cancel_event=cancelled))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        cancelled.set()
        try:
            await task
        except InterruptedError:
            pass
        raise


def main() -> None:
    # Reject extra fields in the pinned SDK's generated argument wrappers.
    for name in ("python_environment", "run_python_check"):
        tool = mcp._tool_manager.get_tool(name)
        assert tool is not None
        tool.fn_metadata.arg_model.model_config["extra"] = "forbid"
        tool.fn_metadata.arg_model.model_rebuild(force=True)
        # FastMCP stores the advertised schema separately at decoration time.
        # Rebuild both so discovery and runtime validation agree on extra fields.
        tool.parameters = tool.fn_metadata.arg_model.model_json_schema(by_alias=True)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
