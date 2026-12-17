"""Separate operations MCP: only gateway-approved named read operations."""

from mcp.server.fastmcp import FastMCP

from market_explorer.ops_client import OpsClient

mcp = FastMCP("bluecrest-operations")


@mcp.tool()
def get_workload_health() -> dict:
    return OpsClient.from_env().call("get_workload_health")


@mcp.tool()
def get_deployment_details(workload_id: str) -> dict:
    return OpsClient.from_env().call("get_deployment_details", {"workload_id": workload_id})


@mcp.tool()
def get_pod_details(pod_id: str) -> dict:
    return OpsClient.from_env().call("get_pod_details", {"pod_id": pod_id})


@mcp.tool()
def get_recent_events(workload_id: str) -> dict:
    return OpsClient.from_env().call("get_recent_events", {"workload_id": workload_id})


@mcp.tool()
def get_recent_logs(pod_id: str, container_id: str, max_lines: int = 100) -> dict:
    return OpsClient.from_env().call(
        "get_recent_logs", {"pod_id": pod_id, "container_id": container_id, "max_lines": max_lines}
    )


@mcp.tool()
def get_metric_series(metric_id: str, workload_id: str, start: str, end: str) -> dict:
    return OpsClient.from_env().call(
        "get_metric_series",
        {"metric_id": metric_id, "workload_id": workload_id, "start": start, "end": end},
    )


@mcp.tool()
def get_active_alerts() -> dict:
    return OpsClient.from_env().call("get_active_alerts")


@mcp.tool()
def get_rollout_status(workload_id: str) -> dict:
    return OpsClient.from_env().call("get_rollout_status", {"workload_id": workload_id})


@mcp.tool()
def get_endpoints(workload_id: str) -> dict:
    return OpsClient.from_env().call("get_endpoints", {"workload_id": workload_id})


@mcp.tool()
def get_termination_summaries(workload_id: str) -> dict:
    return OpsClient.from_env().call("get_termination_summaries", {"workload_id": workload_id})


@mcp.tool()
def get_pod_conditions(pod_id: str) -> dict:
    return OpsClient.from_env().call("get_pod_conditions", {"pod_id": pod_id})


@mcp.tool()
def get_recovery_proposals(workload_id: str) -> dict:
    """Return a bound proposal only; this tool has no execution permission."""
    return OpsClient.from_env().call("get_recovery_proposals", {"workload_id": workload_id})


def main():
    for tool in mcp._tool_manager.list_tools():
        tool.fn_metadata.arg_model.model_config["extra"] = "forbid"
        tool.fn_metadata.arg_model.model_rebuild(force=True)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
