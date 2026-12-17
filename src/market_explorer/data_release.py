"""Deterministic disclosure boundary: truncation is not confidentiality.

Example: a deployment with ready=1 and message='customer order ...' releases
ready=1 but no message. Its source hash remains a reference; the projection gets
its own hash. Unknown fields never become permissible through nested dictionaries.
"""

import hashlib
import json
import math
import re
from datetime import datetime
from importlib.resources import files
from typing import Any

from market_explorer.metric_catalogue import CATALOGUE


class PolicyError(ValueError):
    """Fixed reason codes only; rejected bytes must never enter diagnostics."""


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


POLICY = json.loads(
    files("market_explorer").joinpath("resources/policies/data-release-v2.json").read_text()
)
POLICY_VERSION = POLICY["version"]
POLICY_DIGEST = digest(POLICY)
ADVICE_CODES = frozenset(POLICY["advice_codes"])
SYMPTOMS = frozenset(POLICY["symptoms"])
_NUMBERS = frozenset(
    "value observation_count synthetic desired updated ready available observed_generation generation restarts age_seconds rows observations price_change max_drawdown volatility moving_average volume close count total start_value end_value returns mean std annualized_volatility ready_endpoints step_seconds pending_age_seconds".split()
)
_ENUMS = frozenset(
    "connected unavailable warming_up stale withheld True False Available Progressing ReplicaFailure NewReplicaSetAvailable ReplicaSetUpdated ProgressDeadlineExceeded MinimumReplicasAvailable Running Pending Failed Succeeded Unknown CrashLoopBackOff ImagePullBackOff ErrImagePull ErrImageNeverPull Completed Error OOMKilled ContainerCreating MiB bytes seconds cores millicores percent % GBP USD EUR app gateway market-explorer incident-demo bluecrest kind-bluecrest-demo".split()
)
_IDS = re.compile(r"^[a-f0-9]{20,64}$")
_SECRET = re.compile(r"(?i)(?:sk-[a-z0-9_-]{8,}|bearer\s+|password\s*[:=]|secret\s*[:=])")
_TIMES = re.compile(r"^\d{4}-\d\d-\d\d(?:[T ][0-9:.+Z-]+)?$")


def _bound(value: Any, depth: int = 0) -> None:
    if depth > POLICY["max_depth"]:
        raise PolicyError("policy_depth_exceeded")
    if isinstance(value, (list, dict)):
        if len(value) > POLICY["max_items"]:
            raise PolicyError("policy_items_exceeded")
        for item in value.values() if isinstance(value, dict) else value:
            _bound(item, depth + 1)
    elif isinstance(value, float) and not math.isfinite(value):
        raise PolicyError("policy_nonfinite")


def _checked(value: Any) -> None:
    try:
        raw = json.dumps(value, allow_nan=False).encode()
    except (TypeError, ValueError, RecursionError):
        raise PolicyError("policy_invalid_structure") from None
    if len(raw) > POLICY["max_bytes"]:
        raise PolicyError("policy_size_exceeded")
    _bound(value)


def _identifier(value: Any) -> bool:
    return isinstance(value, str) and not _SECRET.search(value) and bool(_IDS.fullmatch(value))


