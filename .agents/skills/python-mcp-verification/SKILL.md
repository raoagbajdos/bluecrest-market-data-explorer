---
name: python-mcp-verification
description: Verify the repository's Python development MCP over actual stdio, including Black, schema boundaries, timeouts and cancellation.
---

Read src/market_explorer/python_tools.py and tests/test_python_tools.py. Run the
actual subprocess protocol suite, not only the COMMANDS mapping assertions:
`uv run pytest tests/test_python_tools.py`. Check initialization, discovery,
extra-forbidden schemas, valid checks, invalid/unknown inputs, output bounds,
process timeout and explicit cancellation notification with descendant cleanup.

The format tool must run Black --check; Ruff is lint/import checking. Keep only
fixed named checks; never add arbitrary code, shell, paths or model arguments.
Trusted repository execution is not a sandbox. Fixtures must isolate temporary
files and avoid production credentials. Distinguish a deliberately failing check
from a failed MCP transport, and record actual exit codes and current source.
