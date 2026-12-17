#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
for tool in docker kind kubectl helm; do command -v "$tool" >/dev/null; done
CLUSTER=bluecrest-demo
CONTEXT=kind-bluecrest-demo
TAG="local-$(date -u +%Y%m%d%H%M%S)"
if ! kind get clusters | grep -qx "$CLUSTER"; then
  kind create cluster --name "$CLUSTER" --config infra/kind/cluster.yaml --wait 120s
fi
docker build -t "bluecrest-market-explorer:$TAG" .
kind load docker-image "bluecrest-market-explorer:$TAG" --name "$CLUSTER"
helm upgrade --install market-explorer infra/helm/market-explorer --kube-context "$CONTEXT" --namespace bluecrest --create-namespace --set "image.tag=$TAG" --wait --timeout 180s
kubectl --context "$CONTEXT" -n bluecrest rollout status deployment/market-explorer --timeout=120s || {
 kubectl --context "$CONTEXT" -n bluecrest get pods
 kubectl --context "$CONTEXT" -n bluecrest get events --sort-by=.lastTimestamp
 exit 1
}
bash scripts/verify-local.sh
