#!/usr/bin/env bash
# Deliberately changes only the isolated demo release. Requires a known-good install.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo -n bluecrest)
H=(helm --kube-context kind-bluecrest-demo -n bluecrest)
REVISION=$("${H[@]}" history market-explorer -o json | python3 -c 'import json,sys; print([r["revision"] for r in json.load(sys.stdin) if r["status"]=="deployed"][-1])')
# Rollback runs on failure too, since this exercise must never leave the broken tag selected.
restore() { "${H[@]}" rollback market-explorer "$REVISION" --wait --timeout 180s; }
trap restore EXIT
POD=$("${K[@]}" get pod -l app=market-explorer -o jsonpath='{.items[0].metadata.name}')
UID_BEFORE=$("${K[@]}" get pod "$POD" -o jsonpath='{.metadata.uid}')
"${K[@]}" delete pod "$POD" --wait=true --timeout=60s
"${K[@]}" rollout status deployment/market-explorer --timeout=120s
UID_AFTER=$("${K[@]}" get pod -l app=market-explorer -o jsonpath='{.items[0].metadata.uid}')
[[ "$UID_BEFORE" != "$UID_AFTER" ]]
"${H[@]}" upgrade market-explorer infra/helm/market-explorer --reuse-values --set image.tag=intentionally-missing
if "${K[@]}" rollout status deployment/market-explorer --timeout=60s; then
 echo 'Unexpected successful broken rollout' >&2
 exit 1
fi
"${K[@]}" get events --sort-by=.lastTimestamp
"${K[@]}" describe deployment market-explorer
restore
trap - EXIT
# The real built image must reject invalid data before opening its dashboard port.
IMAGE=$("${K[@]}" get deployment market-explorer -o jsonpath='{.spec.template.spec.containers[0].image}')
"${K[@]}" run invalid-startup --image="$IMAGE" --image-pull-policy=Never --restart=Never --env=MARKET_DATA_PATH=/tmp/absent.csv --command -- python -m market_explorer.startup --serve
trap '"${K[@]}" delete pod invalid-startup --ignore-not-found' EXIT
"${K[@]}" wait --for=jsonpath='{.status.phase}'=Failed pod/invalid-startup --timeout=90s
"${K[@]}" logs invalid-startup
[[ $("${K[@]}" get pod invalid-startup -o jsonpath='{.status.containerStatuses[0].state.terminated.exitCode}') != 0 ]]
