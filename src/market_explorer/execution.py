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


def record(role, mode, budget, case_id=None, parent_run_id=None):
    commit = commit_identity()
    return {
        "run_id": budget.run_id,
        "parent_run_id": parent_run_id or budget.parent_run_id,
        "role": role,
        "case_id": case_id,
        "commit": commit,
        "configuration_id": hashlib.sha256(
            json.dumps(vars(budget.limits), sort_keys=True).encode()
        ).hexdigest()[:16],
        "mode": mode,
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
    execution["usage"] = getattr(provider, "usage", execution["usage"])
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
    safe = {key: value for key, value in arguments.items() if key in APPROVED_ARGUMENTS}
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
