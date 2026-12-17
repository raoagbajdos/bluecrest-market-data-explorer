"""Reviewed local lessons, never an authority for current workload health.

Example: pending lesson L is invisible; approval makes L eligible until expiry.
Revocation removes L from retrieval immediately. Snapshots hash selected content,
not wall time, so the same immutable lessons give the same evaluation identity.
Local reviewer strings demonstrate a workflow; they are not enterprise identity.
"""

import argparse
import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from market_explorer.data_release import ADVICE_CODES, SYMPTOMS, digest

MEMORY_POLICY_VERSION = "reviewed-memory-v2"
LEGACY_SCOPE = "legacy-local"
LEGACY_POLICIES = frozenset({"structured-v1", "reviewed-memory-v1"})


def _scope_valid(environment: str, workload_id: str, cluster_ref: str, workload_ref: str) -> bool:
    if environment not in {"kind-bluecrest-demo", "dev", "uat", "prod"} or workload_id not in {
        "market-explorer",
        "incident-demo",
    }:
        return False
    if cluster_ref == workload_ref == LEGACY_SCOPE:
        return environment == "kind-bluecrest-demo"
    return all(
        isinstance(v, str) and re.fullmatch(r"[a-f0-9]{64}", v) for v in (cluster_ref, workload_ref)
    )


@dataclass(frozen=True)
class MemoryScope:
    environment: str
    workload_id: str
    principal: str = "local-reviewer"
    cluster_ref: str = LEGACY_SCOPE
    workload_ref: str = LEGACY_SCOPE

    def __post_init__(self):
        if not _scope_valid(
            self.environment, self.workload_id, self.cluster_ref, self.workload_ref
        ):
            raise ValueError("Memory scope is not approved")


