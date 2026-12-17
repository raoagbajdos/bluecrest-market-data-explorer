# SRE agent platform options: kagent, Komodor and Komodo

**Status: research and architectural decision, reviewed 17 December 2026.**
Neither external platform is installed, enabled in CI or required by this
assignment. This assessment does not establish access to BlueCrest systems.
Executed results and source identities remain in [REPORT.md](../REPORT.md).

## Decision and existing implementation

Keep the application-owned Python operations loop and scoped MCP gateway as the
working demonstration. Evaluate an external platform only against a requirement
the existing runtime cannot meet economically. Installing a second platform would
add operating work, identities, storage, network routes and another release cycle.

The inspected consolidation checkout already implements structured disclosure,
packaged agent releases, reviewed scoped memory, an optional judge adapter,
simulated strategy comparison and an opt-in investigation Job. These are local
implementation capabilities, with distinct evidence limits: controlled SDK tests
are not live grading, simulated optimisation does not establish model improvement,
and a Job manifest does not prove enterprise deployment. See the
[current architecture](ARCHITECTURE.md), [worker](INVESTIGATION_JOB.md),
[judge](JUDGE.md) and [production roadmap](PRODUCTION_ROADMAP.md).

## Resolve the product names

| Product | Purpose | Decision for this repository |
| --- | --- | --- |
| kagent | Kubernetes platform for defining and running agents | Optional future sandbox evaluation; preserve the present runtime |
| Komodor | Commercial agent operations platform with AI SRE capabilities | Enterprise build-versus-buy evaluation after account, data and cost requirements are agreed |
| Komodo, at `komo.do` | Server, Docker, Compose and Swarm management application | Does not provide the Kubernetes SRE platform being considered here |

Komodor now calls its product the **Komodor Agentic Operations Platform** (KAOP).
Its official [naming information](https://komodor.com/ai-info-page/) identifies
Klaudia as the earlier troubleshooting agent whose capabilities are now part of
the platform. The separate [Komodo introduction](https://komo.do/docs/intro)
describes Core/Periphery components and Docker-oriented management.

## kagent: possible integration, substantial additional platform

The verified [latest release](https://github.com/kagent-dev/kagent/releases/tag/v1.0.2)
is v1.0.2. Its [release notes](https://kagent.dev/docs/kagent/latest/reference/release-notes/1.0/)
describe Agent Substrate, separate Harness/AgentTemplate/Agent resources and the
`api.kagent.dev/v1alpha3` API. Older `kagent.dev/v1alpha2` examples must not be
applied as if they describe the same runtime. There is no supported in-place
upgrade from 0.10.x. The project is
[Apache-2.0 licensed](https://github.com/kagent-dev/kagent/blob/main/LICENSE);
infrastructure and model inference still consume resources and can incur charges.

### Resolve compatibility before adding an installation path

Official guidance differs: [Advanced Install](https://kagent.dev/docs/kagent/latest/setup/installation/)
requires Kubernetes 1.37+, and kind 0.32+ for local setup, while
[Version support](https://kagent.dev/docs/kagent/latest/reference/versions/)
reports CI testing Kubernetes 1.35. Do not infer a supported range from those two
statements. Verify the selected release's certificate APIs and runtime requirements
in a separately authorised sandbox. Preserve the assignment's tested environment
until that evidence exists. The installation also introduces PostgreSQL and
Substrate components; a Helm command does not make their lifecycle disappear.

### Preserve both tool and platform access boundaries

The [tool-server documentation](https://kagent.dev/docs/kagent/latest/reference/tools-ecosystem/)
distinguishes removing mutation tools with `--read-only` from reducing Kubernetes
permissions with `rbac.readOnly: true`. Both matter. The latter defaults to false;
the unrestricted mode has cluster-admin permissions. For this project, prefer
disabling the broad bundled tool server and exposing only the existing approved
operations through a narrowly authenticated MCP service.

The [identity documentation](https://kagent.dev/docs/kagent/latest/operations/runtime/identity/)
also separates controller access from Kubernetes RBAC. It documents an insecure
default authentication mode and a trusted-proxy mode that relies on upstream token
validation. Its open-source user authorizer permits API checks; namespaces alone
therefore do not establish tenant isolation for API callers. A pilot needs a tested
access boundary, not only a namespace and a prompt saying “read only”.

Current `ops_mcp.py` runs over **stdio**: a parent process exchanges MCP messages
with a child process. A remote MCP binding needs a reachable authenticated transport
adapter. The existing HTTP operations gateway is not itself that MCP endpoint.
Preserve its named queries, ownership checks and disclosure rules when adapting
transport; expose no arbitrary kubectl, shell, namespace, path or PromQL input.

## Komodor: account and operating-model decisions first

Komodor's [self-hosted worker guide](https://docs.komodor.com/manage-your-agents/build/deploy-a-self-hosted-agent)
documents an OCI Helm chart, per-agent worker tokens, existing-Secret references
and configurable MCP servers. Workers connect outbound over HTTPS to the chosen
control plane and need the configured model/tool routes. Hosting a worker locally
does not by itself establish that all inference or evidence stays local.

That guide also lists shell and file-editing tools among the worker's defaults.
An investigation pilot must explicitly narrow the tool list, permissions and
network access. Preserve the existing rule that only the gateway owns Kubernetes
credentials. Do not place worker or model credentials in committed values files.

[Existing-agent import](https://docs.komodor.com/manage-your-agents/build/import-an-agent)
has two modes. Managed agents take work through the platform and its configured
controls. Observe-only agents report application-started runs; that mode does not
enforce action approvals, roles, secrets, budgets or blocking guardrails. It is
telemetry integration, not evidence of managed enforcement. The current custom
OpenAI SDK loop needs the documented custom/bare-worker adaptation; development
use of Codex does not make it a runtime Codex agent.

The [pricing page](https://komodor.com/platform/pricing-and-plans/) lists custom
pricing, a platform fee and AI usage, with a trial. Confirm commercial terms,
deployment options, model destinations, retention and disclosure controls before a
pilot. Vendor claims about masking are not test results for this application.
The [governance guide](https://docs.komodor.com/security-and-governance/how-it-works)
places runtime inspection on configured gateways; verify which actual traffic
crosses them and prevent an alternate ungoverned route.

## One bounded future acceptance plan

Use one synthetic failed-rollout investigation, scoped to a known workload, to
compare an optional platform with the current implementation:

1. Pin compatible releases and record prerequisites, images, identities and
   configuration. Keep installation opt-in and ordinary CI credential-free.
2. Register only approved read operations. Test tool discovery and denial of
   mutations, Secrets, shell, cross-scope identifiers and forged caller identity.
3. Apply structured disclosure before model, trace or vendor destinations. Verify
   blocked egress and confirm which data the permitted destinations receive.
4. Run the same incident fixtures and deterministic evidence checks. Require a
   completed investigation; missing observations remain unavailable. A judge score
   cannot override an incorrect fact or permission failure.
5. Measure bounded duration, tool calls and known usage/cost; test cancellation,
   dependency loss and expired credentials. Keep remediation in a separately
   authorised human change path.
6. Record actual rollout, connectivity, denial checks, investigation and cleanup
   results. Compare benefit and maintenance cost before adopting another runtime.

This plan is not an installed integration or a completed benchmark. It provides a
reviewable decision path while keeping the current demonstration reproducible.
