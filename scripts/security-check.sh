#!/usr/bin/env bash
# Read-only source/dependency checks. No automatic fixes, image builds or cloud.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
mkdir -p .local/security
[[ "$(gitleaks version)" == 8.30.1 ]] || { echo 'Install gitleaks8.30.1 in .local/bin or PATH' >&2; exit 2; }
# Full history requires fetch-depth0 in CI. Redaction also applies to diagnostics.
gitleaks git --redact --report-format json --report-path .local/security/secrets.json --log-opts=--all .
# uv exports the actual lock, including development tools and platform markers.
# Audit performs advisory lookups; it never interprets a report as an auto-fix plan.
uv export --locked --no-emit-project --no-hashes --format requirements-txt --output-file .local/security/requirements.txt > /dev/null
uvx pip-audit==2.10.1 --disable-pip --no-deps --timeout 30 -r .local/security/requirements.txt --format json --output .local/security/dependencies.json
