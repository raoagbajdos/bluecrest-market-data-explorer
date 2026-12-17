"""Sanitized execution metadata, never hidden reasoning or provider trace export."""

import hashlib
import json
import subprocess
from datetime import UTC, datetime


def stamp():
    return datetime.now(UTC).isoformat()


def record(role, mode, budget, case_id=None, parent_run_id=None):
    try:
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, timeout=2).strip()
    except (OSError, subprocess.SubprocessError):
        commit = "unavailable"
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
    execution["events"] = [
        {k: item[k] for k in ("tool", "evidence_id") if k in item}
        for item in answer.get("trace", [])
        if "tool" in item
    ]
    execution["usage"] = getattr(provider, "usage", execution["usage"])
    answer["execution"] = execution
    budget.check_size(answer, budget.limits.output_bytes)
    return answer
