"""Deterministic overnight triage and proposals; this module never repairs a cluster."""

import hashlib
import json
import math
import re
from datetime import UTC, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from market_explorer.metric_catalogue import CATALOGUE


class Assessment(BaseModel):
    severity: Literal["unknown", "info", "warning", "critical"]
    confidence: Literal["low", "medium", "high"]
    facts: list[str]
    hypotheses: list[str]
    missing_evidence: list[str]
    evidence_ids: list[str]
    next_checks: list[str]
    recovery_status: Literal["not_proposed", "proposed", "blocked"] = "not_proposed"


def classify(observations: list[dict], *, now: datetime | None = None) -> Assessment:
    """Missing telemetry cannot vote for healthy; only current cited values are facts.

    Example: desired=1, ready=1, updated=0 means an old replica may still serve.
    The classifier reports rollout divergence, not an application outage.
    """
    now = now or datetime.now(UTC)
    facts, missing, refs, checks = [], [], [], []
    severity = "info"
    recovery_status = "not_proposed"
    for observation in observations[:32]:
        ref = observation.get("evidence_id")
        try:
            stamp = datetime.fromisoformat(observation["observed_at"].replace("Z", "+00:00"))
            usable = (
                observation.get("state") == "connected"
                and stamp.tzinfo is not None
                and 0 <= (now - stamp).total_seconds() <= 120
                and isinstance(ref, str)
                and re.fullmatch(r"(?:[a-f0-9]{20}|[a-f0-9]{64})", ref) is not None
            )
        except (KeyError, ValueError, TypeError, AttributeError):
            usable = False
        if not usable:
            missing.append("current_observation_unavailable")
            continue
        data = observation.get("data", {})
        if not isinstance(data, dict):
            missing.append("structured_observation_unavailable")
            continue
        refs.append(ref)
        proposal = data.get("proposal")
        target = observation.get("target")
        if isinstance(proposal, dict) and isinstance(target, dict):
            try:
                proposed_at = datetime.fromisoformat(proposal["observed_at"].replace("Z", "+00:00"))
                expiry = datetime.fromisoformat(proposal["expires_at"].replace("Z", "+00:00"))
                current_proposal = (
                    proposed_at.tzinfo is not None
                    and expiry.tzinfo is not None
                    and 0 <= (now - proposed_at).total_seconds() <= 120
                    and proposed_at <= now < expiry <= proposed_at + timedelta(minutes=10)
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                current_proposal = False
            if (
                current_proposal
                and isinstance(proposal.get("proposal_ref"), str)
                and re.fullmatch(r"[a-f0-9]{64}", proposal["proposal_ref"])
                and proposal.get("operation") in {"review_resources", "rollout_undo"}
                and proposal.get("execution_status") == "blocked_external_authorization_required"
                and isinstance(target.get("target_ref"), str)
                and proposal.get("target_ref") == target["target_ref"]
                and target.get("verified") is True
            ):
                # A current, scoped suggestion remains review-only. Its metadata
                # must never manufacture readiness or other current health facts.
                recovery_status = "proposed"
        if all(type(data.get(k)) is int for k in ("desired", "ready", "updated", "available")):
            facts.append(
                f"[{ref}] replicas desired={data['desired']}, ready={data['ready']}, updated={data['updated']}, available={data['available']}"
            )
            if data["desired"] > 0 and data["available"] == 0:
                severity = "critical"
                checks.append("verify_service_endpoints")
            elif data["updated"] < data["desired"] or data.get("generation") != data.get(
                "observed_generation"
            ):
                if severity != "critical":
                    severity = "warning"
                checks.append("inspect_rollout_conditions")
        metric_id = data.get("metric_id")
        if (
            isinstance(metric_id, str)
            and metric_id in CATALOGUE
            and isinstance(data.get("series"), list)
        ):
            definition = CATALOGUE[metric_id]
            latest = []
            for series in data["series"][:32]:
                values = series.get("values", []) if isinstance(series, dict) else []
                if not isinstance(values, list) or not values:
                    continue
                point = values[-1]
                if not isinstance(point, (list, tuple)) or len(point) != 2:
                    continue
                stamp, value = point
                # Query completion time cannot refresh an old source sample.
                if (
                    type(stamp) in (int, float)
                    and math.isfinite(stamp)
                    and 0 <= now.timestamp() - stamp <= 120
                    and type(value) in (int, float)
                    and math.isfinite(value)
                ):
                    latest.append(value)
            if latest:
                value = max(latest)
                facts.append(
                    f"[{ref}] {metric_id} latest maximum={value:.3f} {definition.unit}; window={definition.window}"
                )
                if definition.threshold is not None and value > definition.threshold:
                    if severity != "critical":
                        severity = "warning"
                    checks.append("review_metric_runbook")
            else:
                missing.append("metric_samples_unavailable")
        for pod in data.get("pods", [])[:32]:
            if not isinstance(pod, dict):
                continue
            for container in pod.get("containers", [])[:16]:
                if (
                    not isinstance(container, dict)
                    or container.get("termination_reason") != "OOMKilled"
                ):
                    continue
                try:
                    terminated = datetime.fromisoformat(
                        container["termination_time"].replace("Z", "+00:00")
                    )
                    recent = (
                        terminated.tzinfo is not None
                        and 0 <= (now - terminated).total_seconds() <= 300
                    )
                except (KeyError, ValueError, TypeError, AttributeError):
                    recent = False
                if not recent:
                    missing.append("current_termination_evidence_unavailable")
                    continue
                facts.append(f"[{ref}] OOM termination within five minutes observed")
                if severity != "critical":
                    severity = "warning"
                checks.append("compare_memory_requests_limits_and_trend")
    if not facts:
        severity = "unknown"
    return Assessment(
        severity=severity,
        confidence="high" if facts and not missing else "low",
        facts=facts,
        hypotheses=[],
        missing_evidence=sorted(set(missing)),
        evidence_ids=sorted(set(refs)),
        next_checks=sorted(set(checks)),
        recovery_status=recovery_status,
    )


class RecoveryProposal(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    environment: str
    cluster_ref: str
    target_ref: str
    workload_uid: str
    generation: int = Field(ge=1)
    resource_version: str
    evidence_ids: list[str] = Field(min_length=1, max_length=32)
    observed_at: datetime
    expires_at: datetime
    operation: Literal["rollout_undo", "review_resources"]
    parameters: dict[str, str]
    expected_effect: str
    availability_risk: str
    preconditions: list[str]
    rollback: str
    execution_status: Literal["blocked_external_authorization_required"] = (
        "blocked_external_authorization_required"
    )


def propose_recovery(
    target: dict, workload: dict, assessment: Assessment, *, now=None
) -> RecoveryProposal:
    now = now or datetime.now(UTC)
    if target.get("verified") is not True:
        raise ValueError("Verified target identity is required")
    if not assessment.facts or not assessment.evidence_ids or assessment.severity == "unknown":
        raise ValueError("Current evidence is required for a proposal")
    if not all(workload.get(k) for k in ("uid", "generation", "resource_version")):
        raise ValueError("Observed workload identity is required")
    return RecoveryProposal(
        environment=target["environment"],
        cluster_ref=target["cluster_ref"],
        target_ref=target["target_ref"],
        workload_uid=workload["uid"],
        generation=workload["generation"],
        resource_version=workload["resource_version"],
        evidence_ids=assessment.evidence_ids,
        observed_at=now,
        expires_at=now + timedelta(minutes=10),
        operation=(
            "rollout_undo"
            if "inspect_rollout_conditions" in assessment.next_checks
            else "review_resources"
        ),
        parameters={"workload_id": workload["name"]},
        expected_effect="Restore a reviewed revision or review resource configuration",
        availability_risk="A rollback changes workload state and can interrupt availability",
        preconditions=[
            "authenticated_external_approval",
            "same_target_and_workload_version",
            "fresh_evidence",
            "reviewed_rollback_revision",
        ],
        rollback="Select the independently reviewed previous image/configuration; verify fresh readiness and Service traffic",
    )


def validate_proposal_freshness(
    proposal: RecoveryProposal, target: dict, workload: dict, *, now=None
) -> None:
    now = now or datetime.now(UTC)
    if (
        proposal.observed_at.tzinfo is None
        or proposal.expires_at.tzinfo is None
        or not proposal.observed_at <= now < proposal.expires_at
    ):
        raise ValueError("Proposal expired or time invalid")
    expected = (
        target["environment"],
        target["cluster_ref"],
        target["target_ref"],
        workload["uid"],
        workload["generation"],
        workload["resource_version"],
    )
    actual = (
        proposal.environment,
        proposal.cluster_ref,
        proposal.target_ref,
        proposal.workload_uid,
        proposal.generation,
        proposal.resource_version,
    )
    if expected != actual:
        raise ValueError("Proposal target/workload changed")


def execute_recovery(*args, **kwargs):
    raise PermissionError(
        "Live mutations disabled: authenticated external approval/executor is not implemented"
    )


def incident_key(target_ref: str, workload_id: str, window: str) -> str:
    return hashlib.sha256(json.dumps([target_ref, workload_id, window]).encode()).hexdigest()
