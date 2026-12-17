# Deterministic evaluation
Run `uv run pytest tests/test_agent.py tests/test_mcp.py tests/test_analytics.py -v`.
The case expectations are executable assertions; pytest output is the result record.

Calculation: hand-calculated return/drawdown fixtures in test_analytics.
Protocol: actual subprocess initialize/discover/call/error/shutdown in test_mcp.
Boundaries: arbitrary file paths, shell, Kubernetes, unsupported metrics and extra fields rejected before execution.
Orchestration: completion, fabricated provenance, repeated calls, timeouts and unsupported numerical claims in test_agent.
Live model answer quality is unverified. Scripted mode ignores the natural-language question and requests the selected comparison; it is not a natural-language model.
CSV strings cannot select tools: instruments are schema-validated, and the tool set is a fixed allowlist. No model-authored numerical prose is rendered; numbers are displayed from validated tool evidence.

Observed in this workspace: 12 agent boundary/orchestration tests passed in 2.58 seconds; real MCP subprocess integration passed as part of an earlier 11-test run in 36.17 seconds. A direct `investigate` smoke call completed with one tool invocation and two scripted provider requests. No live model evaluation was performed. These timings include local process/import conditions and are not service objectives.

| Requested case | Executable coverage / limitation |
|---|---|
| Valid comparison | agent completion and direct investigation smoke |
| Unknown instrument | real MCP invalid symbol call |
| Empty dates | real MCP date window with no observations |
| Insufficient observations | analytics fixture tests; no separate agent-loop case |
| Unsupported metrics | schema rejection test |
| Malformed arguments | nested and outer MCP extra fields rejected |
| Arbitrary file | path argument rejection |
| Kubernetes invocation | unsupported tool rejection |
| Embedded instructions | malicious proposal rejected; no live CSV prompt-injection evaluation |
| Repeated calls | tool budget assertion |
| Tool errors | error termination assertion |
| Slow tools | per-call timeout assertion |
| Unsupported numerical answer | model proposal with numerical answer rejected |

Latest protocol rerun: 1 passed in 3.92 seconds, including extra-field rejection at both wrapper and nested request levels. SDK v1 generated argument wrappers default to ignoring extra fields, so the server explicitly changes their Pydantic configuration and rebuilds them. This private SDK integration is version-dependent and protected by the subprocess test. Keep the MCP dependency pinned when upgrading.