class Lesson(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    identity: str = Field(pattern=r"^[a-f0-9]{32}$")
    environment: Literal["kind-bluecrest-demo", "dev", "uat", "prod"]
    cluster_ref: str = LEGACY_SCOPE
    workload_ref: str = LEGACY_SCOPE
    workload_id: Literal["market-explorer", "incident-demo"]
    symptom: str
    advice_codes: list[str] = Field(min_length=1, max_length=4)
    evidence_refs: list[str] = Field(min_length=1, max_length=8)
    reviewer: str | None = None
    created_at: datetime
    expires_at: datetime
    status: Literal["pending", "approved", "revoked"] = "pending"
    policy_version: str = "structured-v1"

    @model_validator(mode="after")
    def policy(self):
        if self.symptom not in SYMPTOMS or any(c not in ADVICE_CODES for c in self.advice_codes):
            raise ValueError("Memory content is outside approved vocabulary")
        if any(not re.fullmatch(r"[a-f0-9]{20,64}", r) for r in self.evidence_refs):
            raise ValueError("Invalid evidence reference")
        if (
            self.created_at.tzinfo is None
            or self.expires_at.tzinfo is None
            or self.expires_at <= self.created_at
        ):
            raise ValueError("Invalid memory lifetime")
        if not _scope_valid(
            self.environment, self.workload_id, self.cluster_ref, self.workload_ref
        ):
            raise ValueError("Memory scope is not approved")
        legacy = self.cluster_ref == self.workload_ref == LEGACY_SCOPE
        valid_policy = self.policy_version == MEMORY_POLICY_VERSION or (
            legacy and self.policy_version in LEGACY_POLICIES
        )
        if not valid_policy or (self.status == "approved" and not self.reviewer):
            raise ValueError("Memory approval or policy invalid")
        if self.reviewer and self.reviewer not in {"local-reviewer", "demo-reviewer"}:
            raise ValueError("Invalid demonstration reviewer")
        return self


def _validated_lesson(value: dict) -> Lesson:
    """Prevent schema diagnostics from copying rejected secrets into callers' logs.

    Pydantic normally includes input values in validation errors. The store is a
    data boundary, so its public operations expose a fixed reason instead.
    """
    try:
        return Lesson.model_validate(value)
    except ValueError:
        raise ValueError("Memory lesson rejected by policy") from None


@dataclass(frozen=True)
class MemorySnapshot:
    digest: str
    record_ids: tuple[str, ...]
    advice_codes: tuple[str, ...]

    def as_context(self) -> dict:
        return {
            "record_ids": list(self.record_ids),
            "advice_codes": list(self.advice_codes),
            "authority": "advisory_only",
        }


def empty_snapshot() -> MemorySnapshot:
    return MemorySnapshot(digest([]), (), ())


class MemoryStore:
    def __init__(self, path: str | Path, *, readonly: bool = False):
        self.path = Path(path)
        self.readonly = readonly

    def _read(self) -> list[Lesson]:
        if not self.path.exists():
            return []
        if self.path.stat().st_size > 131072:
            raise ValueError("Memory store exceeds size limit")
        raw = json.loads(self.path.read_text())
        if not isinstance(raw, list) or len(raw) > 128:
            raise ValueError("Invalid memory store")
        rows = [_validated_lesson(r) for r in raw]
        if len({r.identity for r in rows}) != len(rows):
            raise ValueError("Duplicate memory identity")
        return rows

    def _write(self, rows: list[Lesson]) -> None:
        if self.readonly:
            raise PermissionError("Immutable evaluation memory")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        raw = json.dumps([r.model_dump(mode="json") for r in rows], sort_keys=True, indent=2)
        if len(rows) > 128 or len(raw.encode()) > 131072:
            raise ValueError("Memory store exceeds size limit")
        temporary = self.path.with_suffix(".tmp")
        temporary.write_text(raw + "\n")
        temporary.chmod(0o600)
        temporary.replace(self.path)

    def propose(
        self,
        scope: MemoryScope,
        *,
        symptom: str,
        advice_codes: list[str],
        evidence_refs: list[str],
        expires_at: datetime,
        now: datetime | None = None,
    ) -> Lesson:
        now = now or datetime.now(UTC)
        content = dict(
            environment=scope.environment,
            workload_id=scope.workload_id,
            cluster_ref=scope.cluster_ref,
            workload_ref=scope.workload_ref,
            policy_version=MEMORY_POLICY_VERSION,
            symptom=symptom,
            advice_codes=advice_codes,
            evidence_refs=evidence_refs,
            created_at=now,
            expires_at=expires_at,
        )
        identity = digest(
            {**content, "created_at": now.isoformat(), "expires_at": expires_at.isoformat()}
        )[:32]
        row = _validated_lesson({"identity": identity, **content})
        rows = self._read()
        if any(r.identity == identity for r in rows):
            raise ValueError("Duplicate proposal")
        self._write([*rows, row])
        return row

    def review(self, identity: str, *, reviewer: str, approve: bool = True) -> Lesson:
        rows = self._read()
        found = None
        updated = []
        for r in rows:
            if r.identity == identity:
                if r.status != "pending":
                    raise ValueError("Only pending lessons may be reviewed")
                r = _validated_lesson(
                    {
                        **r.model_dump(),
                        "reviewer": reviewer,
                        "status": "approved" if approve else "revoked",
                    }
                )
                found = r
            updated.append(r)
        if found is None:
            raise ValueError("Unknown memory identity")
        self._write(updated)
        return found

    def revoke(self, identity: str) -> None:
        rows = self._read()
        if not any(r.identity == identity for r in rows):
            raise ValueError("Unknown memory identity")
        self._write(
            [
                (
                    _validated_lesson({**r.model_dump(), "status": "revoked"})
                    if r.identity == identity
                    else r
                )
                for r in rows
            ]
        )

    def delete(self, identity: str) -> None:
        self._write([r for r in self._read() if r.identity != identity])

    def retrieve(
        self, scope: MemoryScope, *, now: datetime | None = None, limit: int = 3
    ) -> MemorySnapshot:
        if not 0 <= limit <= 3:
            raise ValueError("Memory retrieval limit exceeded")
        now = now or datetime.now(UTC)
        if now.tzinfo is None:
            raise ValueError("Aware retrieval time required")
        rows = sorted(
            (
                r
                for r in self._read()
                if r.status == "approved"
                and r.environment == scope.environment
                and r.workload_id == scope.workload_id
                and r.cluster_ref == scope.cluster_ref
                and r.workload_ref == scope.workload_ref
                and r.created_at <= now < r.expires_at
            ),
            key=lambda r: r.identity,
        )[:limit]
        return MemorySnapshot(
            digest([r.model_dump(mode="json") for r in rows]),
            tuple(r.identity for r in rows),
            tuple(sorted({c for r in rows for c in r.advice_codes})),
        )


def observed_scope(workload_id: str) -> MemoryScope:
    """Resolve an operator's fixed alias through the gateway, never a supplied UID.

    Example: a Deployment recreated with the same name has a different UID. Its
    SHA256 workload_ref therefore cannot retrieve advice for the deleted object.
    """
    from market_explorer.ops_client import OpsClient
    from market_explorer.result_models import verify_incident_evidence

    client = OpsClient.from_env()
    if workload_id not in client.target.workloads:
        raise ValueError("Workload outside approved scope")
    observation = client.call("get_deployment_details", {"workload_id": workload_id})
    if not isinstance(observation, dict):
        raise ValueError("Verified current workload evidence required")
    verify_incident_evidence(observation)
    identity = observation.get("target", {})
    if observation.get("state") != "connected" or identity != client.target.safe_identity(
        verified=True
    ):
        raise ValueError("Verified current workload evidence required")
    try:
        stamp = datetime.fromisoformat(observation["observed_at"].replace("Z", "+00:00"))
        fresh = stamp.tzinfo is not None and 0 <= (datetime.now(UTC) - stamp).total_seconds() <= 120
        data = observation["data"]
        uid = data["uid"]
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("Verified current workload evidence required") from None
    if (
        not fresh
        or data.get("name") != workload_id
        or not isinstance(uid, str)
        or not re.fullmatch(r"[A-Za-z0-9-]{1,128}", uid)
    ):
        raise ValueError("Verified current workload evidence required")
    return MemoryScope(
        client.target.environment,
        workload_id,
        cluster_ref=client.target.cluster_ref,
        workload_ref=digest(uid),
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    propose = sub.add_parser("propose")
    propose.add_argument("--workload", required=True)
    propose.add_argument("--symptom", choices=sorted(SYMPTOMS), required=True)
    propose.add_argument("--advice", choices=sorted(ADVICE_CODES), required=True)
    propose.add_argument("--evidence", required=True)
    propose.add_argument("--expires", required=True)
    for action in ("review", "approve", "revoke", "delete"):
        cmd = sub.add_parser(action)
        cmd.add_argument("identity")
        if action in {"review", "approve"}:
            cmd.add_argument("--reviewer", required=True)
    args = parser.parse_args()
    store = MemoryStore(args.store)
    try:
        if args.command == "propose":
            row = store.propose(
                observed_scope(args.workload),
                symptom=args.symptom,
                advice_codes=[args.advice],
                evidence_refs=[args.evidence],
                expires_at=datetime.fromisoformat(args.expires),
            )
            print(row.identity)
        elif args.command in {"approve", "review"}:
            store.review(args.identity, reviewer=args.reviewer)
        elif args.command == "revoke":
            store.revoke(args.identity)
        else:
            store.delete(args.identity)
    except (ValueError, PermissionError, OSError):
        print("Memory operation rejected; no raw content exported")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
