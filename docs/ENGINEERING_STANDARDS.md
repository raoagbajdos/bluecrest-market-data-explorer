# Engineering checks and their limits

Use Python 3.12 and `uv sync --locked`. `pyproject.toml` is the source of truth for
Ruff formatting/lint rules, mypy and pytest; the lockfile pins their resolved versions.
Ruff's E4/E7/E9/F rules check errors and its I rules check import ordering. There is
one formatter and one selected type checker. mypy checks typed core models and
untyped function bodies, but `ignore_missing_imports` and `follow_imports=skip`
limit third-party analysis; this is not strict typing of the whole dependency graph.

Run non-mutating checks before committing:

```sh
uv run ruff check .
uv run ruff format --check .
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

Explicit local formatting is `uv run ruff format .`. To sort imports, first review
`uv run ruff check --select I --diff .`; apply `--select I --fix` only deliberately
and inspect the resulting diff. No unsafe fixes or fixes on save are enabled.
`.editorconfig` sets LF, UTF-8, final newline, two-space YAML/four-space Python.
VS Code uses the workspace virtualenv and Ruff formatter; automatic formatting and
code actions are off. Pylance checking is off to avoid a second competing checker;
run mypy explicitly. Extension recommendations do not install extensions for you.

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
execute embedded workflow scripts. No remote Actions run is claimed.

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
The app profile is now a mandatory ephemeral kind CI job; full monitoring/desks
remain a separate manual integration workflow. Both use the explicitly named
`kind-bluecrest-demo` context. Missing Docker is a blocker, not a passing gate.

See [architecture audit](ARCHITECTURE_AUDIT.md), [decisions](decisions/README.md),
[REPORT](../REPORT.md) and [evaluation strategy](EVALUATION_STRATEGY.md).

The platform script additionally renders reviewer-full (28 resources) and Azure-app
(4 resources) overlays; both reuse the chart. Calico and the external monitoring
CRD catalogue still require live installation checks beyond these application schemas.