def _project(value: Any, key: str = "") -> Any:
    """Finite domains protect strings; a key allowlist alone would leak labels."""
    if key in {"price_change", "max_drawdown", "volatility"} and isinstance(value, dict):
        return {k: _project(v, k) for k, v in value.items() if k in {"value", "unit"}}
    if key == "basis":
        return release_evidence(value) if isinstance(value, dict) else None
    if key == "resource_version":
        return digest(value) if isinstance(value, str) and 1 <= len(value) <= 128 else None
    if key == "proposal":
        if not isinstance(value, dict):
            return None
        if (
            value.get("operation") not in {"rollout_undo", "review_resources"}
            or value.get("execution_status") != "blocked_external_authorization_required"
        ):
            return None
        safe = {
            k: _project(value.get(k), k)
            for k in (
                "environment",
                "cluster_ref",
                "target_ref",
                "generation",
                "observed_at",
                "expires_at",
            )
        }
        if (
            any(v is None for v in safe.values())
            or type(safe["generation"]) is not int
            or safe["generation"] < 1
        ):
            return None
        refs = value.get("evidence_ids")
        if (
            not isinstance(refs, list)
            or not refs
            or len(refs) > 32
            or not all(_identifier(r) for r in refs)
        ):
            return None
        projected = "proposal_ref" in value
        if projected:
            for k in ("proposal_ref", "workload_uid_ref", "resource_version_ref"):
                if not isinstance(value.get(k), str) or not re.fullmatch(r"[a-f0-9]{64}", value[k]):
                    return None
                safe[k] = value[k]
        else:
            if not all(
                isinstance(value.get(k), str) and 1 <= len(value[k]) <= 128
                for k in ("workload_uid", "resource_version")
            ):
                return None
            safe.update(
                proposal_ref=digest(value),
                workload_uid_ref=digest(value["workload_uid"]),
                resource_version_ref=digest(value["resource_version"]),
            )
        safe.update(
            operation=value["operation"],
            execution_status=value["execution_status"],
            evidence_ids=refs,
        )
        return safe
    if key == "metric_id":
        return value if isinstance(value, str) and value in CATALOGUE else None
    if key in {
        "cluster_ref",
        "target_ref",
        "workload_ref",
        "uid_ref",
        "deployment_uid_ref",
        "service_uid_ref",
        "resource_version_ref",
    }:
        return value if isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value) else None
    if key in {"uid", "service_uid", "deployment_uid"}:
        # UIDs are useful for matching lifetimes, but their source bytes stay local.
        return (
            digest(value)
            if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9-]{1,128}", value)
            else None
        )
    if key == "environment":
        return (
            value
            if isinstance(value, str) and value in {"kind-bluecrest-demo", "dev", "uat", "prod"}
            else None
        )
    if key == "verified":
        return value if type(value) is bool else None
    if key == "scope":
        allowed = {entry.scope for entry in CATALOGUE.values()} | {
            "gateway service aggregate, not workload attribution"
        }
        return value if isinstance(value, str) and value in allowed else None
    if key == "unit":
        return (
            value
            if isinstance(value, str)
            and value in ({entry.unit for entry in CATALOGUE.values()} | _ENUMS)
            else None
        )
    if key in _NUMBERS:
        return value if type(value) in (int, float, bool) or value is None else None
    if key in {
        "state",
        "phase",
        "type",
        "status",
        "reason",
        "waiting_reason",
        "termination_reason",
        "unit",
        "currency",
    }:
        return value if isinstance(value, str) and value in _ENUMS else None
    # Hash-shaped bytes are valid references, never workload or instrument names.
    # Example: a 64-character hex token in labels.pod is dropped even though the
    # same syntax is legitimate in source_evidence_id after provenance validation.
    if key in {"dataset_id", "evidence_id", "source_evidence_id"}:
        return value if isinstance(value, str) and re.fullmatch(r"[a-f0-9]{20,64}", value) else None
    if key == "symbol":
        return (
            value
            if isinstance(value, str) and value in {"CREST_A", "CREST_B", "TEST", "A", "B"}
            else None
        )
    if key == "workload_id":
        return (
            value
            if isinstance(value, str) and value in {"market-explorer", "incident-demo"}
            else None
        )
    if key == "container":
        return value if isinstance(value, str) and value in {"app", "gateway"} else None
    if key in {"name", "pod"}:
        fixed = {"app", "gateway", "market-explorer", "incident-demo"}
        generated = isinstance(value, str) and re.fullmatch(
            r"(?:market-explorer|incident-demo)-[a-f0-9]{8,10}-[a-z0-9]{5}", value
        )
        return value if isinstance(value, str) and (value in fixed or generated) else None
    if key == "labels":
        if not isinstance(value, dict):
            return {}
        return {
            k: projected
            for k, v in value.items()
            if k in {"pod", "container", "namespace"} and (projected := _project(v, k)) is not None
        }
    if key == "namespace":
        return value if value == "bluecrest" else None
    if key in {
        "start",
        "end",
        "observed_at",
        "fetched_at",
        "created_at",
        "termination_time",
        "expires_at",
        "current_source_observed_at",
    }:
        if not isinstance(value, str) or len(value) > 35 or not _TIMES.fullmatch(value):
            return None
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return None
        return value if len(value) == 10 or parsed.tzinfo is not None else None
    if key in {"symbols"}:
        return (
            [
                v
                for v in value
                if isinstance(v, str) and v in {"CREST_A", "CREST_B", "TEST", "A", "B"}
            ]
            if isinstance(value, list)
            else []
        )
    if key == "values":
        return (
            [
                [t, v]
                for t, v in value
                if type(t) in (int, float) and (v is None or type(v) in (int, float))
            ]
            if isinstance(value, list)
            else []
        )
    if (
        key
        in {
            "data",
            "target",
            "results",
            "conditions",
            "pods",
            "containers",
            "series",
            "labels",
            "observation_period",
            "metrics",
            "price_change",
            "max_drawdown",
            "volatility",
        }
        or key == ""
    ):
        if isinstance(value, dict):
            return {
                (
                    k + "_ref"
                    if k in {"uid", "deployment_uid", "service_uid", "resource_version"}
                    else k
                ): projected
                for k, v in value.items()
                if (projected := _project(v, k)) is not None
            }
        if isinstance(value, list):
            return [_project(v) for v in value if isinstance(v, dict)]
    return None


