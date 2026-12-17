Continue working in the existing BlueCrest AI DevOps technical-challenge
repository.

Perform the final integration and verification pass. Connect the Azure
deployment tooling to the actual application, explain the implemented
technology stack in the README, exercise the model SDK and agent
integrations, fix defects, and commit coherent changes.

Use commit messages in this format:
feat: [clear explanation of the completed change]

Work from the actual repository. Do not assume earlier plans describe
implemented or verified functionality.

Preserve existing user changes. Inspect Git status and repository
instructions before editing. Stage only the changes belonging to this
task, and do not rewrite existing history.

The objective is a reproducible application that a reviewer can run,
inspect and test, supported by accurate documentation and execution
evidence.

########################################
1. INVENTORY THE ACTUAL IMPLEMENTATION
########################################

Read:
- AGENTS.md and applicable nested instructions.
- README.md.
- REPORT.md.
- AI_USAGE.md.
- Python dependency and lock files.
- Application entry points.
- Model-provider and agent code.
- MCP servers and clients.
- Deployment scripts.
- Dockerfile.
- Helm chart and values profiles.
- azure.yaml and infrastructure definitions.
- GitHub Actions.
- Tests, evaluations and existing reports.

Establish:
- The current branch and working-tree state.
- Which application features are implemented.
- Which deployment profiles exist.
- Which model SDK and agent framework are actually imported.
- Which provider and model/deployment configuration the application uses.
- Which components are mocked, optional or incomplete.
- Which checks have been executed against the current implementation.

Do not introduce a second model framework or infrastructure language
solely to expand the technology list.

########################################
2. CONNECT AZURE TOOLING TO THE SOLUTION
########################################

Clearly distinguish:
- Azure CLI: az.
- Azure Developer CLI: azd.
- Infrastructure definitions: Terraform or Bicep.
- Kubernetes application deployment: Helm.

Connect these through the repository's real configuration and scripts.

Verify that:
- azure.yaml references the correct project and infrastructure paths.
- Infrastructure outputs have the names expected by deployment scripts.
- Resource group, cluster, registry and environment references agree.
- The intended application image reaches the intended cluster.
- Helm receives the correct image reference and environment values.
- Post-deployment checks inspect the deployment that was just performed.
- Access and cleanup instructions refer to the correct resources.

Use the existing application chart for local and Azure profiles where
practical. Avoid maintaining conflicting copies of deployment manifests.

Check compatibility with the pinned versions of az, azd, the
infrastructure provider and Helm.

If using Terraform:
- Verify the documented Azure authentication arrangement.
- Do not assume an independent azd login authenticates Terraform.
- Document the state backend and its lifecycle.
- Keep state files and credentials out of Git.

If using native azd Helm integration:
- Verify support in the chosen azd version.
- Document any required feature flags.
- Avoid silently changing unrelated global CLI settings.

An explicit deployment hook invoking the existing Helm workflow is
acceptable when it has clear ownership and is verified.

Provide commands equivalent to:
- azure-doctor: tool and configuration prerequisites.
- azure-validate: static configuration and infrastructure validation.
- azure-check: authenticated, read-only checks of the selected sandbox.
- azure-deploy: explicitly invoked cloud deployment.
- azure-verify: application checks against an existing deployment.
- azure-down: bounded cleanup of resources owned by this environment.

Reuse existing command names where appropriate.

The ordinary local setup and CI must not provision chargeable Azure
resources. Do not run cloud provisioning during this pass unless that
specific deployment is already authorised for a designated sandbox.

Run eligible read-only Azure checks when the intended environment and
authentication are available. Otherwise record the exact blocker.

########################################
3. VERIFY THE DEPLOYMENT SCRIPTS
########################################

Check actual command construction and failure handling.

Where Python invokes a CLI:
- Pass an argument list rather than interpolated shell commands.
- Validate the intended environment and resource scope.
- Apply bounded timeouts.
- Preserve non-zero exit codes.
- Parse machine-readable output where appropriate.
- Produce useful, sanitised diagnostics.
- Avoid logging tokens, secrets or complete credential records.

Exercise relevant failure cases:
- Missing executable.
- Unsupported version.
- Missing configuration.
- Expired or absent authentication.
- Wrong selected subscription or environment.
- Insufficient permission.
- Missing expected resource.
- Command timeout.
- Malformed output.
- Deployment or verification failure.

Keep runtime agents restricted to approved tools.
Do not expose arbitrary az, azd, kubectl or shell execution to the model.

