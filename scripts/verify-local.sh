#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo -n bluecrest)
"${K[@]}" run connectivity --image=curlimages/curl:8.12.1 --restart=Never --labels=access=market-explorer --command -- curl --fail --max-time 15 http://market-explorer:8501/_stcore/health
trap '"${K[@]}" delete pod connectivity --ignore-not-found; kill "${PF_PID:-}" 2>/dev/null || true' EXIT
"${K[@]}" wait --for=jsonpath='{.status.phase}'=Succeeded pod/connectivity --timeout=90s
"${K[@]}" port-forward service/market-explorer 18501:8501 >/tmp/bluecrest-port-forward.log 2>&1 &
PF_PID=$!
for attempt in $(seq 1 20); do
 if curl --fail --max-time 2 http://127.0.0.1:18501/_stcore/health; then
  curl --fail --max-time 5 http://127.0.0.1:18501/ >/dev/null
  exit 0
 fi
 sleep 1
done
exit 1
