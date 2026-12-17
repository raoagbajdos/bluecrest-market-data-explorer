#!/usr/bin/env bash
# Render the maintained sources, not a second architecture model.
set -euo pipefail
cd "$(dirname "$0")/../.."
options=()
if [[ -n "${MERMAID_PUPPETEER_CONFIG:-}" ]]; then
  options=(-p "$MERMAID_PUPPETEER_CONFIG")
fi
for source in docs/diagrams/*.mmd; do
  npx --yes @mermaid-js/mermaid-cli@12.2.0 "${options[@]}" -i "$source" -o "${source%.mmd}.svg"
done
