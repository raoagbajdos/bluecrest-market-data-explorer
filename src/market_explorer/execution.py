"""Sanitized execution metadata, never hidden reasoning or provider trace export."""

import hashlib
import json
import os
import re
import subprocess
from datetime import UTC, datetime


def stamp():
    return datetime.now(UTC).isoformat()


def commit_identity():
    """A trusted build SHA works in an immutable image without a .git directory."""
    configured = os.environ.get("APP_COMMIT_SHA", "")
    if re.fullmatch(r"[0-9a-f]{40,64}", configured):
        return configured
    try:
        value = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, timeout=2, stderr=subprocess.DEVNULL
        ).strip()
        return value if re.fullmatch(r"[0-9a-f]{40,64}", value) else "unavailable"
    except (OSError, subprocess.SubprocessError):
        return "unavailable"


def record(
    role,
    mode,
    budget,
    case_id=None,
    parent_run_id=None,
    *,
    release=None,
    memory_snapshot=None,
    runtime_configuration=None,
    requested_model=None,
):
    from market_explorer.agent_release import load_release, validate_build_binding

    release = release or load_release(role, validate_environment=False)
    release.validate_budget(budget.limits)
    identity = release.identity(requested_model=requested_model)
    memory = (
        {"snapshot_digest": memory_snapshot.digest, "record_ids": list(memory_snapshot.record_ids)}
        if memory_snapshot
        else None
    )
    commit = commit_identity()
    return {
        "run_id": budget.run_id,
        "parent_run_id": parent_run_id or budget.parent_run_id,
        "role": role,
        "case_id": case_id,
        "commit": commit,
        "configuration_id": hashlib.sha256(
            json.dumps(
                {
                    "limits": vars(budget.limits),
                    "build": validate_build_binding(release),
                    "release": identity,
                    "memory": memory,
                    "runtime": runtime_configuration or {},
                },
                sort_keys=True,
            ).encode()
        ).hexdigest(),
        "mode": mode,
        "release": identity,
        "memory": memory,
        "start": stamp(),
        "end": None,
        "outcome": "running",
        "termination_reason": None,
        "budget": {},
        "events": [],
        "usage": {
            "state": "unavailable",
            "input_tokens": None,
            "output_tokens": None,
            "cost": None,
        },
    }


def finish(execution, answer, budget, provider):
    execution.update(
        end=stamp(),
        outcome=answer["status"],
        termination_reason=answer["status"],
        budget=budget.snapshot(),
    )
    from market_explorer.agent_release import ReleaseIdentity, safe_resolved_model

    supplied = getattr(provider, "usage", {})
    execution["usage"] = {
        "state": (
            supplied.get("state")
            if supplied.get("state") in {"complete", "partial", "unavailable"}
            else "unavailable"
        ),
        "input_tokens": (
            supplied.get("input_tokens")
            if type(supplied.get("input_tokens")) is int and supplied["input_tokens"] >= 0
            else None
        ),
        "output_tokens": (
            supplied.get("output_tokens")
            if type(supplied.get("output_tokens")) is int and supplied["output_tokens"] >= 0
            else None
        ),
        "cost": None,
    }
    identity = {
        **execution["release"],
        "resolved_model": safe_resolved_model(
            execution["release"]["requested_model"], getattr(provider, "resolved_model", None)
        ),
    }
    execution["release"] = ReleaseIdentity.model_validate(identity).model_dump()
    answer["release"] = execution["release"]
    answer["memory"] = execution["memory"]
    answer["execution"] = execution
    budget.check_size(answer, budget.limits.output_bytes)
    return answer


APPROVED_ARGUMENTS = {
    "symbol",
    "symbols",
    "start",
    "end",
    "metrics",
    "workload_id",
    "pod_id",
    "container_id",
    "max_lines",
    "metric_id",
}


def tool_event(execution, budget, name, arguments, started, outcome, evidence_id=None):
    """Record actual call boundaries, excluding questions, raw logs and credentials.

    Arguments have already passed the runtime dispatcher. The second finite key
    allowlist protects execution records even if a future tool grows extra fields.
    """
    from market_explorer.data_release import release_payload

    safe = release_payload(
        "trace", {key: value for key, value in arguments.items() if key in APPROVED_ARGUMENTS}
    )
    event = {
        "run_id": execution["run_id"],
        "parent_run_id": execution["parent_run_id"],
        "role": execution["role"],
        "case_id": execution["case_id"],
        "mode": execution["mode"],
        "tool": name,
        "approved_arguments": safe,
        "evidence_id": evidence_id,
        "start": started,
        "end": stamp(),
        "outcome": outcome,
        "budget_consumption": budget.snapshot(),
    }
    budget.check_size(event, budget.limits.result_bytes)
    execution["events"].append(event)
