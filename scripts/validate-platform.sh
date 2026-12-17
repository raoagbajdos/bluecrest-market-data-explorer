#!/usr/bin/env bash
# Static application-profile validation only: no API contact or deployment.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$PWD/.local/bin:$PATH"
for tool in helm kubeconform; do command -v "$tool" >/dev/null; done
helm version --short
kubeconform -v
output=.local/platform-validation
mkdir -p "$output"
chart=infra/helm/market-explorer
for gateway in false true; do
  for monitoring in false true; do
    for policy in false true; do
      name="gateway-$gateway-monitoring-$monitoring-policy-$policy"
      flags=(--set "gateway.enabled=$gateway" --set "monitoring.enabled=$monitoring" --set "networkPolicy.enabled=$policy")
      helm lint "$chart" "${flags[@]}"
      helm template market-explorer "$chart" -n bluecrest "${flags[@]}" --api-versions monitoring.coreos.com/v1/ServiceMonitor > "$output/$name.yaml"
      kubeconform -strict -summary -kubernetes-version 1.35.0 -schema-location default -schema-location 'infra/schemas/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' "$output/$name.yaml"
    done
  done
done
# Invalid values must fail before rendering resources.
if helm template invalid "$chart" --set replicas=0 > "$output/invalid.yaml" 2> "$output/invalid.log"; then
  echo 'Invalid replica count unexpectedly accepted' >&2
  exit 1
fi
if helm template missing-crd "$chart" --set monitoring.enabled=true > "$output/missing-crd.yaml" 2> "$output/missing-crd.log"; then
  echo 'Monitoring without CRDs unexpectedly accepted' >&2
  exit 1
fi
echo 'PASS: eight application profiles; invalid values and missing CRDs rejected'

# Reviewer full and optional Azure overlays share the same application chart.
helm lint "$chart" -f "$chart/values-desks.yaml" --set gateway.enabled=true --set monitoring.enabled=true --set networkPolicy.enabled=true
helm template market-explorer "$chart" -n bluecrest -f "$chart/values-desks.yaml" --set gateway.enabled=true --set monitoring.enabled=true --set networkPolicy.enabled=true --api-versions monitoring.coreos.com/v1/ServiceMonitor > "$output/reviewer-full.yaml"
kubeconform -strict -summary -kubernetes-version 1.35.0 -schema-location default -schema-location 'infra/schemas/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' "$output/reviewer-full.yaml"
helm lint "$chart" -f infra/azure/values.yaml
helm template market-explorer "$chart" -n bluecrest -f infra/azure/values.yaml --api-versions monitoring.coreos.com/v1/ServiceMonitor > "$output/azure-app.yaml"
kubeconform -strict -summary -kubernetes-version 1.35.0 -schema-location default -schema-location 'infra/schemas/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json' "$output/azure-app.yaml"

# Explicit finite worker profile: do not infer enforcement from a YAML object.
helm lint "$chart" --set investigation.enabled=true --set gateway.enabled=true --set networkPolicy.enabled=true
helm template market-explorer "$chart" -n bluecrest --set investigation.enabled=true --set gateway.enabled=true --set networkPolicy.enabled=true > "$output/investigation-worker.yaml"
kubeconform -strict -summary -kubernetes-version 1.35.0 "$output/investigation-worker.yaml"
if helm template invalid-worker "$chart" --set investigation.enabled=true > "$output/invalid-worker.yaml" 2> "$output/invalid-worker.log"; then
  echo 'Worker without scoped gateway/policy unexpectedly accepted' >&2
  exit 1
fi
if helm template invalid-worker "$chart" --set investigation.enabled=true --set gateway.enabled=true --set networkPolicy.enabled=true --set investigation.activeDeadlineSeconds=0 > "$output/invalid-worker.yaml" 2> "$output/invalid-worker.log"; then
  echo 'Unbounded/invalid worker deadline unexpectedly accepted' >&2
  exit 1
fi
echo 'PASS: worker profile renders strictly; missing dependencies and invalid deadline rejected'

if helm template invalid-worker-policy "$chart" --set investigation.enabled=true --set gateway.enabled=true > "$output/invalid-worker-policy.yaml" 2> "$output/invalid-worker-policy.log"; then
  echo 'Worker without network policy unexpectedly accepted' >&2
  exit 1
fi
