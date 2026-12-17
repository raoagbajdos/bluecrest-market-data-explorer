"""Exercise pinned stdio servers with isolated credentials, never a cloud target.

The evidence contains schemas, status and byte counts, never response bodies or
credentials. A CLI shim proves AKS command filtering without claiming live RBAC.
"""

import asyncio
import json
import tempfile
from datetime import timedelta
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
GUIDANCE = {
    "get_azure_bestpractices_get": {"resource": "general", "action": "all"},
    "get_azure_bestpractices_ai_app": {},
    "azureterraformbestpractices_get": {},
}


async def inspect(command: Path, arguments: list[str], env: dict[str, str], calls):
    async with (
        stdio_client(StdioServerParameters(command=str(command), args=arguments, env=env)) as (
            r,
            w,
        ),
        ClientSession(r, w, read_timeout_seconds=timedelta(seconds=40)) as session,
    ):
        await session.initialize()
        tools = {tool.name: tool.inputSchema for tool in (await session.list_tools()).tools}
        expected = set(GUIDANCE) if "azmcp" == command.name else {"call_kubectl"}
        if set(tools) != expected:
            raise RuntimeError("Unexpected operator tool surface")
        results = []
        for name, args, expected_error in calls:
            response = await session.call_tool(name, args)
            if bool(response.isError) != expected_error:
                raise RuntimeError(f"Unexpected tool status: {name} {args}")
            results.append(
                {
                    "name": name,
                    "arguments": args,
                    "is_error": bool(response.isError),
                    "response_bytes": len(response.model_dump_json()),
                }
            )
        return {"tools": tools, "calls": results}


async def main():
    with tempfile.TemporaryDirectory(prefix="bluecrest-operator-") as directory:
        work = Path(directory)
        # No real kubectl or Azure CLI can execute. This is a controlled command
        # transport fixture, not evidence of cloud credentials or cluster access.
        cli = work / "bin"
        cli.mkdir()
        for name in ("kubectl", "az"):
            executable = cli / name
            audit = 'printf "%s\\n" "$*" >> "$OPERATOR_AUDIT"\n' if name == "kubectl" else ""
            executable.write_text(
                "#!/bin/sh\n" + audit + 'printf \'{"items":[],"fixture":true}\\n\'\n'
            )
            executable.chmod(0o700)
        env = {
            "PATH": str(cli),
            "HOME": str(work),
            "AZURE_CONFIG_DIR": str(work / "azure"),
            "KUBECONFIG": str(work / "absent.kubeconfig"),
            "OPERATOR_AUDIT": str(work / "kubectl-audit"),
        }
        binary = ROOT / ".local/operator-mcp"
        azure_args = ["server", "start", "--read-only", "--disable-proxy-tools"]
        for name in GUIDANCE:
            azure_args += ["--tool", name]
        azure = await inspect(
            binary / "azure/azmcp",
            azure_args,
            env,
            [(name, args, False) for name, args in GUIDANCE.items()],
        )
        aks = await inspect(
            binary / "aks-mcp",
            [
                "--transport",
                "stdio",
                "--access-level",
                "readonly",
                "--enabled-components",
                "kubectl",
                "--allow-namespaces",
                "bluecrest",
                "--timeout",
                "15",
            ],
            env,
            [
                ("call_kubectl", {"command": "get pods -n bluecrest"}, False),
                ("call_kubectl", {"command": "delete pods -n bluecrest"}, True),
                ("call_kubectl", {"command": "get pods -n kube-system"}, True),
            ],
        )
        audit = (work / "kubectl-audit").read_text()
        if "get pods" not in audit or "delete" in audit or "kube-system" in audit:
            raise RuntimeError("AKS denied command reached controlled kubectl")
        aks["denied_commands_did_not_execute"] = True
    evidence = {
        "azure_guidance": azure,
        "aks_controlled_cli": aks,
        "live_cluster": "not executed",
        "client_registration": "not executed",
    }
    output = ROOT / ".local/operator-mcp/verification.json"
    output.write_text(json.dumps(evidence, indent=2) + "\n")
    print("Protocol verified; AKS CLI mocked, live cluster and client registration unverified")


if __name__ == "__main__":
    asyncio.run(main())
