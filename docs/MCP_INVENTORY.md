# MCP inventory

| Server | Consumer | Execution boundary | Evidence |
| --- | --- | --- | --- |
| marketData | Market runtime / developer | Fixed synthetic analytics | Actual stdio regression tests |
| pythonDev | Developer only | Fixed trusted repository checks | Actual stdio tests, timeout/cancellation fixtures |
| kubernetesDiagnostics | Operations runtime / developer | Authenticated scoped gateway, no API credentials in client | Protocol fixtures; live acceptance requires owned demo |
| openaiDocs | Developer | Public remote documentation | Template; native registration unverified |
| Playwright | Developer only, optional | Isolated local browser, origin aid is not isolation | Existing CLI/browser checks; separate from runtime |
| Azure guidance 3.0.3 | Trusted developer, opt-in | Three named read-only guidance tools | Real server initialize/list/schemas/three successful calls |
| AKS 0.0.22 | Trusted local operator, opt-in | Read-only kubectl component, bluecrest namespace, separate RBAC credential | Real server protocol; allowed/denied CLI fixtures; live cluster unexecuted |
| Lens MCP | Optional desktop operator | Installed Lens connection scope | No template or execution; desktop/licence prerequisite blocked |

Pins, exact commands, native templates and limits are in [MCP setup](MCP_SETUP.md).
No new operator MCP is inserted into an application agent allowlist. A config file,
client registration, actual protocol call, mocked CLI and live cluster acceptance
establish different properties. None substitutes for the next category.
