# Architecture
```mermaid
flowchart TD
 CSV[Trusted synthetic CSV] --> Validate[Bounded shared validation]
 Validate -->|invalid| Exit[Fail before serving]
 Validate --> Snapshot[Content hash and sorted frame]
 Snapshot --> Analytics[Pure selected-window analytics]
 Analytics --> UI[Streamlit and Plotly]
 UI --> Submit[Explicit agent submit]
 Submit --> Provider[Scripted or live provider]
 Provider --> Gate[Tool allowlist and argument validation]
 Gate --> MCP[Real stdio MCP subprocess]
 MCP --> Analytics
 MCP --> Evidence[Bounded structured evidence]
 Evidence --> Provider
 Provider --> Final[Validated evidence references]
 Final --> UI
```
CSV → validation → content identity → calculations → visualisation. Question → proposal → validation → tool → evidence → bounded continuation → rendered evidence.

```mermaid
flowchart LR
 Coordinator --> Application[Application engineer: src and focused tests]
 Coordinator --> Platform[Platform engineer: infra and deployment]
 Coordinator --> Tools[Tool engineer: MCP and orchestration]
 Application --> Review[Independent cross-review]
 Tools --> Review
 Review --> Coordinator
```
Roles guide editing and ownership; they do not enforce sandbox boundaries. The coordinator owns packaging, shared interfaces, integration and commits.

```mermaid
flowchart TD
 Build[Build exact tagged image] --> Load[Load into kind bluecrest-demo]
 Load --> Helm[Helm release]
 Helm --> Service[ClusterIP Service]
 Service --> Pod[Non-root Streamlit Pod]
 Pod --> CSV[Baked synthetic CSV]
 Dev[Development diagnostic MCP] --> RBAC[Restricted diagnostic identity]
 RBAC --> Read[Namespace deployment status, events and logs]
 Pod -. no token mounted .-> API[Kubernetes API]
```
The diagnostic kubeconfig belongs only to development. Application and diagnostic identities are separate. The chart does not promise preservation of in-memory sessions.

```mermaid
flowchart TD
 Commit --> Locked[Locked uv installation]
 Locked --> Checks[Lint, format, type and pytest]
 Checks --> Chart[Helm and schema validation]
 Chart --> Image[Build image once]
 Image --> Kind[Load same image and deploy]
 Kind --> Smoke[Readiness and Service tests]
 Checks -->|failure| Stop[Fail gate and inspect evidence]
 Kind -->|failure| Diagnostics[Collect bounded diagnostics]
```
No optional model outage should alter application liveness. Streamlit health establishes server responsiveness; CSV preflight and AppTest establish different properties.
