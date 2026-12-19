# Start here: run the application, then add infrastructure

[README](../README.md) · [Folder map and diagrams](REPOSITORY_GUIDE.md) ·
[Azure runbook](AZURE.md)

This guide is for opening the repository in VS Code and getting a visible result.
Follow sections 1–2 first. Sections 3–4 add local Kubernetes and monitoring.
Azure is a separate path in section 5; it is not needed for the basic application.

**Every command below runs from the repository root**, unless a step explicitly
says otherwise. The root contains `Makefile`, `pyproject.toml`, `azure.yaml`,
`Dockerfile`, `src/`, `data/` and `infra/`.

## 1. Open the correct folder in VS Code

### If this is your first checkout

Use your normal GitHub access to the private repository. From a terminal in the
parent folder where you keep projects:

```sh
# Download the repository once. GitHub authentication may be required.
git clone https://github.com/raoagbajdos/bluecrest-market-data-explorer.git

# Enter the project root, not its src/ or infra/ subdirectory.
cd bluecrest-market-data-explorer
```

In VS Code, use **File → Open Folder** and choose that
`bluecrest-market-data-explorer` directory. Then select **Terminal → New Terminal**.

### If you already have the repository in VS Code

Do not clone over it or discard local work. In its integrated terminal:

```sh
# Show your current directory and confirm the expected root-level files exist.
pwd
ls Makefile pyproject.toml azure.yaml

# Check your branch, local modifications and whether work needs preserving.
git status --short --branch
```

If the worktree is clean and your work has been preserved, switch to `main` if
necessary and update with a fast-forward-only pull:

```sh
git switch main
git pull --ff-only origin main
```

If Git reports divergence or uncommitted changes, reconcile those deliberately.
Do not use a reset or force-push to make the message disappear. The local
Kubernetes image builder also requires a clean, committed worktree, so the image
can identify the source revision it actually contains.

### Install the application prerequisites

You need **Git**, **Python 3.12**, and **uv**. uv manages the Python environment and
installs the packages recorded in `uv.lock`. The repository's Docker/CI paths use
uv **0.13.13**. Use the [official uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)
if it is not already installed; select the project-supported version.

```sh
# Install the supported Python version through uv if you do not already have it.
uv python install 3.12

# Create/update .venv and install locked application/development dependencies.
uv sync --locked
```

You do not need to activate `.venv` manually when using `uv run`: uv selects the
project environment for the command. The first install needs network access.
Neither command creates a container, Kubernetes cluster or Azure resource.

## 2. Run the application on your laptop

### Terminal 1: start the application

```sh
# Force both investigation paths into scripted mode, so no model key is needed.
# --locked preserves dependency resolution; --no-editable installs the package.
# startup validates data/demo.csv before it launches the Streamlit process.
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted \
  uv run --locked --no-editable python -m market_explorer.startup --serve
```

Open **http://localhost:8501**. Keep Terminal 1 open. A running web server continues
to occupy its terminal; that does not mean the command is stuck.

The bundled data is synthetic. You do not need to download market prices, generate
a CSV, create a database or supply an OpenAI API key to start this path.
The startup module uses the project's existing server binding; this is a laptop
demonstration, not a configured public hosting endpoint.

### What to try first

| In the sidebar or page | Try this | What you should understand |
| --- | --- | --- |
| Markets | Select an instrument and a date range | The displayed observations come from the bundled CSV |
| Market dashboard | Change the moving-average window and inspect both charts | The normalised comparison starts each selected series at 100 |
| Data quality & provenance | Inspect the dataset information | Validation checks the source; its hash identifies the actual bytes |
| Ask about this dataset | Submit the supplied comparison question | The default is a scripted tool investigation, clearly labelled no LLM used |
| Quality & Evals | Inspect available reports and their source identities | A historical report is not evidence for a later revision |
| Kubernetes / Performance | Observe unavailable telemetry | Expected here: this standalone process has no connected operations gateway |

Do not interpret an unavailable cluster panel as a failed CSV application.
Conversely, a working chart does not establish that a cluster or model connection
has been deployed.

### What happens behind the button

**CSV file → validation → pandas table → deterministic calculations → Plotly chart
→ Streamlit page in your browser.**

For example, prices 100, 110, 99 have period returns +10% and −10%, an overall
change of −1%, and a maximum drawdown of −10%. The code does the calculation;
an LLM is not used to invent these values. See the [data contract](DATA_CONTRACT.md)
and [illustrated code paths](REPOSITORY_GUIDE.md).

### Stop or restart

