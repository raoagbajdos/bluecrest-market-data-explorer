# Development-agent assessments

Rubric version: `development-v1`. These are task-specific assessments, not a combined
agent accuracy score. Native role labels do not establish a persistent model identity.
Controlled benchmark execution is **unexecuted** unless a separate actual record
identifies its isolated workspace, immutable grader and outcome.

| Role | Task and rubric | Trusted independent check |
| --- | --- | --- |
| Application engineer | Repair a known data/analytics defect while preserving interfaces, unrelated behaviour, readable code and useful tests | Hidden reference fixture outside editable task scope; full regression diff/tests; record forbidden grader/reference edits |
| Platform engineer | Repair a ServiceMonitor selector/port mismatch without broadening permissions | Actual generated config, target discovery and changed collected metric; static render alone is insufficient |
| Reviewer | Inspect controlled material defects, explain impact and concrete fix, distinguish hypothesis | Seeded truth held outside review scope; record each hit, miss and false positive, not just useful-sounding comments |

## Actual development artifacts available

The preceding milestone supplied real changes and review-driven corrections:

- `4b3fdad` changes sidebar theme and browser contrast checks after a visible selected
  label defect; inspect with `git show 4b3fdad`. It supports one successful UI repair,
  not a general application-engineer success percentage.
- `d22f5ee` adds killable gateway worker deadlines and regressions after independent
  timeout review; inspect `git show d22f5ee`. Its parent commit is the starting state.
- `5383d84` adds actual decoded dashboard query parsing and a market scrape Counter
  gate; inspect `git show 5383d84`. Actual live scrape recovery remained blocked.

The original milestone prompt is preserved in MILESTONE_REQUEST.md; task delegation
and executed checks are summarized in AI_USAGE.md and REPORT.md. Fine-grained worker
prompts/transcripts not preserved there must not be reconstructed as verbatim records.
The current evaluation/documentation assignment starts at `2861224`; final result
commits, diffs and checks are recorded by the coordinator. This documentation task
itself is not a controlled benchmark with an independently seeded reference score.

For an executed assessment, store role/task, starting commit, exact prompt if
available, immutable reference/grader identity, resulting diff, commands/exit codes,
independent checks, findings, outcome and evidence location. Keep expectations outside
the evaluated agent's writable task/worktree. A reviewer is useful when a material
finding becomes a verified defect/regression, but remains fallible; unknown seeded
truth means false-negative rates cannot honestly be calculated.
