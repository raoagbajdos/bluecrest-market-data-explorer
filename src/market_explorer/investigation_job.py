"""Finite, operator-invoked investigation; never a Kubernetes change executor."""

import argparse
import asyncio
import json
import os
from pathlib import Path

from market_explorer.agent_release import CURRENT_RELEASE_VERSION
from market_explorer.budget import ExecutionBudget, Limits
from market_explorer.ops_agent import investigate
from market_explorer.provider import ScriptedSteps

WORKLOADS = ("market-explorer", "incident-demo")


async def run(workload: str, release_id: str = f"operations-{CURRENT_RELEASE_VERSION}") -> dict:
    """The worker chooses a small plan, while production code enforces every call.

    Example: deployment evidence is stored first, events second, then finalisation
    references those observations. Three decisions permit exactly two tool calls;
    an unavailable gateway remains an unavailable result, never a healthy fixture.
    """
    if workload not in WORKLOADS:
        raise ValueError("Unsupported workload")
    if os.environ.get("OPS_AGENT_MODE", "scripted") != "scripted":
        raise ValueError("Hosted inference is disabled: no verified model-egress route")
    from market_explorer.agent_release import load_release

    release = load_release(role="operations", release_id=release_id)
    provider = ScriptedSteps(
        [
            {"tool": "get_deployment_details", "arguments": {"workload_id": workload}},
            {"tool": "get_recent_events", "arguments": {"workload_id": workload}},
            {"final": True},
        ]
    )
    answer = await investigate(
        "Review approved deployment and event observations",
        workload_id=workload,
        provider=provider,
        release=release,
        budget=ExecutionBudget(
            Limits(model_requests=3, tool_calls=2), scope={"workload_id": workload}
        ),
    )
    if answer["status"] == "completed":
        provider.assert_consumed()
    return answer


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workload", choices=WORKLOADS, required=True)
    parser.add_argument("--release", default=f"operations-{CURRENT_RELEASE_VERSION}")
    destination = parser.add_mutually_exclusive_group(required=True)
    destination.add_argument("--output", type=Path)
    destination.add_argument("--stdout", action="store_true")
    args = parser.parse_args()
    try:
        answer = asyncio.run(run(args.workload, args.release))
        # Runtime finish applies the shared release policy; never print exceptions,
        # prompts, gateway credentials or unrestricted source payloads.
        payload = json.dumps(answer, allow_nan=False, sort_keys=True)
        if len(payload.encode()) > 128000:
            raise ValueError("Investigation report exceeds export budget")
        if args.output:
            args.output.write_text(payload + "\n")
        else:
            print(payload)
        return 0 if answer["status"] == "completed" else 1
    except Exception:
        print('{"status":"failed","reason":"investigation_unavailable"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
