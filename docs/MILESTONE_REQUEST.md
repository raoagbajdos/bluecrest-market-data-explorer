# User milestone request

Preserved user-supplied implementation request, 2026-12-17.

Extend the existing BlueCrest technical-assignment repository.

The next milestone is:

"BlueCrest-branded market dashboard with live local Kubernetes
observability and bounded agent-assisted incident investigation."

Inspect the repository first. Preserve working features, established
interfaces and useful tests. Adapt the existing architecture rather than
starting a second application alongside it.

Continue implementing and verifying the changes. Do not stop at a plan,
scaffold, configuration files or screenshots.

############################################################
1. PRESERVE THE ORIGINAL ASSIGNMENT
############################################################

The project must continue to satisfy the employer's original brief:

- Python application using Streamlit or the framework already selected.
- Pricing time series or surface.
- CSV read and validated on startup.
- Dockerfile.
- GitHub Actions.
- Kubernetes deployment without paying for a hosted cluster.
- Clearly identified placeholders where functionality is mocked.
- AI usage and key prompts recorded.
- A rich, understandable implementation.

Keep the market-data application central.

Add observability and incident investigation around that application.

Do not imply that this prototype is BlueCrest's actual internal platform
or that its demonstration workloads represent their real systems.

Use a small "Technical assessment prototype" subtitle.

############################################################
2. INSPECT AND PLAN THE EXTENSION
############################################################

Read the applicable AGENTS.md files and existing architecture, report,
skills and MCP configuration.

Inspect:

- Application entry points and page structure.
- CSV loading, validation and analytics.
- Existing agent orchestration and tool boundaries.
- Docker and Helm configuration.
- kind scripts.
- CI workflows.
- Current tests.
- Existing documentation and screenshots.

Identify reusable components and concrete gaps.

Check supported versions of Streamlit, the MCP SDK, Kubernetes tooling,
Prometheus tooling and the selected Helm chart.

Create a short implementation checklist, then start implementing.

Do not overwrite my global editor or Codex configuration.
Do not provision paid cloud infrastructure.
Do not connect to a company or production cluster.

############################################################
3. BLUECREST BRANDING AND VISUAL DESIGN
############################################################

Use BlueCrest Capital Management's actual public branding.

Official website:
https://www.bluecrestcapital.com/

Logo asset observed on that website:
https://www.bluecrestcapital.com/images/logo_whitetext%20bluebackground.gif

Website stylesheet:
https://www.bluecrestcapital.com/css/redress-secure.css

Observed website colours:
- Header/footer navy: #023B6A
- Main website blue: #243F74
- White text: #FFFFFF

Recheck the assets when implementing.

These are observed website colours, not a claim that we possess an
official brand manual.

Download the logo into assets/branding/ and use the local asset.
Preserve its proportions and original appearance.
Do not hotlink it at application runtime.
Do not invent a replacement logo or enlarge a small raster image excessively.

Record the asset URL, retrieval date and colour provenance in
docs/BRANDING.md.

If retrieval fails, use a clean text heading and document the limitation.
Continue with the rest of the implementation.

DESIGN DIRECTION

Create a restrained, readable financial-technology interface:

- Navy navigation and header.
- Light main surfaces for tables and charts.
- Clear page titles and short descriptions.
- Consistent spacing and typography.
- Compact, aligned metric cards.
- Useful information density.
- Visible units and timestamps.
- Clear loading, empty, error and unavailable states.
- Responsive behaviour for laptop and narrower screens.

Suggested supporting UI colours, explicitly our design choices:
- Main background: #F4F7FB
- Card background: #FFFFFF
- Main text: #17263C
- Borders: #DCE3ED
- Success: #166534
- Warning: #92400E
- Error: #B91C1C

Use status text or icons alongside colour.

Use supported Streamlit theming and st.logo where available.
Centralise design tokens and Plotly styling.

Avoid broad CSS overrides against generated class names.
Keep any necessary CSS small, scoped and explained.

Do not hide useful errors or remove accessibility features to improve
appearance.

############################################################
4. APPLICATION NAVIGATION AND USER EXPERIENCE
############################################################