def release_evidence(
    envelope: dict, *, role: str = "operations", scope: dict | None = None
) -> dict:
    _checked(envelope)
    if role not in {"market", "operations", "judge"}:
        raise PolicyError("policy_role_invalid")
    # Build a separate disclosure view. The original evidence reference and the
    # new projection's hash identify different bytes; minimisation must not make
    # a transformed observation look identical to its source.
    safe = _project(envelope)
    raw_data = envelope.get("data")
    if isinstance(raw_data, dict) and not (
        ("name" in raw_data and "desired" in raw_data)
        or ("series" in raw_data and "unit" in raw_data)
        or ("namespace" in raw_data and "phase" in raw_data)
        or (
            "ready_endpoints" in raw_data
            and ("deployment_uid" in raw_data or "deployment_uid_ref" in raw_data)
        )
        or ("pods" in raw_data and isinstance(raw_data["pods"], list))
        or ("proposal" in raw_data and isinstance(raw_data["proposal"], dict))
    ):
        safe["data"] = {}
    if scope:
        target = envelope.get("target")
        expected = scope.get("target")
        if (
            expected is not None
            and (
                envelope.get("state") not in {"unavailable", "withheld"}
                or raw_data not in (None, {}, [])
                or target is not None
            )
            and target != expected
        ):
            raise PolicyError("policy_target_mismatch")
        data = safe.get("data")
        if (
            isinstance(raw_data, dict)
            and isinstance(raw_data.get("basis"), dict)
            and isinstance(data, dict)
        ):
            data["basis"] = release_evidence(raw_data["basis"], role=role, scope=scope)
        workload = scope.get("workload_id")
        raw_data = envelope.get("data")
        if workload and workload not in {"market-explorer", "incident-demo"}:
            raise PolicyError("policy_scope_invalid")
        if (
            workload
            and isinstance(raw_data, dict)
            and "desired" in raw_data
            and raw_data.get("name") != workload
        ):
            raise PolicyError("policy_scope_mismatch")
        if (
            isinstance(data, dict)
            and workload
            and data.get("name") in {"market-explorer", "incident-demo"}
            and data["name"] != workload
        ):
            raise PolicyError("policy_scope_mismatch")
        symbols = scope.get("symbols")
        if symbols:
            for row in safe.get("results", [safe]):
                if row.get("symbol") and row["symbol"] not in symbols:
                    raise PolicyError("policy_scope_mismatch")
    safe["source_evidence_id"] = (
        envelope.get("source_evidence_id")
        if _identifier(envelope.get("source_evidence_id"))
        else None
    ) or (envelope.get("evidence_id") if _identifier(envelope.get("evidence_id")) else None)
    safe["data_release_policy"] = POLICY_VERSION
    safe["source"] = "Approved structured observation"
    safe["state"] = (
        envelope.get("state")
        if isinstance(envelope.get("state"), str) and envelope.get("state") in _ENUMS
        else "withheld"
    )
    if (
        role == "market"
        and _identifier(envelope.get("dataset_id"))
        and envelope.get("evidence_id")
        == digest({k: v for k, v in envelope.items() if k not in {"evidence_id", "metric_id"}})[:20]
    ):
        safe["state"] = "connected"
    if role == "operations" and isinstance(raw_data, list):
        safe["data"] = []
    # Logs and event prose have no approved extraction rule in this release.
    if isinstance(envelope.get("data"), str):
        safe["data"] = None
        safe["state"] = "withheld"
        safe["withheld_reason"] = "unapproved_free_text"
    if safe["state"] == "withheld":
        # Re-applying policy must retain the same safe bytes and reference. Never
        # trust a supplied policy tag: projection still runs before normalisation.
        safe["data"] = None
        safe["withheld_reason"] = "unapproved_free_text"
    safe.pop("evidence_id", None)
    safe["evidence_id"] = digest({k: v for k, v in safe.items() if k != "metric_id"})[:20]
    return safe


