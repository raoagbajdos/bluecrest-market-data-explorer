# Engineering checks and their limits

Use Python 3.12 and `uv sync --locked`. `pyproject.toml` is the source of truth for
Black formatting, Ruff lint rules, mypy and pytest; the lockfile pins their resolved
versions. Black **26.12.0** is the only Python formatter, with a 100-character line
length, Python 3.12 target and an exact required-version check. Ruff's E4/E7/E9/F
rules check errors and its I rules check import ordering. mypy checks typed core models and
untyped function bodies, but `ignore_missing_imports` and `follow_imports=skip`
limit third-party analysis; this is not strict typing of the whole dependency graph.

Run non-mutating checks before committing:

```sh
uv run --locked ruff check .
uv run --locked black --check .
uv run mypy src
uv run pytest
uv run python -m market_explorer.startup
uv run yamllint --strict .yamllint .github infra azure.yaml
.local/bin/actionlint -shellcheck= -pyflakes=
bash -n scripts/*.sh
PATH="$PWD/.local/bin:$PATH" bash scripts/validate-platform.sh
.local/bin/promtool check rules infra/monitoring/alerts.json
.local/bin/promtool test rules infra/monitoring/rules.test.yaml
uv run python infra/monitoring/verify-static.py
```

Explicit local formatting is `uv run --locked black .` or `make format`.
`make format-check` performs the non-mutating Black check; `make lint` runs Ruff
and ordinary YAML checks. Black retains its default AST safety check: do not add
`--fast` simply to bypass a formatting problem. To sort imports, first review
`uv run ruff check --select I --diff .`; apply `--select I --fix` only deliberately
and inspect the resulting diff. No unsafe fixes or fixes on save are enabled.
`.editorconfig` sets LF, UTF-8, final newline, two-space YAML/four-space Python and
tab-indented Make recipes. VS Code selects Microsoft's Black extension and the
workspace's `.venv/bin/black`, so the editor uses the same locked executable rather
than silently selecting its bundled formatter. Automatic formatting and code actions
remain off: formatting an implementation module changes its release hash and needs
an explicit reviewed release update. Format first, prepare the new release, then run
the release/packaging checks; the process is explained in
[AGENT_RELEASES.md](AGENT_RELEASES.md). Pylance checking is off to avoid a second
competing checker; run mypy explicitly. Extension recommendations do not install
extensions for you. The checked-in interpreter/tool paths target the documented
macOS/Linux environment; Windows users need the corresponding `.venv/Scripts` paths.

The formatter configuration follows [Black's official configuration reference](https://black.readthedocs.io/en/stable/usage_and_configuration/the_basics.html)
and [Microsoft's extension settings](https://github.com/microsoft/vscode-black-formatter#settings).
The additional Black exclusions cover generated `.local` evidence and local
`.review` scratch only; authored Python under src, tests, scripts, infra and evals
still participates in the repository check.

## YAML, workflows and Helm are separate targets

Pinned yamllint 1.38.0 checks ordinary tracked YAML under `.github` and `infra` plus
its own config: syntax, duplicate keys, consistent indentation and whitespace.
Document markers are optional; long shell commands, action SHAs and compact mappings
are not wrapped automatically. `truthy.check-keys=false` accommodates Actions `on`;
boolean values remain checked. Raw Helm Go templates are excluded because they are
not YAML before rendering. JSON rules/dashboards are parsed by the monitoring verifier.

Pinned actionlint 1.7.12 checks workflow expressions, jobs, needs, step fields and
Actions-specific contracts. CI verifies the Linux release archive SHA-256 before
execution. Local use can install the corresponding archive from the
[official release](https://github.com/rhysd/actionlint/releases/tag/v1.7.12).
ShellCheck/Pyflakes subprocesses are deliberately disabled in both local and CI
commands: actionlint is workflow validation, Ruff checks Python files and `bash -n`
checks shell script syntax. This does not establish full shell lint coverage or
execute embedded workflow scripts. Actual Actions execution is recorded with its
source revision in REPORT.md; listing a command here is not execution evidence.

The supported application Helm is **3.19.0**; kubeconform **0.7.0** checks Kubernetes
**1.35.0** resources. The chart JSON values schema rejects bad types, out-of-range
counts and unknown keys. The platform script lints/renders all eight combinations
of gateway, monitoring and NetworkPolicy, with supplied ServiceMonitor API presence.
Every rendered resource must have a schema: no `ignore-missing-schemas` flag is used.
The vendored ServiceMonitor schema and its upstream provenance are under
[infra/schemas](../infra/schemas/README.md). Negative controls reject invalid replicas
and monitoring without the required CRD API.

The external pinned kube-prometheus-stack chart is separately rendered and its
rules/dashboards/selectors checked. Its entire CRD catalogue is not schema-validated
by the application-profile command. Rendering and matching selectors do not prove
installation, target discovery, metric arrival, effective RBAC or CNI enforcement.
The app profile is a mandatory ephemeral kind CI job. The separate full monitoring,
desk-isolation and investigation-Job workflow runs for relevant runtime,
infrastructure, script, test, image, dependency and workflow changes in pull
requests targeting main and pushes to main. It also retains manual dispatch for
an explicit review; documentation-only edits do not trigger it automatically.
Both use the explicitly named `kind-bluecrest-demo` context. Missing Docker is a
blocker, not a passing gate. A successful app-only run does not establish success
for the full workflow; check both results when the full path is required.

See [architecture audit](ARCHITECTURE_AUDIT.md), [decisions](decisions/README.md),
[REPORT](../REPORT.md) and [evaluation strategy](EVALUATION_STRATEGY.md).

The platform script additionally renders reviewer-full (28 resources) and Azure-app
(4 resources) overlays; both reuse the chart. Calico and the external monitoring
CRD catalogue still require live installation checks beyond these application schemas.