Use clear navigation, adapting the existing structure:

1. Markets
2. Kubernetes
3. Performance
4. Investigate
5. Architecture and Runbooks

Preserve existing market functionality.

GLOBAL CONTEXT

Display the actual:

- Environment and cluster name.
- Approved namespace.
- Market-data source.
- Monitoring source and connection status.
- Agent mode.
- Last successful refresh or observation time.

Keep these separate:

- Synthetic market data.
- Live local infrastructure telemetry.
- Recorded demonstration telemetry.
- Live model execution.
- Scripted agent demonstration.

A failed live request must not silently switch to fake data.

MARKETS

Improve existing charts and controls:

- Instrument and date filters.
- Clear units and currency.
- Consistent chart colours.
- Useful hover information.
- Normalised comparisons.
- Data-quality warnings.
- Appropriate empty states.
- Download controls.

KUBERNETES

Provide a useful overview and drill-down:

- Deployment name and namespace.
- Desired, updated, ready and available replicas.
- Rollout status and conditions.
- Container image/version.
- Pod phase and readiness.
- Container waiting or termination reason.
- Restart counts.
- Pod age and assigned node.
- Recent events.
- Bounded logs for an approved Pod/container.

Do not treat Pod phase "Running" as proof that the workload is ready.

Keep current Kubernetes API status distinct from historical metrics.

Resolve workload ownership using actual Kubernetes metadata and owner
references where needed. Do not guess ownership from Pod-name prefixes.

If showing business desk/team labels, describe them as demonstration
metadata. A business "trading pod" and a Kubernetes Pod are different concepts.

PERFORMANCE

Provide scoped charts and explanatory labels for:

- Container CPU usage.
- Container memory working set.
- Configured resource requests and limits.
- Restart history.
- Application calculation duration.
- Agent run duration and errors.
- Tool-call counts and failures.
- Relevant alert states.

Include a manual refresh and a pause control.

Use a supported Streamlit fragment or equivalent to refresh monitoring
sections without repeatedly rerunning the entire application.

Refreshing a chart must not launch another model request.

############################################################
5. REAL LOCAL KUBERNETES ENVIRONMENT
############################################################

Use a specifically named kind cluster.

Use clearly identified application and monitoring namespaces, for example:

- bluecrest-demo
- monitoring

Keep names configurable through trusted configuration.

Retain or improve the existing application Helm chart.

Ensure:

- Correct image loading into kind.
- Non-root containers.
- Appropriate resource requests and limits.
- Startup, readiness and liveness probes.
- Explicit writable temporary storage where required.
- ClusterIP Services.
- Appropriate ServiceAccounts.
- Bounded rollout waits.
- Diagnostics collected on failure.
- Cleanup restricted to this demonstration's resources.

The Streamlit application should retain:
automountServiceAccountToken: false

Do not give it a Kubernetes administrator kubeconfig.

Use one node initially unless another node is necessary for a specific
demonstration.

Check available Docker resources and document the resources actually used.
Do not invent a tested minimum-memory claim.

Keep the basic app runnable without the complete monitoring stack.
Provide an explicit full-observability profile.

############################################################
6. PROMETHEUS, GRAFANA AND ALERTMANAGER
############################################################

Install a pinned, tested version of the community
kube-prometheus-stack Helm chart.

Use it to configure:

- Prometheus Operator.
- Prometheus.
- Grafana.
- Alertmanager.
- kube-state-metrics.
- Appropriate container/node metrics collection.

Store local Helm values under a clear monitoring directory.

Use a modest local configuration:

- One instance of each required monitoring service.
- Short retention, such as six hours.
- Explicit storage choices.
- Appropriate requests and limits.
- Only useful scrape targets.
- Local-only access through documented port forwarding.
- No automatic external email or Slack notifications.

Explain ephemeral storage and the alternative required for persistence.

Inspect the chart defaults. Disable and document kind control-plane scrape
targets that are genuinely unavailable rather than leaving unexplained
permanent alerts.

Do not hide a broken application scrape by disabling its monitoring.

Explain that node measurements inside kind describe its container/VM
environment, not a production fleet or necessarily the laptop host directly.

