"""Development-only read MCP tools. Trusted configuration fixes identity and scope."""

import os
import re

from kubernetes import client, config
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("bluecrest-local-diagnostics")
NAMESPACE = "bluecrest"
APP = "market-explorer"


def apis():
    path = os.environ.get("DIAGNOSTIC_KUBECONFIG")
    if not path:
        raise ValueError("DIAGNOSTIC_KUBECONFIG must name the restricted local identity")
    config.load_kube_config(config_file=path, context="kind-bluecrest-demo")
    configuration = client.Configuration.get_default_copy()
    configuration.retries = 0
    api = client.ApiClient(configuration)
    return api


@mcp.tool()
def deployment_status() -> dict:
    """Return selected fields from the fixed application Deployment."""
    with apis() as api:
        item = client.AppsV1Api(api).read_namespaced_deployment(APP, NAMESPACE, _request_timeout=5)
        return {
            "name": item.metadata.name,
            "desired": item.spec.replicas,
            "ready": item.status.ready_replicas or 0,
            "conditions": [
                {"type": c.type, "status": c.status, "reason": c.reason}
                for c in item.status.conditions or []
            ],
        }


@mcp.tool()
def recent_events() -> list[dict]:
    """Return at most twenty application-related events."""
    with apis() as api:
        core = client.CoreV1Api(api)
        pods = core.list_namespaced_pod(NAMESPACE, label_selector=f"app={APP}", _request_timeout=5)
        names = {APP, *(p.metadata.name for p in pods.items)}
        events = core.list_namespaced_event(NAMESPACE, limit=100, _request_timeout=5)
        return [
            {
                "reason": e.reason,
                "message": (e.message or "")[:500],
                "object": e.involved_object.name,
            }
            for e in events.items
            if e.involved_object.name in names
        ][-20:]


@mcp.tool()
def pod_logs(pod_id: str, limit: int = 100) -> dict:
    """Read bounded logs only from a currently selected application Pod."""
    if not re.fullmatch(r"market-explorer-[a-z0-9-]{1,100}", pod_id):
        raise ValueError("Invalid application pod identifier")
    if isinstance(limit, bool) or not 1 <= limit <= 200:
        raise ValueError("limit must be 1..200")
    with apis() as api:
        core = client.CoreV1Api(api)
        pod = core.read_namespaced_pod(pod_id, NAMESPACE, _request_timeout=5)
        if (pod.metadata.labels or {}).get("app") != APP:
            raise ValueError("Pod is outside application selection")
        logs = core.read_namespaced_pod_log(
            pod_id,
            NAMESPACE,
            container="app",
            tail_lines=limit,
            limit_bytes=16000,
            _request_timeout=5,
        )
        return {"pod": pod_id, "logs": logs[:16000], "untrusted_content": True}


if __name__ == "__main__":
    mcp.run(transport="stdio")
