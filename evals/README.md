# Repository-owned evaluation contracts

The versioned `cases/v1.json` catalogue references executable pytest contracts.
Questions describe the contract; this runner does not pretend they were submitted
to a live model. Each contract executes production functions or loops rather than
a second evaluator orchestration implementation. Expectations remain in tests;
case metadata identifies fixtures, scope, capabilities and independent outcomes.
`required-v1.json` independently requires all stable IDs, rejecting missing/duplicate
catalogue cases. Multiple valid tool paths may satisfy an outcome.

```sh
uv run python -m market_explorer.evaluation --category deterministic --output .local/evals/reports
uv run python -m market_explorer.evaluation --category integration --output .local/evals/reports
uv run python -m market_explorer.evaluation --category scripted_agent --output .local/evals/reports
uv run python -m market_explorer.evaluation_gate --reports .local/evals/reports --commit "$(git rev-parse HEAD)"
```

Each category emits JSON, Markdown and JUnit. Process errors, empty collection,
skips, failures, missing coverage/reports or invalid schemas fail required gates.
Usage is unavailable for offline contracts; no billed tokens or zero cost is
invented. Full pytest remains mandatory because the catalogue is a representative
set, not a substitute for all regression checks. Live models, development
benchmarks and optional judges are separate categories, never inferred from these
results. Development benchmark metadata is explicitly unexecuted. Historical
example reports must not be treated as evidence for a different commit.

Per-case sanitized JUnit is persisted under `evidence/` beside category reports.
It contains contract name, duration and status only; raw exceptions, stdout, SDK
payloads and unrestricted logs are omitted. A failing process retains its actual
exit code and links the saved sanitized evidence. Rerun its named pytest node for
local debugging. Reports mark executable source/case/fixture changes as dirty;
required gates reject dirty or unavailable provenance. Configuration identity hashes
the versioned cases, SDK, prompt/tool contracts and selected execution configuration.
Source identity is checked before and after the run; output/report files do not
make their own evidence dirty.
