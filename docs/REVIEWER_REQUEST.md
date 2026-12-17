Continue the existing BlueCrest AI DevOps take-home repository.

Add a repeatable reviewer Kubernetes environment and a focused set of
trading-team platform capabilities. Inspect and extend the existing
implementation before adding new components.

Preserve the assignment's core requirements:
- Python application displaying a time series or surface.
- CSV read on startup.
- Dockerfile.
- GitHub Actions.
- Kubernetes deployment.
- Documented AI usage and key prompts.
- No requirement to pay for a hosted Kubernetes cluster.

Keep default local setup and ordinary CI independent of Azure credentials,
paid cloud infrastructure and live model API calls.

1. Deliver the local reviewer environment first

Implement a named kind environment with documented commands equivalent to:

make doctor
make demo-up
make demo-up PROFILE=full
make demo-verify
make demo-access
make demo-down

Use existing repository conventions where equivalent commands exist.

The prerequisite check should identify:
- Supported container runtime.
- Required tools and versions.
- Available resources.
- Port conflicts.
- Relevant platform or architecture limitations.

The setup should:
- Use a dedicated kubeconfig or explicitly specified demo context.
- Avoid modifying unrelated clusters.
- Build or obtain the intended application image.
- Load the image into the named local cluster where appropriate.
- Install the application's Helm chart.
- Wait for rollout with a bounded timeout.
- Verify the selected profile.
- Produce actionable diagnostics on failure.
- Explain how to access the application locally.

Provide a lightweight application profile and a fuller monitoring profile.

Detect existing environments safely. Do not adopt or delete an unrelated
cluster merely because its name matches a default.

Teardown must remove only resources owned by this demonstration.
Document retained reports, files, images and other local artifacts.

Measure and report the environment used for successful verification.
Do not invent startup times or minimum hardware requirements.

2. Reuse one application deployment definition

Use the existing Helm chart as the main application deployment definition.
Avoid separate, diverging Kubernetes implementations for local and Azure.

Provide environment-specific values where needed.

Verify:
- Labels and Service selectors.
- Container and Service ports.
- Startup, readiness and liveness behaviour.
- Resource requests and limits.
- Non-root execution and required writable paths.
- Service-account and credential settings.
- Graceful shutdown.
- Rollout behaviour.
- Configuration and secret references.
- Monitoring discovery and actual scrape results.

Define what readiness proves, including the dataset-initialisation contract.

Keep optional model or monitoring failures from unnecessarily disabling
the core historical-data application.

Do not claim that a PodDisruptionBudget controls Deployment rolling
updates or creates redundancy for a single replica.

Keep the Streamlit replica count consistent with its tested session model.
Demonstrate scaling only for components whose behaviour has been verified.

3. Add a focused trading-team demonstration

Distinguish business trading teams from Kubernetes Pods.

Create two fictional desk namespaces using small synthetic workloads.
Reuse existing services where practical.

Demonstrate:
- Separate access identities.
- Appropriate namespace-scoped permissions.
- Resource allocation through quotas and workload settings.
- Explicit required network paths.
- Team, application, environment and version labels.
- A scoped operational view.

Test both permitted and rejected access.
Verify network-policy enforcement with actual allowed and denied traffic.

Ensure DNS, required application dependencies and monitoring still work.

A UI desk selector must not be the sole authorization mechanism.
Do not give the investigation agent unrestricted cluster credentials.

Clearly describe the limits of the demonstrated isolation.
Do not claim hostile multi-tenant security from namespaces alone.

4. Strengthen market-data correctness

Define and validate the dataset contract.

Include appropriate metadata and rules for:
- Instrument identifier.
- Currency and price units.
- Observation timestamps and timezone.
- Source and snapshot identity.
- Raw versus adjusted-price conventions.
- Missing and non-finite values.
- Duplicate observations.
- Ordering.
- Analytical calculation conventions.

Preserve the original input and report rejected data clearly.
Do not silently invent missing values or repair ambiguous data.

Show the distinction between:
- Historical dataset observation times.
- Dataset load time.
- Simulated replay time, if implemented.

