# BlueCrest Market Explorer

A Python dashboard that reads fictional daily prices from CSV, displays interactive
charts, and supports bounded market-data and Kubernetes investigations. This is an
educational technical assignment, with no BlueCrest affiliation or confidential
architecture claim.

**New here? Open [Start here](docs/START_HERE.md).** It explains which folder to open
in VS Code, the commands to run, what you should see, and how to stop each environment.
The [folder map and diagrams](docs/REPOSITORY_GUIDE.md) show how everything fits.

## Choose what you want to run

These are separate paths. You do not need Azure to start the application.

| Your goal | What runs | Instructions |
| --- | --- | --- |
| Explore the application | Python/Streamlit on your laptop; no cluster or model key | [Local application](docs/START_HERE.md#2-run-the-application-on-your-laptop) |
| Demonstrate Docker and Kubernetes | An owned local kind cluster with the application | [Local Kubernetes](docs/START_HERE.md#3-run-the-application-in-local-kubernetes) |
| See Pods, metrics and investigations | Full local profile: gateway, Prometheus, Grafana and synthetic desk workloads | [Monitoring profile](docs/START_HERE.md#4-add-monitoring-and-kubernetes-investigations) |
| Prepare an Azure AKS deployment | Terraform, private AKS/ACR and the existing Helm chart | [Azure runbook](docs/AZURE.md) |
| Understand or change the code | Folders, entry points, reading paths and diagrams | [Repository guide](docs/REPOSITORY_GUIDE.md) |

Azure configuration has outstanding live acceptance; it is not a running hosted
demo. AKS Automatic and kagent remain planned, as the status table below explains.

## Quick start: application only

Open the cloned **bluecrest-market-data-explorer** folder in VS Code and open its
integrated terminal. Run commands from the **repository root**: the directory
containing `Makefile`, `pyproject.toml`, `azure.yaml` and `src/`.
Do not change into `src/` before running these commands.

Prerequisites: Git, Python **3.12**, and uv. Build/CI paths pin uv **0.13.13**.
First-time installation and checkout steps are in
[Start here](docs/START_HERE.md#1-open-the-correct-folder-in-vs-code).

```sh
# Install the project and development dependencies from the committed lockfile.
uv sync --locked

# Validate the bundled CSV, then start Streamlit. Scripted mode needs no API key.
# --no-editable uses an installed package, including on the documented macOS setup.
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted \
  uv run --locked --no-editable python -m market_explorer.startup --serve
```

Open **http://localhost:8501**. Leave that terminal running; **Ctrl-C** stops the
application. The supplied `data/demo.csv` is ready to use.

In **Markets**, select instruments/dates, inspect price and normalised charts,
change the moving-average window, and download the selected CSV.
**Ask about this dataset** runs a labelled scripted investigation.
Kubernetes/Performance show unavailable telemetry until the full profile is
connected; that is expected in this application-only path.

## Where to find things

| Open this | What it controls |
| --- | --- |
| [src/market_explorer](src/market_explorer) | Python application, calculations, agent loops and operations gateway |
| [data](data) | Bundled synthetic CSV and its data contract |
| [infra/helm/market-explorer](infra/helm/market-explorer) | Shared Kubernetes application chart |
| [infra/kind](infra/kind) / [infra/monitoring](infra/monitoring) | Local cluster, Prometheus/Grafana and alerts |
| [infra/terraform](infra/terraform) | Active Azure infrastructure for dev/uat/prod |
| [scripts/demo.py](scripts/demo.py) / [scripts/azure.py](scripts/azure.py) | Local/Azure lifecycle controllers called by Make |
| [tests](tests) / [evals](evals) | Behaviour tests and agent-evaluation cases/reports |
| [.github/workflows](.github/workflows) | CI checks and integration workflows |
| [docs](docs) | Operator guides, diagrams, decisions and evidence |

`infra/azure` contains inactive Bicep references **and the still-used Azure Helm
values file**. Do not discard the entire folder or run Bicep as a second
infrastructure owner. The [folder guide](docs/REPOSITORY_GUIDE.md) explains further.

## Local Kubernetes commands

After the Docker/browser/tool prerequisites in
[Start here](docs/START_HERE.md#3-run-the-application-in-local-kubernetes):

```sh
# Inspect prerequisites without creating a cluster.
make doctor PROFILE=app

# Build, deploy and verify in the owned local cluster.
# This requires a clean, committed Git worktree.
make demo-up PROFILE=app

# Leave this running while using http://127.0.0.1:18501.
make demo-access START=true
```

For monitoring and investigations, use `make demo-up PROFILE=full`.
The walkthrough covers Grafana/Prometheus URLs, verification, investigation Jobs,
and cleanup. These commands create local resources, not AKS. Detailed ownership
and troubleshooting rules are in [REVIEWER_ENVIRONMENT.md](docs/REVIEWER_ENVIRONMENT.md).

## Azure is a separate deployment path

**Azure CLI identity/preflight → guarded Python controller and azd hooks →
Terraform infrastructure → existing Helm application release → verification.**

Creating AKS and deploying the application are distinct operations.
[AZURE.md](docs/AZURE.md) explains exported configuration, backend state, private
network access, the existing ACR image digest, and exact reviewed-plan checks.
It also explains why `azd up` is not this repository's supported shortcut.

Read that guide before running Azure lifecycle commands. Selecting `prod` means
this demonstration's named environment, not access to BlueCrest production.

## Current capability status

| Capability | What currently exists |
| --- | --- |
| CSV dashboard and deterministic analytics | Implemented; runnable with the application-only quick start |
| Market and operations loops | Implemented; scripted by default, optional OpenAI SDK provider |
| Local Kubernetes and monitoring | Implemented app/full lifecycle paths; executed outcomes are revision-specific in REPORT |
| Standard private AKS and ACR | Terraform and deployment code; live cloud acceptance outstanding |
| AKS Automatic | Proposed only; no runnable Automatic profile |
| kagent / Komodor | Research and integration proposals; neither installed |
| Lens | Operator guide; no verified desktop GUI connection claimed |
| Foundry / Azure SRE Agent | Enterprise roadmap options, not the demonstrated runtime |

Our Python operations agent is separate from kagent. Automatic cluster upgrades
are separate from AKS Automatic. Read the
[Automatic design](docs/AKS_AUTOMATIC_AND_QUALITY.md),
[SRE platform assessment](docs/SRE_AGENT_PLATFORM_OPTIONS.md) and
[production roadmap](docs/PRODUCTION_ROADMAP.md).

## Development and further reading

Work on `main`. Inspect Git status and preserve uncommitted/unpushed work before
updating another checkout. Use fast-forward-only pulls; never reset or force-push
to hide divergence. Commit coherent changes as `feat: description`.

```sh
# Non-mutating source checks.
make format-check
make lint
uv run --locked mypy src

# Full pytest uses actual PromQL evaluation; install workspace tools first.
bash scripts/install-demo-tools.sh
uv run --locked pytest
```

| Read next | Purpose |
| --- | --- |
| [Start here](docs/START_HERE.md) | First run, local cluster, monitoring, stop/restart and common failures |
| [Repository guide](docs/REPOSITORY_GUIDE.md) | Folders, code reading order and process diagrams |
| [Technology stack](docs/TECHNOLOGY_STACK.md) | Technologies, rationale, configuration and verification |
| [Architecture](docs/ARCHITECTURE.md) / [Code walkthrough](docs/CODE_WALKTHROUGH.md) | Deeper implementation and trust boundaries |
| [Engineering standards](docs/ENGINEERING_STANDARDS.md) / [Evaluation strategy](docs/EVALUATION_STRATEGY.md) | Formatting, tests and evaluation categories |
| [MCP setup](docs/MCP_SETUP.md) / [Agent inventory](docs/AGENT_INVENTORY.md) | Development tools versus runtime agents |
| [Demo](docs/DEMO.md) / [Incident demo](docs/INCIDENT_DEMO.md) | Interview walkthrough and controlled incident/recovery |
| [REPORT.md](REPORT.md) / [Evidence index](docs/EVIDENCE_INDEX.md) | What actually ran, source identities and limitations |
| [AI_USAGE.md](AI_USAGE.md) | AI tools, key prompts and review findings |

The app uses fictional data, one tested Streamlit replica and ephemeral sessions.
Local monitoring storage is ephemeral. Enterprise identity, sensitive feeds,
live Azure connectivity and production availability require separate evidence.
Brand provenance: [BRANDING.md](docs/BRANDING.md).

