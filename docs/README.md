# Documentation: choose the next task

[Return to the repository README](../README.md)

## Run something

| Your next task | Guide |
| --- | --- |
| Open the project in VS Code and run the CSV application | [Start here](START_HERE.md) |
| Add local Kubernetes, monitoring and browser access | [Start here, local Kubernetes](START_HERE.md#3-run-the-application-in-local-kubernetes) |
| Understand local ownership, prerequisites and failures | [Reviewer environment](REVIEWER_ENVIRONMENT.md) |
| Prepare a standard private Azure AKS deployment | [Azure runbook](AZURE.md) |
| Demonstrate a controlled failed rollout and recovery | [Incident demo](INCIDENT_DEMO.md) |
| Run the finite investigation Job | [Investigation Job](INVESTIGATION_JOB.md) |

## Understand what you are running

| Your question | Guide |
| --- | --- |
| Which folder or Python file should I open? | [Repository guide](REPOSITORY_GUIDE.md) |
| How do CSV, agents, Kubernetes and monitoring connect? | [Repository guide diagrams](REPOSITORY_GUIDE.md), then [Architecture](ARCHITECTURE.md) |
| What does each technology do, and why is it here? | [Technology stack](TECHNOLOGY_STACK.md) |
| How do the calculations and code work? | [Code walkthrough](CODE_WALKTHROUGH.md), [Data contract](DATA_CONTRACT.md) |
| Which agents are runtime components versus development helpers? | [Agent inventory](AGENT_INVENTORY.md), [MCP setup](MCP_SETUP.md) |
| How do releases, memory and judging work? | [Agent releases](AGENT_RELEASES.md), [Memory](AGENT_MEMORY.md), [Judge](JUDGE.md) |
| How do I explain it to interviewers? | [Demo](DEMO.md), [Interview defence](INTERVIEW_DEFENCE.md) |

## Verify claims or change the project

| Your task | Guide |
| --- | --- |
| Find executed results and their tested revisions | [REPORT.md](../REPORT.md), [Evidence index](EVIDENCE_INDEX.md) |
| Finish the remaining checks in VS Code with Codex | [Verification handoff](VERIFICATION_HANDOFF.md) |
| Format and test a change | [Engineering standards](ENGINEERING_STANDARDS.md) |
| Understand agent evaluations and their limits | [Evaluation strategy](EVALUATION_STRATEGY.md) |
| Inspect an architecture decision | [Decision records](decisions/README.md) |
| See future enterprise work | [Production roadmap](PRODUCTION_ROADMAP.md) |
| Check kagent or AKS Automatic status | [SRE platform options](SRE_AGENT_PLATFORM_OPTIONS.md), [Automatic proposal](AKS_AUTOMATIC_AND_QUALITY.md) |

Files named `*_REQUEST.md` and implementation briefs preserve requirements and
development history. They are not current launch instructions. Use START_HERE
and AZURE for commands, and REPORT for what actually ran.

The introductory Mermaid diagrams render directly on GitHub. Existing
`diagrams/*.mmd` files and their adjacent SVGs provide deeper, separately
maintained diagrams; the [architecture reference](ARCHITECTURE.md) links them.
The older [HTML explainer](solution-overview.html) must be downloaded and opened in
a browser because GitHub's source view does not render HTML applications.