An executable being installed is not evidence of successful Azure
authentication or deployment. Report these checks separately.

########################################
4. WRITE AN ACCURATE TECHNOLOGY-STACK SECTION
########################################

Update the README with a clear table covering the technologies actually
used.

For each component, explain:
- What it is in plain English.
- Its responsibility in this application.
- Why it was selected.
- Where it is used in the repository.
- Whether it is required, optional or demonstration-only.
- Where its version is defined.
- How to verify the integration.
- Any material limitation.

Cover applicable components such as:
- Python.
- Dependency and environment management.
- Streamlit or the implemented UI framework.
- Plotting library.
- Data-processing and validation libraries.
- Model SDK and configured provider.
- Agent orchestration.
- MCP.
- Operations gateway.
- Docker.
- Kubernetes, kind and Helm.
- Prometheus and Grafana.
- Azure CLI and Azure Developer CLI.
- Terraform or Bicep.
- GitHub Actions.
- Formatting, linting, typing, security and test tools.

Derive this table from the repository.
Do not list a proposed dependency as implemented.
Do not add unused dependencies to make the stack look larger.

Keep version information tied to authoritative configuration or lock
files rather than manually inventing or duplicating version numbers.

Explain the distinction between:
- Development agents that helped build the repository.
- Runtime application agents.
- Deterministic Python tools.
- Model-provider SDKs.
- MCP tool interfaces.

########################################
5. TEST THE ACTUAL MODEL SDK INTEGRATION
########################################

Inspect the installed and locked SDK versions before writing tests.
Use interfaces supported by those versions.

Test the SDK and provider that the application actually uses.

Cover relevant capabilities:
- Client construction.
- Endpoint and provider selection.
- Model or deployment-name configuration.
- Authentication configuration.
- Request construction.
- Response parsing.
- Structured outputs, if implemented.
- Tool-call argument handling.
- Tool-result submission.
- Streaming, if implemented.
- Usage accounting, where supplied by the provider.
- Timeouts.
- Cancellation.
- Rate-limit and transient-error handling.
- Bounded retries.
- Client and session cleanup.
- Behaviour when credentials are absent.

Check the SDK's retry behaviour alongside application retries.
Avoid unintentionally multiplying attempts or exceeding the overall
request deadline.

For adapter tests, exercise the real SDK boundary with a compatible
controlled transport or provider test interface.

Do not replace the entire application function with a fixed success
response and then describe that as an SDK integration test.

Keep offline tests offline, including trace exporters and telemetry
callbacks.

If an optional live smoke test can run using the already configured
provider and an established bounded budget, execute a minimal test and
record the outcome.

Otherwise provide the live-test command and clearly report why it was
not executed.

Do not create new model resources, change the selected provider or
introduce open-ended API spending.

A successful text response proves only the capabilities it exercised.
Verify a bounded tool round trip separately where tool calling is part
of the application.

########################################
6. VERIFY AGENTS, TOOLS AND MCP
########################################

Exercise the real agent runner and registered tools.

Test:
- Correct specialist selection.
- Permitted tool execution.
- Invalid tool arguments.
- Rejection of requests outside the permitted scope.
- Tool errors and timeouts.
- Execution-budget exhaustion.
- Unsupported claims and nonexistent evidence references.
- Untrusted instructions embedded in tool responses.
- Explicit uncertainty when observations are unavailable.
- Parent and child budget accounting, if delegation exists.

Keep scripted orchestration tests separate from live-model evaluations.

For MCP, exercise the implemented protocol path:
- Server startup.
- Initialisation.
- Tool discovery.
- Valid tool calls.
- Invalid calls.
- Error responses.
- Session or process shutdown.

Verify that UI and MCP entry points use the intended shared analytical
and policy services.

Do not claim that scripted model choices establish live-model tool
selection quality.

########################################
7. VERIFY THE APPLICATION END TO END
########################################

Run the checks required for the implemented functionality.

Python:
- Formatting.
- Linting.
- The selected type checker.
- Meaningful unit and integration tests.

Data and analytics:
- CSV loading at the required startup stage.
- Schema and value validation.
- Missing, duplicate and out-of-order records.
- Known calculation fixtures.
- Dataset identity and cache behaviour.
- Consistent outputs across the UI and tools.

Use concrete expected values for core calculations.
For prices 100, 110 and 99, verify the documented conventions produce:
- +10% for the first simple return.
- -10% for the second simple return.
- -1% overall return.
- -10% maximum drawdown.