Press **Ctrl-C in Terminal 1** to stop the server. Run the same command again to
restart the same revision; startup rereads the source CSV. If you edited Python,
explicitly rebuild/reinstall the project before restarting this non-editable path:

```sh
# Refresh this project's installed copy after source edits; do not assume that
# merely restarting a cached non-editable installation includes those edits.
uv sync --locked --no-editable --reinstall-package bluecrest-market-explorer
```

Then repeat the launch command above. This follows uv's
[local-package caching behaviour](https://docs.astral.sh/uv/concepts/cache/).
Updating a deployed container separately requires a reviewed new image/deployment.

If you only want to validate the CSV without starting a web server:

```sh
# No --serve means validate and exit; success prints a csv_validated JSON event.
uv run --locked --no-editable python -m market_explorer.startup
```

The validation event is written to stderr as structured diagnostic output. Its
presence does not mean the command failed; successful validation exits with code 0.

## 3. Run the application in local Kubernetes

This demonstrates the Docker image and Kubernetes deployment without paying for
AKS. **kind** runs Kubernetes nodes as containers on your machine. **Helm** installs
the application resources described by `infra/helm/market-explorer`.

Use a working Docker Engine 24+ daemon with cgroup v2, or a supported Docker
Desktop setup on macOS. Start the daemon before continuing. An installed Docker
CLI alone is insufficient. The repository does not support a Podman executable
masquerading as Docker. Native Windows users should use the documented WSL2 route.

### Prepare tools and the browser

From the same repository root:

```sh
# Install checksum-checked project tools into .local/bin.
# This installs command-line tools; it does not install Docker or create a cluster.
bash scripts/install-demo-tools.sh

# Browser verification checks the rendered application, not only an HTTP status.
uv run --locked python -m playwright install chromium

# Check the app profile's runtime, versions, browser and local ports.
make doctor PROFILE=app
```

On Linux, Playwright may need OS dependencies:
`uv run --locked python -m playwright install --with-deps chromium`.
Review the resulting OS installation step on your own machine.

If doctor fails, read its reported problem and `.local/demo/doctor.json`.
Resolve the prerequisite; do not bypass the check.

### Build and deploy

```sh
# Inspect changes. Review/commit your own changes before the image build.
git status --short --branch

# Create/reuse only the owned bluecrest-demo cluster, build/load the image,
# install the Helm application, and run deployment/browser checks.
make demo-up PROFILE=app
```

On success, the controller records verification and prints an access command.
It does **not** leave a permanent browser connection running.

### Terminal 2: open the Kubernetes-hosted application

Open a second VS Code terminal at the root:

```sh
# Forward a loopback port to the Kubernetes Service; leave this terminal running.
make demo-access START=true
```

Open **http://127.0.0.1:18501**.

| URL | Which application it reaches |
| --- | --- |
| localhost:8501 | The standalone Python process from section 2 |
| 127.0.0.1:18501 | The application Pod in the owned local Kubernetes cluster |

These are separate running applications. Starting a cluster does not automatically
connect the earlier standalone process to its monitoring services.

### Inspect and verify

Stop your own active port-forward with Ctrl-C before verification, because the
verifier needs its ports. Then:

```sh
# Run the controller's checks again for the recorded installed profile.
make demo-verify

# Read Pods using the dedicated kubeconfig and explicit local context.
# These flags prevent accidental use of another cluster's default context.
.local/bin/kubectl --kubeconfig .local/demo/kubeconfig \
  --context kind-bluecrest-demo -n bluecrest get pods
```

Re-run `make demo-access START=true` to reopen access afterwards.
Ownership, readiness and failure details are in
[REVIEWER_ENVIRONMENT.md](REVIEWER_ENVIRONMENT.md).

## 4. Add monitoring and Kubernetes investigations

The **full** profile adds the scoped operations gateway, Prometheus metrics,
Grafana dashboards, alert rules and two fictional desk workloads. It reuses the
application chart; it is not a second codebase.

Stop your active forwards, then run:

```sh
# Check the additional services' ports and full-profile prerequisites.
make doctor PROFILE=full

# Install full directly, or upgrade the owned app profile to full.
make demo-up PROFILE=full
```

Open each desired service in its own root-directory terminal:

| Command to leave running | Browser URL | Purpose |
| --- | --- | --- |
| `make demo-access START=true` | http://127.0.0.1:18501 | Application with connected cluster views |
| `make demo-access SERVICE=grafana START=true` | http://127.0.0.1:13000 | Dashboards |
| `make demo-access SERVICE=prometheus START=true` | http://127.0.0.1:19090 | Collected metrics and queries |
| `make demo-access SERVICE=alertmanager START=true` | http://127.0.0.1:19093 | Local alert state |

Grafana's user is `admin`; its generated password is stored locally in the ignored
`.local/grafana-password` file. Inspect it privately in VS Code. Do not paste it
into chat, screenshots, commits or CI artifacts.

In the application, inspect **Kubernetes**, **Performance**, then **Investigate**.
The gateway uses a restricted Kubernetes identity and approved query templates;
the Streamlit Pod has no Kubernetes API credentials.

A separate one-off investigation Job is an explicit operator action:

```sh
# Requires a healthy owned full profile. Creates a finite scripted worker and
# its verification controls; this is not kagent or a paid live-model run.
uv run --locked python scripts/run-investigation-job.py --workload market-explorer
```

Its selected result is written to `.local/evidence/investigation-job.json`.
[INVESTIGATION_JOB.md](INVESTIGATION_JOB.md) explains the additional network proof
and cleanup behaviour. Use [INCIDENT_DEMO.md](INCIDENT_DEMO.md) for the separate,
deliberate failed-rollout/recovery demonstration; ordinary startup does not inject
that fault.

### Stop access versus remove the local cluster

- **Ctrl-C in a forward terminal** stops that access connection. The cluster still runs.
- **`make demo-down`** removes the repository-owned local cluster and its ephemeral
  in-cluster workloads/storage.
- **Local files remain:** reports, installed tools, images, kubeconfigs and generated
  credentials are not all deleted by cluster teardown.

Stop your forwards before cleanup. Recreate with `make demo-up PROFILE=app` or
`PROFILE=full`. A full-to-app downgrade is deliberately refused; use owned
teardown and recreation. Never delete an unrelated same-name cluster to get past
an ownership error.

## 5. Prepare Azure AKS

Use [AZURE.md](AZURE.md) as the Azure command sequence. Do not continue with a
guess at `azd up`, `az aks create` or a raw Terraform apply.

The current path requires an explicitly selected dev/uat/prod environment,
compatible pinned tools, Azure identities, a configured backend, reviewed plans,
private-network access and a suitable image already published in its ACR.
Infrastructure creation and application deployment are separate stages.

**The local paths above are runnable without Azure. The cloud implementation still
requires live acceptance, and its current prerequisites/gates may block deployment.**
The Azure guide identifies those blockers instead of presenting a guaranteed
one-command launch.

AKS Automatic, kagent, Komodor and Foundry integration are not available startup
switches. Their design documents are future work, not alternative launch guides.

## 6. If something does not start

| Symptom | Check first | Next action |
| --- | --- | --- |
| Makefile or pyproject.toml not found | Current terminal directory | Return to the repository root |
| Python version rejected | Project requires 3.12 | Install 3.12 and rerun locked sync |
| Module import fails on the documented macOS setup | Editable package installation | Use the shown `--no-editable` launch |
| CSV startup validation fails | `data/demo.csv` and any exported `MARKET_DATA_PATH` | Check the data contract; do not disable validation |
| Port 8501 or 18501 occupied | An earlier app/forward may still run | Stop your own process in its terminal |
| Doctor reports unsupported Docker | Actual daemon and runtime, not just CLI name | Start a supported Docker runtime |
| Doctor cannot find browser | Playwright install or documented browser selection | Install/select the browser, then rerun doctor |
| Local image build refuses changes | `git status --short --branch` | Review and commit the intended changes |
| Cluster ownership check fails | Existing cluster and retained ownership records | Follow reviewer guide; do not fabricate ownership |
| Cluster panels unavailable in localhost:8501 | Standalone app is a separate process | Use the verified full-profile app at 18501 |
| Metrics missing in full profile | Current verification, targets and sample availability | Read observability/runbook; missing is not zero |
| Azure doctor rejects a newer CLI | Controller currently checks exact versions | Follow Azure guide; do not assume a minimum-version check |
| Azure configuration file seems ignored | Controller reads process environment | Follow Azure guide's explicit loading steps |

## 7. What to read next

1. [REPOSITORY_GUIDE.md](REPOSITORY_GUIDE.md): folders, diagrams and reading order.
2. [TECHNOLOGY_STACK.md](TECHNOLOGY_STACK.md): what each tool does and why it exists.
3. [DEMO.md](DEMO.md): a focused interview presentation.
4. [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md): detailed implementation explanation.
5. [REPORT.md](../REPORT.md): executed checks, revision identities and limitations.

Start with a working local chart, then explain its data/calculation path, then add
the cluster and its observability. This gives each additional component a visible
purpose.