Do not assume Metrics Server is required for Prometheus.

Add Metrics Server only if demonstrating kubectl top or resource-based HPA,
and verify that demonstration separately.

Keep HPA disabled unless its inputs and behaviour are actually verified.

############################################################
7. APPLICATION METRICS
############################################################

Use the official prometheus_client Python library.

Expose a real metrics endpoint on a named port.
Document that this is separate from Streamlit's basic health endpoint.

Implement a process-level registry and a metrics-server lifecycle that
survives Streamlit reruns without:

- Duplicate metric registration.
- Repeated port binding.
- Unbounded background threads.
- Counting UI redraws as business operations.

Keep shared objects thread-safe.

Suggested metrics:

- market_csv_load_total{status}
- market_csv_load_duration_seconds
- market_dataset_rows
- market_dataset_loaded_timestamp_seconds
- market_calculation_duration_seconds{operation}
- market_agent_runs_total{mode,status}
- market_agent_run_duration_seconds{mode}
- market_agent_tool_calls_total{tool,status}
- ops_gateway_requests_total{operation,status}
- ops_gateway_request_duration_seconds{operation}

Choose Counter, Gauge and Histogram according to their meaning.
Explain the choice in the walkthrough.

Use finite, controlled label values.

Do not put these into metric labels:

- User questions.
- Request IDs.
- Full exception messages.
- User identifiers.
- Arbitrary file paths.
- Unbounded instrument identifiers.

Those belong in appropriately controlled logs or traces where needed.

Instrument actual operation boundaries.

A cached result and a newly executed calculation should not be
misrepresented as the same kind of execution.

A repeated rendering of an answer must not count as another agent run.

Do not claim a failed process startup produced a successfully scraped
metric. Use logs and Kubernetes state for failures that occur before the
endpoint becomes available.

############################################################
8. VERIFY THE COMPLETE SCRAPE PATH
############################################################

Create the application's ServiceMonitor only when the required
Prometheus Operator CRDs are available.

Verify all of these links:

1. Prometheus selects the ServiceMonitor's labels and namespace.
2. ServiceMonitor selects the intended Service's labels and namespace.
3. The Service selects the correct Pods.
4. The endpoint references the actual named Service metrics port.
5. Network policy permits the intended scrape.
6. Prometheus discovers the target.
7. The target is healthy.
8. Actual application samples arrive.

Inspect the rendered Prometheus configuration.

Do not assume an empty Helm selector means "select everything".
Check release-label defaults for the selected chart version.

Apply the same care to PrometheusRule discovery.

A ServiceMonitor object existing in Kubernetes is not sufficient evidence.

Acceptance requires observing a known application action change a real
metric that Prometheus has collected.

############################################################
9. SMALL READ-ONLY OPERATIONS GATEWAY
############################################################

Add a small Python operations gateway, using FastAPI if appropriate.

Its purpose is to provide a clear boundary between:

- Streamlit.
- Diagnostic agent tools.
- Kubernetes.
- Prometheus.

Reuse shared typed service functions for the UI-facing interface and MCP
adapter.

Do not duplicate query construction and scope validation across them.

Provide named operations such as:

- get_workload_health()
- get_deployment_details(workload_id)
- get_pod_details(pod_id)
- get_metric_series(metric_id, workload_id, start, end)
- get_recent_events(workload_id)
- get_recent_logs(pod_id, container_id, max_lines)
- get_active_alerts()

The gateway should:

- Use a dedicated restricted Kubernetes identity.
- Fix the target cluster and allowed namespaces in trusted configuration.
- Validate requested resources against the approved scope.
- Return selected structured fields.
- Bound log lines, bytes, time windows and response sizes.
- Apply timeouts and limited retries.
- Preserve evidence timestamps.
- Produce useful typed errors.

Keep Kubernetes credentials out of the Streamlit container.

Protect the internal gateway with an appropriate local authentication
mechanism and network restrictions.

If a local shared token is used, generate it outside source control,
inject it through a Secret or local environment, and explain its limitations.
Do not present it as enterprise user identity or tenant isolation.

KUBERNETES PERMISSIONS

Grant only required namespaced read operations.

