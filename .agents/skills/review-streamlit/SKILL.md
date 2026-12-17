---
name: review-streamlit
description: Review this prototype's Streamlit navigation, public branding, market controls and operational failure states with AppTest and an isolated local browser.
---

Read `docs/BRANDING.md` and `scripts/browser-smoke.py`. The logo must remain the
local public original at sensible raster size; central theme and chart tokens own
colours. Use the navigation pages, including Quality & Evals, at desktop and narrow widths. Check units,
empty selections, no-observation windows, unavailable monitoring and error visibility.

Run `uv run pytest tests/test_app.py tests/test_branding.py`. Start a local server
with explicitly scripted agent modes and run the pinned Playwright smoke test;
capture actual screenshots with its `--screenshots` option. Optional exploratory
MCP comes from `mcp.playwright.json`, with an isolated profile. No live model request
is needed for UI verification. Preserve explicit-submit-only agent execution.

Record the exact command, actual pass/failure and screenshot paths in REPORT.md.
An HTML shell or health response alone does not prove charts rendered. A browser
exploration does not replace the deterministic CI script.

For governed lifecycle changes also run `uv run pytest tests/test_quality.py`.
Inspect the packaged release identifiers, full digests, current/historical report
status and optional experiment metadata in Quality & Evals. A simulated comparison
must say simulated; missing live/judge evidence must say not run. After an
investigation, check the release and advisory-memory snapshot separately from
current observed facts. Merely displaying a manifest is not release acceptance.
