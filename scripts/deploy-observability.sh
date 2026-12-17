#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
K=(kubectl --context kind-bluecrest-demo)
for tool in docker kind kubectl helm openssl; do command -v "$tool" >/dev/null || { echo "Required tool missing: $tool" >&2; exit 127; }; done
docker info >/dev/null
trap 'kubectl --context kind-bluecrest-demo get pods,events -A >&2 || true' ERR
# The basic profile creates only the named local cluster.
bash scripts/deploy-local.sh
umask 077
mkdir -p .local
[[ -s .local/ops-token ]] || openssl rand -hex 32 | tr -d '\n' > .local/ops-token
[[ -s .local/grafana-password ]] || openssl rand -hex 24 | tr -d '\n' > .local/grafana-password
"${K[@]}" create namespace monitoring --dry-run=client -o yaml | "${K[@]}" apply -f -
"${K[@]}" -n bluecrest create secret generic ops-gateway-auth --from-file=token=.local/ops-token --dry-run=client -o yaml | "${K[@]}" apply -f -
"${K[@]}" -n monitoring create secret generic grafana-admin --from-literal=admin-user=admin --from-file=admin-password=.local/grafana-password --dry-run=client -o yaml | "${K[@]}" apply -f -
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
helm repo update prometheus-community
helm upgrade --install bluecrest-monitoring prometheus-community/kube-prometheus-stack --version "$(cat infra/monitoring/chart-version)" --kube-context kind-bluecrest-demo -n monitoring -f infra/monitoring/values.yaml --wait --timeout 600s
"${K[@]}" wait --for=condition=Established crd/servicemonitors.monitoring.coreos.com --timeout=90s
TAG=$("${K[@]}" -n bluecrest get deployment market-explorer -o jsonpath='{.spec.template.spec.containers[0].image}')
helm upgrade market-explorer infra/helm/market-explorer --kube-context kind-bluecrest-demo -n bluecrest --set "image.tag=${TAG##*:}" --set gateway.enabled=true --set monitoring.enabled=true --wait --timeout 180s
"${K[@]}" apply -f infra/monitoring/dashboards
"${K[@]}" apply -f infra/monitoring/rules.yaml
bash scripts/verify-observability.sh