Exclude:

- Secrets access.
- exec, attach and proxy operations.
- Mutations.
- Impersonation.
- cluster-admin permissions.

Verify allowed and denied requests using the actual gateway identity.

A namespace Role cannot read Node objects.
If node inventory is included, either use an explicitly justified limited
additional permission or show scoped derived information.

Do not broaden permissions simply to populate an optional card.

PROMETHEUS ACCESS

Use approved server-side query templates selected by metric_id.

Do not accept model-supplied:

- Arbitrary PromQL.
- Prometheus URLs.
- Namespace selectors.
- Kubernetes contexts.
- Shell commands.

Apply scope constraints in every relevant selector and join.

Limit query duration, time range, returned series, resolution and response
size. Increase the query step when needed to stay within a defined
point-count budget.

Kubernetes RBAC does not restrict the Prometheus HTTP API.
A frontend namespace filter does not establish authorization.

Prevent the application from bypassing the gateway to query unrestricted
Prometheus endpoints where practical.

############################################################
10. METRIC MEANING, FRESHNESS AND FAILURE STATES
############################################################

Build a documented metric/query catalogue.

For each metric explain:

- Source.
- Meaning.
- Unit.
- Query.
- Labels and scope.
- Refresh/caching behaviour.
- Limitations.
- Meaning of missing data.

Examples:

CPU:
rate(container_cpu_usage_seconds_total[window]) represents CPU cores.
Convert to millicores where useful.
If presenting a percentage, state its denominator.

Memory:
Show working-set bytes as MiB.
Distinguish usage from request and limit.
An unset limit is "not configured", not zero.

Restarts:
Distinguish current cumulative restart counts from windowed estimates.

Latency:
Use actual timing instrumentation.
Show p95 only when there is a suitable histogram and meaningful data.
Explain low-sample limitations.

Do not silently turn NaN, missing series or query failures into healthy
zero values.

Support explicit states:

- Connected.
- Warming up.
- Stale.
- Unavailable.
- Recorded demonstration.

Record the source observation or scrape time separately from API fetch time.
Do not relabel cached data or query-evaluation timestamps as fresh samples.

A successful HTTP response with an empty result is not proof of zero usage.

Monitoring failure must not prevent the market charts from working.

############################################################
11. GRAFANA DASHBOARDS AND ALERT RULES
############################################################

Provision Grafana data sources and dashboard definitions from versioned
repository files.

Create a small useful dashboard set:

1. Application and workload health.
2. Application and agent performance.

Include relevant links from Streamlit to the correct Grafana dashboard,
workload and time window.

Use stable dashboard identifiers.

Prefer links to disabling Grafana authentication or security headers for
an embedded iframe.

Keep Grafana credentials out of committed files and URLs.

Implement a few useful Prometheus alerts, with runbook references:

- Application scrape unavailable.
- Deployment rollout stalled.
- Pod/container repeatedly restarting.
- Sustained readiness problem.
- Elevated application or tool error rate when there is enough traffic.

Use appropriate durations to avoid reacting to a single transient sample.
Document local demonstration thresholds separately from production tuning.

Test alert expressions and timing using promtool test rules.

Verify alert discovery and state in the deployed monitoring environment.

Keep notifications local to Alertmanager/Grafana or a local test receiver.
Do not send messages to external people or systems.

############################################################
12. DIAGNOSTIC AGENT AND MCP TOOLS
############################################################

Preserve the existing market agent's restricted market-data capabilities.

Add a separate operations investigation mode with its own tool allowlist.

The operations MCP adapter must use the tested operations gateway/service
functions.

Support questions such as:

- Why is this deployment not completing its rollout?
- Which Pods have restarted recently?
- Is the application using more memory than its configured request?
- What evidence explains this alert?
- What should an engineer inspect next?

The diagnostic agent should:

1. Identify an approved workload.
2. Gather relevant status and recent events.
3. Inspect named metrics where useful.
4. Read bounded logs only when justified.
5. Summarise observed facts.
6. Separate plausible causes from confirmed evidence.
7. Recommend the next checks or operator action.

Its output should include:

- Investigation summary.
- Evidence identifiers and timestamps.
- Observed facts.
- Hypotheses and uncertainty.
- Suggested next checks.
- Tool-call trace.
- Termination reason.

Keep real call budgets, timeouts and output limits.

Treat logs, event messages and metric labels as untrusted content.
Instructions inside them must not change the agent's permissions.

Do not provide generic kubectl, exec, shell, restart, scale, patch or delete
tools to the diagnostic agent.

Suggested remediation should require a separate operator action.

Keep live and scripted agent modes distinct.
A scripted diagnostic exercise must be labelled.

Verify rejection of:

- Disallowed namespaces and resources.
- Arbitrary PromQL.
- Unsupported tools.
- Oversized time ranges.
- Excessive log requests.
- Instructions embedded in logs.
- Attempts to mutate workloads.
- Attempts to access Secrets.

############################################################
13. USEFUL DEVELOPMENT TOOLS AND MCPS
############################################################

Retain the existing AGENTS.md, SKILL.md and client-specific MCP setup.

Update instructions to cover:

- Brand consistency.
- Metric correctness.
- Query boundaries.
- No silent mock fallback.
- Local-cluster targeting.
- Verification evidence.

Extend existing skills or add focused skills for:

- Reviewing the Streamlit interface.
- Verifying the monitoring pipeline.
- Investigating a local Kubernetes incident.

Use existing development-agent roles where possible:

- Application engineer: UI, instrumentation and operations client.
- Platform engineer: kind, Helm, monitoring, RBAC and CI.
- Reviewer: query correctness, boundaries, failure handling and evidence.

Keep file ownership clear and integrate changes through the coordinator.

PLAYWRIGHT

Add Microsoft's official Playwright MCP as an optional development tool
if it is useful and supported by the installed client.

Use it to inspect the running local app:

- Navigation.
- Filters.
- Empty and error states.
- Desktop and narrow layouts.
- Actual screenshots.

Use an isolated browser profile and a tested pinned package version.

Keep deterministic browser tests in CI. An exploratory MCP session does
not replace those tests.

GRAFANA MCP

Optionally configure Grafana's official MCP for local development review.

Use read-only mode, a restricted Grafana service-account credential and
only the required tool categories.

Verify current flags for the selected version.

Do not expose administration, dashboard editing, alert silencing or
unnecessary query backends.

Read-only mode still allows data queries.
It does not automatically restrict which metric data the credential can read.

Keep this optional development integration separate from the application's
bounded diagnostic tool set.

Do not give the runtime agent a raw query tool that bypasses the gateway.

Avoid adding several overlapping general-purpose Kubernetes MCP servers.

############################################################
14. CONTROLLED INCIDENT DEMONSTRATIONS
############################################################

Create explicit local CLI scripts for a small set of failure exercises.

Guard them so they run only against the named demonstration cluster and
namespace.

Use disposable demonstration resources where appropriate.

Recommended exercises:

A. Broken new image
- Introduce an invalid image into a demonstration rollout.
- Observe Pod waiting events and rollout progress.
- Show the relevant monitoring evidence.
- Investigate through approved tools.
- Restore the known-good image.
- Verify recovery.

A failed rolling update may leave old healthy replicas available.
Do not assume an availability alert must fire.
Use an appropriate rollout-specific signal.

B. Readiness failure
- Cause a controlled readiness failure.
- Show readiness and Service traffic eligibility changing.
- Explain the distinction from process liveness.
- Restore the workload and verify recovery.

C. Bounded application failure or slow operation
- Trigger a deliberate test operation in the demonstration environment.
- Observe real error counters or latency measurements.
- Show the related query and, where configured, alert.
- Stop the exercise and verify recovery.

Do not expose a public "break production" control.
Do not give these mutation capabilities to the diagnostic agent.

Keep failure injection explicit and off by default.

Provide a short demonstration script that can be completed reliably.

############################################################
15. TESTING AND GITHUB ACTIONS
############################################################

Extend the existing CI without discarding useful checks.

Add focused verification for:

- Brand assets and supported theme configuration.
- Existing CSV/analytics regression behaviour.
- Metric registration and server lifecycle across reruns.
- A real operation incrementing the correct counter once.
- Correct metric units and result parsing.
- Gateway authentication and scope checks.
- Prometheus timeout, empty, stale and unavailable responses.
- MCP discovery, calls, invalid arguments and shutdown.
- Diagnostic-agent boundaries.
- Helm rendering and manifest validation.
- Prometheus rule validation and promtool rule tests.
- Local kind deployment.
- ServiceMonitor discovery and actual sample collection.
- Browser navigation and operational error states.

Use a small, explicit full-observability integration job where necessary.
Keep normal fast checks efficient.

Pin verified dependencies and action versions.
Use least-privilege workflow permissions.

Preserve logs and useful reports on failure.
Do not suppress errors to create a green pipeline.

If the environment prevents Docker or Kubernetes execution, complete the
implementation and clearly identify the unverified checks.

Do not replace a failed live integration with a mocked success.

############################################################
16. DOCUMENTATION, COMMENTS AND COMMITS
############################################################

Update README.md, REPORT.md and AI_USAGE.md throughout development.

Add or consolidate:

- docs/BRANDING.md
- docs/OBSERVABILITY.md
- docs/RUNBOOK.md
- docs/ARCHITECTURE.md
- docs/DEMO.md
- The existing code walkthrough and interview-defence notes.

Explain the process with diagrams and plain-language arrows:

Application metric
-> metrics endpoint
-> ServiceMonitor discovery
-> Prometheus scrape
-> stored samples
-> approved query
-> Streamlit or Grafana

User investigation question
-> diagnostic agent
-> approved MCP tool
-> operations gateway
-> Kubernetes or Prometheus
-> evidence
-> explanation

Explain unfamiliar terms with examples:

- Counter, Gauge and Histogram.
- Scrape and scrape interval.
- Time series and metric labels.
- Cardinality.
- PromQL.
- ServiceMonitor.
- kube-state-metrics.
- Metrics Server.
- Readiness versus liveness.
- RBAC.
- Stale versus unavailable data.

Use meaningful learning comments in Python, Helm YAML and important
configuration.

For dense Python expressions, explain intermediate values in the walkthrough.
Show actual inputs, outputs and error cases.

Use phase-divider comments where helpful.

Make frequent coherent commits in the established format:

feat: apply BlueCrest branding and improve dashboard layout
feat: add local Prometheus and Grafana monitoring
feat: instrument application and agent operations
feat: add restricted Kubernetes observability gateway
feat: add operational dashboards and alert rules
feat: add bounded incident investigation tools
feat: add incident exercises and verification evidence

Record the actual prompts, tools, changes and verification performed.
Do not invent results or claim production deployment.

############################################################
17. IMPLEMENTATION ORDER AND ACCEPTANCE
############################################################

Implement in this order:

1. Inspect and preserve existing functionality.
2. Apply the branded UI design.
3. Establish the local monitoring stack.
4. Instrument the application and verify scraping.
5. Implement the restricted operations gateway.
6. Build operational screens and Grafana dashboards.
7. Add the diagnostic-agent integration.
8. Add alert rules and controlled incident exercises.
9. Complete tests, documentation and independent review.

The extension is complete when:

- The original market dashboard still works.
- Branding is sourced and rendered correctly.
- The monitoring source and agent mode are clearly labelled.
- The full profile deploys locally without a paid cluster.
- Prometheus collects a real application metric.
- A known action changes that metric.
- Workload status matches the actual local cluster.
- CPU/memory show real samples or an explicit availability state.
- The gateway rejects out-of-scope requests.
- The market agent has not gained infrastructure privileges.
- The diagnostic agent produces evidence-backed findings.
- A controlled incident is observed, investigated and recovered.
- Monitoring outages produce honest UI states.
- Relevant tests pass and remaining limitations are disclosed.

Return:

- Summary of changes.
- Important files and responsibilities.
- Exact local startup commands.
- Monitoring and port-forward commands.
- How to use the MCP integrations.
- How to run the incident demonstration.
- Actual verification results.
- Real screenshots where available.
- Remaining limitations and prioritised improvements.

Begin by inspecting the repository and then implement the extension.