def release_model_input(
    question: str, context: dict, evidence: list, *, role: str = "operations"
) -> dict:
    _checked({"question": question, "context": context, "evidence": evidence})
    # A free-text question may itself contain sensitive data. The SDK receives a
    # fixed intent and approved structured context, rather than the original prose.
    # Gateway authorization still enforces scope independently of this projection.
    intent = "compare_instruments" if role == "market" else "inspect_workload"
    safe_context = _project(
        {
            k: v
            for k, v in context.items()
            if k in {"workload_id", "symbols", "start", "end", "dataset_id", "pods", "target"}
        }
    )
    advisory = context.get("advisory_memory")
    if isinstance(advisory, dict):
        safe_context["advisory_memory"] = release_payload("memory", advisory)
    return {
        "question": intent,
        "approved_context": safe_context,
        "tool_results": [release_evidence(e, role=role, scope=context) for e in evidence],
    }


def release_payload(destination: str, payload: dict, *, role: str = "operations") -> dict:
    _checked(payload)
    if destination not in {"judge", "memory", "trace"}:
        raise PolicyError("policy_destination_invalid")
    if destination == "trace":
        # Tool argument exports are projections, not judge tasks. No synthetic
        # intent may be mistaken for an argument supplied to the real tool.
        return _project(payload)
    if destination == "memory":
        return {
            "advice_codes": [
                c
                for c in payload.get("advice_codes", [])
                if isinstance(c, str) and c in ADVICE_CODES
            ],
            "record_ids": [v for v in payload.get("record_ids", []) if _identifier(v)],
        }
    # Questions, candidate prose, arbitrary errors and explanations are intentionally
    # omitted. Grading receives structured observations, not a secret-bearing essay.
    safe = {} if destination == "judge" else _project(payload)
    if isinstance(payload.get("approved_context"), dict):
        safe["approved_context"] = _project(
            {
                k: v
                for k, v in payload["approved_context"].items()
                if k in {"workload_id", "symbols", "start", "end", "dataset_id", "pods", "target"}
            }
        )
    if isinstance(payload.get("candidate"), dict):
        candidate = payload["candidate"]
        safe["candidate"] = {
            "status": (
                candidate.get("status")
                if isinstance(candidate.get("status"), str)
                and candidate.get("status")
                in {"completed", "rejected", "timeout", "source_unavailable"}
                else "unavailable"
            ),
            "evidence_ids": [v for v in candidate.get("evidence_ids", []) if _identifier(v)],
        }
    for key in ("observations", "evidence"):
        if isinstance(payload.get(key), list):
            safe[key] = [
                release_evidence(v, role=role) for v in payload[key] if isinstance(v, dict)
            ]
    safe["intent"] = "assess_evidence"
    return safe
