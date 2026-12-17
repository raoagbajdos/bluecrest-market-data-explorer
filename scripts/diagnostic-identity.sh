#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
export KUBECONFIG="$PWD/.local/demo/kubeconfig"
umask 077
mkdir -p .local
uv run python scripts/demo.py assert-owned
K=(kubectl --context kind-bluecrest-demo)
"${K[@]}" apply -f infra/rbac/diagnostics.yaml
# Construct a separate kubeconfig: never copy the administrator user credentials.
"${K[@]}" config view --raw --minify -o json | python -c 'import json,sys; d=json.load(sys.stdin); d["users"]=[]; d["contexts"][0]["context"]["user"]="diagnostics"; d["contexts"][0]["context"]["namespace"]="bluecrest"; json.dump(d,sys.stdout)' > .local/diagnostics.kubeconfig
TOKEN=$("${K[@]}" -n bluecrest create token market-diagnostics --duration=1h)
kubectl --kubeconfig .local/diagnostics.kubeconfig config set-credentials diagnostics --token="$TOKEN" >/dev/null
unset TOKEN
D=(kubectl --kubeconfig .local/diagnostics.kubeconfig --context kind-bluecrest-demo -n bluecrest)
[[ $("${D[@]}" auth can-i get deployments/market-explorer) == yes ]]
for operation in 'get secrets' 'create pods/exec' 'delete pods'; do
 read -r verb resource <<< "$operation"
 if "${D[@]}" auth can-i "$verb" "$resource"; then exit 1; fi
done
"${D[@]}" get deployment market-explorer