Do not label a historical CSV unhealthy solely because it contains old data.
Freshness checks need an explicit expected-update policy.

Use shared deterministic analytical functions across the UI and tools.

5. Build the controlled incident demonstration

Implement one reproducible local scenario:

Healthy deployment
→ operator introduces a broken demo revision
→ rollout fails
→ agent collects permitted evidence
→ UI explains the failure and remaining service availability
→ human invokes recovery
→ verification confirms the result.

Failure injection and recovery must be limited to the named local
demonstration environment. They must not be available as unrestricted
runtime agent tools.

Keep the operations agent read-only.

Distinguish:
- New revision failing.
- Existing replicas remaining available.
- Service endpoint state.
- Actual end-to-end connectivity.
- Observations that could not be collected.

Export an incident evidence report containing the build, dataset where
relevant, timestamps, observations, findings and verification results.

Evaluate the agent's conclusions against the collected evidence.
Do not require one rigid tool-call order when multiple valid approaches
produce the correct supported result.

6. Add replay or batch functionality only after the core works

If implementation scope permits, add a clearly labelled CSV replay mode
with controlled duplicate, ordering and missing-update scenarios.

Use an injectable clock for deterministic freshness tests.
Preserve the required CSV-on-startup behaviour.

Alternatively, add a small deterministic batch-report Job.
If scheduling is included, define timezone, overlap policy, timeouts,
output handling and safe repeated execution.

Do not describe scheduling or retries as an exactly-once guarantee.

7. Prepare an optional Azure Developer CLI profile

Add an optional Azure deployment path using azd and AKS.

Reuse an existing Terraform or Bicep implementation where possible.
Choose one infrastructure implementation and document the trade-off.

Include:
- Valid azure.yaml configuration.
- Infrastructure definitions.
- Environment-specific values.
- Authentication prerequisites.
- Subscription, region and quota prerequisites.
- Registry and image-access configuration.
- Reviewer access instructions.
- Resource inventory and cleanup instructions.

Check the pinned azd version and current support for Terraform and Helm.

If using Terraform, document the Azure CLI authentication requirements.

If using native azd Helm integration, document required feature flags.
An explicit deployment hook is acceptable if verified and clearly owned.

Prevent multiple tools from independently managing the same resources
without a defined ownership model.

Keep provisioning opt-in.
Do not run chargeable provisioning during this task or ordinary CI.

Explain that AKS free cluster management does not make consumed Azure
resources free.

If the cloud profile has only received static validation, state that.
Do not claim a successful AKS deployment without execution evidence.

8. Extend CI with real local deployment verification

Where the available runner supports it:
- Create an ephemeral kind cluster.
- Deploy the selected application profile.
- Run focused integration checks.
- Collect sanitized diagnostics and reports.
- Remove the demo resources.

Keep mandatory failures visible through command exit codes.

Record which profiles were exercised.
Do not mark a skipped full-monitoring check as passed.

Keep live-model evaluations separate, opt-in and budgeted.

Do not present the temporary CI cluster as a persistent reviewer URL.

9. Update documentation and diagrams

Update README.md, REPORT.md, AI_USAGE.md and the existing architecture docs.

Include:
- Reviewer quick start.
- Prerequisites and measured verification environment.
- Local versus optional Azure deployment paths.
- Trading-team isolation design.
- Data contract and calculation conventions.
- Incident demonstration instructions.
- Storage and retention behaviour.
- Known limitations and unverified assumptions.
- Key prompts and how AI-generated changes were reviewed.

Add concise Mermaid diagrams for:
- Deployment paths.
- Team access boundaries.
- Market-data ingestion or replay.
- Incident investigation and human-controlled recovery.

Keep diagrams aligned with actual code.

Use comprehensive learning comments for important Python, YAML and
infrastructure choices. Explain what values represent, why checks exist
and how failure behaviour works.

Use coherent, frequent commits:
feat: [clear feature description]

Finish with the implemented features, relevant files, commands actually
run, verification outcomes, remaining limitations and a short interview
demonstration script.