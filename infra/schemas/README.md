# Monitoring resource schema

`servicemonitor_v1.json` is the unmodified v1 OpenAPI schema extracted from
Prometheus Operator 0.95.2 ServiceMonitor CRD, distributed with the repository-pinned
kube-prometheus-stack chart 96.5.0 (Apache-2.0 upstream).
Source: https://github.com/prometheus-operator/prometheus-operator/blob/v0.95.2/example/prometheus-operator-crd/monitoring.coreos.com_servicemonitors.yaml

Source CRD SHA-256: `355fa811104a0b0b0366814b7d2df952a10a47549dd16989f245f4de20a3f649`.
The schema validates ServiceMonitor structure; it cannot establish target discovery
or sample arrival. Other monitoring chart CRDs are not covered by this local
application-profile validation command.