UI:
- Successful startup.
- Actual chart rendering.
- Relevant filters and controls.
- Clear invalid-data states.
- Clear unavailable-provider and unavailable-telemetry states.
- No accidental repeated model calls during ordinary rerenders.
- No inappropriate sharing of mutable session data.
- No unhandled application errors in the exercised journeys.

Container:
- Build the image.
- Run the intended entry point.
- Verify application behaviour inside the container.
- Confirm required files and dependencies are present.
- Check the configured user and writable paths.

Kubernetes:
- Lint and render each supported application profile.
- Validate rendered resources, including relevant custom resources.
- Deploy into the explicitly named local cluster.
- Verify rollout, Service routing and application behaviour.
- Exercise the implemented permission boundaries.
- Verify actual monitoring discovery and samples where enabled.
- Exercise the controlled failure and human recovery scenario.
- Check cleanup.

Use formatting-aware handling for Helm templates.
Do not run an incompatible generic YAML formatter over Go templates.

GitHub Actions:
- Validate workflow configuration.
- Check command failure propagation.
- Inspect mandatory continue-on-error or failure-swallowing patterns.
- Ensure missing reports and zero collected required tests do not appear
  as successful verification.
- Keep secrets unavailable to untrusted execution contexts.
- Distinguish local execution from an actual GitHub Actions run.

Run applicable secret scanning and existing dependency/container checks.
Resolve concrete findings within scope and document justified exceptions.

Add focused tests for genuine behaviour and boundary risks.
Avoid adding tests that merely repeat the implementation or assert that
a documentation file exists.

########################################
8. RECORD VERIFICATION EVIDENCE
########################################

Produce a concise human-readable verification report and machine-readable
results where the existing tooling supports them.

For each check record:
- The capability being verified.
- The command executed.
- Relevant tool versions.
- The tested commit or working-tree identifier.
- Outcome.
- Pass, fail, error and skip counts where applicable.
- Relevant artifact location.
- Any limitation.

Use explicit outcomes such as:
- Passed.
- Failed.
- Blocked by a missing prerequisite.
- Intentionally not executed because the optional profile was disabled.
- Not implemented.

Do not convert a blocked or skipped check into a pass.
Do not describe a local deployment as an AKS deployment.
Do not describe static infrastructure validation as successful provisioning.
Do not publish a general “everything works” statement that exceeds the
executed evidence.

Fix discovered defects, then rerun the affected checks.
Broaden verification only where the change creates a concrete additional
risk or a required gate demands it.

########################################
9. CONSOLIDATE THE README AND REPORT
########################################

Make the README useful to a reviewer starting from a clean checkout.

Include:
- What the application does.
- Assignment requirement-to-implementation mapping.
- Technology-stack explanation.
- Architecture and important boundaries.
- Prerequisites.
- Quick start.
- Local Kubernetes setup, verification and teardown.
- Optional Azure workflow.
- Model-provider configuration using placeholders.
- Offline and live verification commands.
- Agent and MCP capabilities.
- Monitoring access and interpretation.
- Controlled incident demonstration.
- Troubleshooting.
- Known limitations and unverified capabilities.
- Links to the actual verification evidence.

Keep setup instructions executable and consistent with the repository.

Update REPORT.md and AI_USAGE.md incrementally.
Record key prompts, meaningful decisions, findings and how generated
changes were reviewed.

Use diagrams where they clarify deployment or runtime relationships.
Update existing diagrams rather than leaving conflicting versions.

########################################
10. COMMIT COHERENT, VERIFIED CHANGES
########################################

Make frequent commits as meaningful units of work are completed.

Use the requested format, for example:

feat: connect Azure tooling to the shared deployment workflow
feat: document the implemented stack and reviewer setup
feat: verify model SDK requests and agent tool execution
feat: validate local Kubernetes deployment and monitoring
feat: record integration results and remaining limitations

Use descriptions that match the actual changes.
Do not use placeholder descriptions or claim completion prematurely.

Review the diff before each commit.
Keep credentials, Terraform state, local environment files and unrelated
user changes out of commits.

At handover provide:
- A summary of changes.
- Commit IDs and messages.
- Commands actually executed.
- Verification results.
- Any remaining blockers.
- Clear instructions for optional checks that were not executed.
- The precise scope of what has been demonstrated.

Continue through implementation, defect fixing and verification.
Do not stop after producing only a plan.