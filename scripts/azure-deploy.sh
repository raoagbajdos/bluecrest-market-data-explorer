#!/usr/bin/env bash
# Opt-in postprovision hook: Bicep owns Azure resources; this owns one Helm release.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${BLUECREST_ENABLE_AZURE:-}" == 1 ]] || { echo 'Set BLUECREST_ENABLE_AZURE=1 only after reviewing Azure costs and scope.' >&2; exit 2; }
[[ "$(azd version)" == *'1.41.0'* ]] || { echo 'Required azd version: 1.41.0' >&2; exit 2; }
: "${AZURE_SUBSCRIPTION_ID:?Select an approved subscription}"
: "${AZURE_RESOURCE_GROUP:?Provision outputs required}"
: "${AZURE_AKS_NAME:?Provision outputs required}"
: "${AZURE_CONTAINER_REGISTRY_NAME:?Provision outputs required}"
: "${AZURE_CONTAINER_REGISTRY_ENDPOINT:?Provision outputs required}"
owner=$(az group show --subscription "$AZURE_SUBSCRIPTION_ID" -n "$AZURE_RESOURCE_GROUP" --query tags.owner -o tsv)
[[ "$owner" == azd-bluecrest-demo ]] || { echo 'Resource group ownership does not match' >&2; exit 2; }
mkdir -p .local/azure
umask 077
kubeconfig="$PWD/.local/azure/kubeconfig"
context=bluecrest-azure-review
az aks get-credentials --subscription "$AZURE_SUBSCRIPTION_ID" -g "$AZURE_RESOURCE_GROUP" -n "$AZURE_AKS_NAME" --admin --file "$kubeconfig" --context "$context" --overwrite-existing
sha=$(git rev-parse HEAD)
# ACR remote build is chargeable and deliberately excluded from ordinary CI.
az acr build --subscription "$AZURE_SUBSCRIPTION_ID" -r "$AZURE_CONTAINER_REGISTRY_NAME" -t "market-explorer:$sha" --build-arg "APP_COMMIT_SHA=$sha" .
helm upgrade --install market-explorer infra/helm/market-explorer --kubeconfig "$kubeconfig" --kube-context "$context" --namespace bluecrest --create-namespace -f infra/azure/values.yaml --set-string "image.repository=$AZURE_CONTAINER_REGISTRY_ENDPOINT/market-explorer" --set-string "image.tag=$sha" --wait --atomic --timeout 5m
kubectl --kubeconfig "$kubeconfig" --context "$context" -n bluecrest rollout status deployment/market-explorer --timeout=180s
echo "Use: kubectl --kubeconfig $kubeconfig --context $context -n bluecrest port-forward --address 127.0.0.1 service/market-explorer 18501:8501"
