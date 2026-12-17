# Actual SDK and agent integration

The application imports the OpenAI Python SDK (`openai==2.54.0` in pyproject.toml
and uv.lock), not the Agents SDK Runner. Installed package metadata was inspected
and matched2.54.0. Application-owned market/operations loops call SDKProvider;
strict normalized ScriptedSteps test those same loops without another orchestrator.

Trusted process settings select `OPENAI_MODEL` (default gpt-4.1-mini),
`OPENAI_API_KEY` and optional SDK `OPENAI_BASE_URL`. This is direct OpenAI-compatible
configuration, not automatic Azure OpenAI deployment discovery. No model argument
can choose endpoint/credentials. Azure AKS deployment is separate from model hosting.
Absent credentials fail SDK construction; blank/oversized model IDs fail before
client construction. Both runtime modes default to labelled scripted decisions.

`tests/test_provider_sdk.py` uses actual AsyncOpenAI with httpx.MockTransport,
including requests, Authorization header, custom endpoint, model selection,
JSON decisions, subsequent evidence submission, SSE progress, cancellation and
cleanup. 401/403/429/503 and transport timeouts make exactly one request: retries
are deliberately disabled even for an injected client's defaults. Eight-second
per-call SDK timeout combines with application-owned overall budgets. Lifecycle
progress contains only approved event metadata, no raw tokens/prompts/tool results.

Usage is provider-reported complete/partial/unavailable; malformed/missing values
are not zero. Usage already received survives cancellation or a failing progress
consumer; an interrupted stream stays partial. Cost remains unknown. These fixture
tokens are simulated metadata, not billed model usage. Output parsing rejects
malformed JSON and schema-invalid decisions; service scope and semantic final
validators remain separate from JSON shape. This is JSON decision routing, not
native OpenAI function-call API use or provider-enforced final-output schema.

Real MCP start/initialize/discover/invoke/invalid/error/shutdown is tested separately
in tests/test_mcp.py and tests/test_ops.py. SDK transport tests, production-loop
scripted tests and subprocess MCP establish different properties; the versioned
catalogue/gate retains those categories. No hosted trace exporter is configured.

Executed commands:

```sh
uv run pytest tests/test_provider_sdk.py -q
uv run pytest tests/test_mcp.py tests/test_agent.py tests/test_ops.py tests/test_runtime_contracts.py -q
uv run ruff check src/market_explorer/provider.py tests/test_provider_sdk.py
uv run mypy src/market_explorer/provider.py
```

The initial SDK collection failed because macOS hidden flags prevented editable
package discovery. Workspace-only `chflags -R nohidden .venv` restored plain uv
imports; no global configuration or PYTHONPATH workaround was used for sign-off.
Final executed counts and overall integration evidence belong in REPORT.md.

Live evaluation was not executed: OPENAI_API_KEY, OPENAI_MODEL, OPENAI_BASE_URL,
MARKET_AGENT_MODE and BLUECREST_ENABLE_LIVE_EVAL were all absent (only presence was
inspected, no secret was printed). After separately configuring an approved key,
model and bounded opt-in, use the existing production/MCP live entry point:

```sh
BLUECREST_ENABLE_LIVE_EVAL=1 uv run python -m market_explorer.evaluation \
  --category live_agent --allow-live --model APPROVED_MODEL \
  --repetitions 1 --max-requests 3 --output .local/live-reports
```

No new model resource, live API request, model quality score or billed cost is
claimed. The fixed fixture's successful run would cover that case only.

## Proposed judge and enterprise adapters

No new SDK calls were implemented or executed by the lifecycle documentation update.
The [implementation brief](AGENT_LIFECYCLE_REQUEST.md) asks for a separate typed
judge adapter using the existing pinned SDK, common timeouts and usage accounting.
`SDKProvider.propose()` currently parses tool proposals/final decisions; judge grades
need their own validated return contract. Controlled transport tests must exercise
the real client, not replace the entire SDK with an unrelated fake.

Do not switch to the Agents SDK merely to implement memory, grading or a headless
entry point. Keep scripted transport tests separate from live model results and
calibration. No endpoint selection, cloud deployment, or SDK import establishes an
authenticated Foundry integration. Any enterprise provider/identity adapter must
have its own explicit configuration and verification in the
[production roadmap](PRODUCTION_ROADMAP.md).
