# Local demonstration

For first-time setup, working-directory instructions and browser URLs, use
[Start here](START_HERE.md). This page is the interview demonstration sequence;
the [repository guide](REPOSITORY_GUIDE.md) explains the folders and diagrams.

## Basic application (no Kubernetes)

```sh
uv sync --locked
MARKET_AGENT_MODE=scripted OPS_AGENT_MODE=scripted uv run --locked --no-editable python -m market_explorer.startup --serve
```

Open http://localhost:8501. The local original logo and navy navigation frame a
synthetic market dashboard. Change instrument/date/moving average, inspect units
and provenance, download CSV and submit a market investigation. Scripted means
no LLM is used. Widget reruns do not submit another investigation. Kubernetes and
Performance explicitly show unavailable without a configured operations source.

## Full local profile

Complete the Docker, tool and browser prerequisites in [Start here](START_HERE.md)
first. Use only the owned cluster `bluecrest-demo`; no paid infrastructure.

```sh
bash scripts/deploy-observability.sh
```

It builds/loads the exact app image, installs pinned monitoring, creates ignored
local credentials and runs live verification. Do not interpret an installed
ServiceMonitor as proof that verification passed. If a prerequisite/source fails,
stop and inspect the actual error; do not substitute recorded samples.

In separate terminals:

```sh
bash scripts/port-forward.sh app
bash scripts/port-forward.sh gateway
bash scripts/port-forward.sh prometheus
bash scripts/port-forward.sh grafana
bash scripts/port-forward.sh alertmanager
```

These forward only to loopback on the following local ports:

| Service | Local URL |
| --- | --- |
| Application | http://127.0.0.1:18501 |
| Operations gateway | http://127.0.0.1:18080 |
| Prometheus | http://127.0.0.1:19090 |
| Grafana | http://127.0.0.1:13000 |
| Alertmanager | http://127.0.0.1:19093 |

The gateway is an authenticated API, not another dashboard. Do not expose these
development services publicly. Grafana user is `admin`; read
`.local/grafana-password` locally for its generated password. No credential belongs
in a URL. Prometheus needs no Metrics Server.

Use the in-cluster app's Kubernetes page for current Deployment and owned Pod
status. Open Performance for real CPU/memory or explicit warming/stale/unavailable
states. Pause/resume/manual refresh do not launch a model. Follow its Grafana link
to the corresponding stable dashboard. “Running” is not “ready”.

## Controlled incident and recovery

Only operator CLI scripts mutate disposable resources; the diagnostic agent cannot.
After a healthy full profile, run one exercise at a time. Stop your Prometheus and
gateway forwards first: the exercise or evidence scripts may need those ports.

```sh
bash scripts/incident-demo.sh image
# Or: bash scripts/incident-demo.sh readiness
# Or: bash scripts/incident-demo.sh gateway-errors
```

The image/readiness exercises create `incident-demo`, record real status and
Service endpoint eligibility, wait for inspection, roll back and verify recovery,
then remove their disposable resources. In Investigate select `incident-demo`,
ask why rollout is not completing and submit. Inspect evidence IDs/times, facts,
hypotheses, next checks, termination and trace. The scripted provider collects real
status/events/metrics and only justified logs. Neither path offers unrestricted
question answering: before an external model call, the question is reduced to an
approved scoped intent such as `inspect_workload`. In optional live mode, the model
proposes allowlisted tool calls within that scope. Python validates the evidence
and constructs the final displayed conclusions in both modes.

A bad new image may leave old healthy replicas serving traffic. Availability need
not fall: look at updated replicas and rollout progress/events. Readiness controls
Service eligibility, whereas liveness controls process restart. The `gateway-errors`
exercise generates bounded real gateway validation failures and a successful recovery read;
it does not make the runtime agent a mutation tool. Local thresholds may require
more sustained traffic than this short demonstration to enter firing state; do not
claim an alert fired without observing it. `startup-delay` is a separate disposable
process-start delay, not proof of application calculation latency.

Stop the access forwards you started, then run
`bash scripts/verify-observability.sh` after recovery to collect actual target,
sample, rule and gateway-identity evidence. Successful full-profile acceptance on
an ephemeral Linux cluster is recorded in [REPORT](../REPORT.md), with the tested
revision, actual observations, recovery and teardown. That evidence does not
establish that your current machine has a working Docker daemon or cluster.

## Deterministic browser check

With a scripted-mode local server running:

```sh
uv run python -m playwright install chromium
uv run python scripts/browser-smoke.py --url http://127.0.0.1:8501 --expect-unavailable --screenshots .local/ui-branded
```

Use `--expect-unavailable` only for the intentionally disconnected basic profile;
omit it against the full stack. An installed Chrome may be chosen with
`--browser-executable '/absolute/path/to/Chrome'`. Screenshots are real browser
captures. CI repeats the deterministic script; optional exploratory Playwright MCP
is described in [MCP_SETUP](MCP_SETUP.md).

Stop only the port-forward processes you started, then use the guarded controller
to remove this demo's owned cluster:

```sh
make demo-down
```

Remove ignored local credentials separately when finished; no global editor/Codex
configuration is changed.


## Reviewer interview script (on a supported Docker host)

1. Run `make doctor PROFILE=full`; identify actual runtime/CPU/memory/ports, without claiming a hardware minimum.
2. Run `make demo-up PROFILE=full`; explain ownership proof and the shared Helm chart.
3. In another terminal run `make demo-access START=true`; show CSV charts, source identity, historical session dates versus loadtime, and labelled scripted decisions.
4. Stop your access forwards with Ctrl-C before running `make demo-verify`; show actual desk identity denials and DNS/HTTP/CNI proof. Reopen the application forward afterwards if you want to inspect it during the incident.
5. Run `bash scripts/incident-demo.sh prepare`, then `break`, then `collect`; show failed revision, remaining availability, endpoint and independent HTTP observations, plus agent facts and limits.
6. A human runs `bash scripts/incident-demo.sh recover`; compare the recovered report, requiring current controller generation and newest-revision readiness.
7. Stop your forwards and run `make demo-down`; explain retained reports/secrets/images and why namespaces alone are not hostile tenant isolation. Azure is an optional billable path: static checks are implemented, but security findings and live acceptance remain outstanding in REPORT.

These are demonstration instructions. Use REPORT for executed results and tested
revisions; run the checks above to establish the outcome on your own machine.

