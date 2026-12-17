# 003: Separate read-only gateway and local kind verification

Status: accepted and implemented. Controlled service checks and static configuration
have evidence; live kind rollout, target discovery and effective isolation remain
unverified until the named demo environment is actually exercised.

Context: diagnostics require Kubernetes/Prometheus reads, while the dashboard should
remain useful without that stack. No paid cloud cluster or company context is needed.

Alternatives: UI Kubernetes credentials enlarge the exposed identity surface;
broad kubectl/PromQL tools allow permission expansion; recorded fallback can obscure
an actual monitoring failure; production infrastructure exceeds assignment scope.

Decision: kind bluecrest-demo and Helm; separate authenticated operations gateway
holds restricted namespaced Kubernetes identity. UI and operations MCP use HTTP.
Named queries, approved workloads and owner UIDs constrain resource access. Agents
investigate read-only; operator scripts perform incident/recovery actions.

Benefits: shared access policy, independent Markets availability and clear unavailable
states. Monitoring instruments real operations with finite labels. Offline categories
and optional bounded live evaluation have separate reports and failure gates.

Costs/failures: local bearer authentication is not tenant isolation. RBAC does not
restrict Prometheus HTTP; query construction must enforce scope separately. Default
kind NetworkPolicy enforcement is unverified. Monitoring storage is ephemeral.
Observation timestamps differ from retrieval/report times. Static Helm/schema checks
cannot establish effective identity, actual scrape targets or rollout recovery.

Evidence: src/market_explorer/{ops_client,ops_gateway,ops_service,ops_mcp,metrics}.py;
infra/helm/market-explorer, infra/monitoring, scripts/deploy-local.sh and
scripts/verify-observability.sh; tests/test_ops.py and tests/test_metrics.py.
Offline/live separation: evaluation*.py, live_evaluation.py and workflows.
Executed results/blockers: ../../REPORT.md; operational procedure: ../RUNBOOK.md.

Revisit for multi-user deployment, durable monitoring, enterprise authentication,
private networking or a concrete production environment with enforceable policies.
