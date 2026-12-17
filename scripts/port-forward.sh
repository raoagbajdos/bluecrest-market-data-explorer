#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
  app) namespace=bluecrest; service=market-explorer; ports=8501:8501 ;;
  gateway) namespace=bluecrest; service=ops-gateway; ports=8080:8080 ;;
  prometheus) namespace=monitoring; service=bluecrest-monitoring-kube-prometheus-prometheus; ports=9090:9090 ;;
  grafana) namespace=monitoring; service=bluecrest-monitoring-grafana; ports=3000:80 ;;
  alertmanager) namespace=monitoring; service=bluecrest-monitoring-kube-prometheus-alertmanager; ports=9093:9093 ;;
  *) echo 'Usage: port-forward.sh app|gateway|prometheus|grafana|alertmanager' >&2; exit 2 ;;
esac
exec kubectl --context kind-bluecrest-demo -n "$namespace" port-forward --address 127.0.0.1 "service/$service" "$ports"
