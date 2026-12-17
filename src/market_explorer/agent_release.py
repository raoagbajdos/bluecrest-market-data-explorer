"""Verified, packaged agent configuration; configuration never grants permission.

Worked example: changing a prompt's final newline changes its SHA-256 asset
fingerprint. The reviewed manifest must be updated too. Its canonical digest then
changes, while the separately recorded build commit identifies executable code.
There is no self-referential Git SHA inside a manifest that contains itself.
"""

import hashlib
import json
import os
import re
from dataclasses import dataclass
from datetime import date
from importlib.resources import files
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from market_explorer.budget import Limits

Role = Literal["market", "operations", "judge"]
# Release selection is reviewed configuration. Breaking target/schema changes
# receive a major release; both historical 1.0.x resource sets remain immutable.
CURRENT_RELEASE_VERSION = "2.0.1"
SHA = r"^[0-9a-f]{64}$"
MEMORY_POLICY = json.loads(
    files("market_explorer").joinpath("resources/policies/memory-v2.json").read_text()
)

TOOLS = {
    "judge": set(),
    "market": {"describe_dataset", "calculate_metrics", "compare_symbols"},
    "operations": {
        "get_deployment_details",
        "get_pod_details",
        "get_recent_events",
        "get_recent_logs",
        "get_metric_series",
        "get_active_alerts",
        "get_rollout_status",
        "get_endpoints",
        "get_termination_summaries",
        "get_pod_conditions",
        "get_recovery_proposals",
    },
}


def content_digest(value: Any) -> str:
    """Canonical JSON binds meaning, rather than indentation or dictionary order."""
    raw = (
        value
        if isinstance(value, bytes)
        else json.dumps(value, sort_keys=True, allow_nan=False).encode()
    )
    return hashlib.sha256(raw).hexdigest()


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True, allow_inf_nan=False)


class Asset(Strict):
    path: str
    digest: str = Field(pattern=SHA)
    encoding: Literal["text", "json"] = "json"


class ProviderPolicy(Strict):
    provider: Literal["openai"] = "openai"
    model: str = Field(min_length=1, max_length=200, pattern=r"^[A-Za-z0-9._:/-]+$")
    allowed_models: list[str] = Field(min_length=1, max_length=8)
    allowed_base_urls: list[str] = Field(default_factory=lambda: ["https://api.openai.com/v1"])
    max_output_tokens: int = Field(ge=1, le=600)


class ReleaseManifest(Strict):
    schema_version: Literal["1"]
    release_id: str = Field(pattern=r"^(market|operations|judge)-\d+\.\d+\.\d+$")
    role: Role
    version: str = Field(pattern=r"^\d+\.\d+\.\d+$")
    prompt: Asset
    tool_contract: Asset
    result_schema: Asset
    provider: ProviderPolicy
    budget: dict[str, int | float]
    memory_policy: Asset
    data_release_policy: Asset
    capabilities: list[str]
    rubric: Asset | None = None
    implementation_digests: dict[str, str]
    strategy: Literal["baseline", "deployment_events", "metrics_first"]


class ReleaseIdentity(Strict):
    role: Role
    release_id: str
    version: str
    release_digest: str = Field(pattern=SHA)
    prompt_digest: str = Field(pattern=SHA)
    tool_contract_digest: str = Field(pattern=SHA)
    result_schema: str
    data_release_policy_digest: str = Field(pattern=SHA)
    memory_policy_digest: str = Field(pattern=SHA)
    requested_model: str
    resolved_model: str | None = None
    rubric_digest: str | None = Field(default=None, pattern=SHA)


@dataclass(frozen=True)
class ReleasedAgent:
    manifest: ReleaseManifest
    digest: str
    prompt: str
    contract: dict[str, Any]

    def assert_intact(self) -> None:
        # Frozen dataclasses do not recursively freeze nested JSON dictionaries.
        # Rechecking content prevents a caller from mutating a loaded contract
        # and continuing to advertise its previous digest.
        if (
            content_digest(self.manifest.model_dump()) != self.digest
            or content_digest(self.contract) != self.manifest.tool_contract.digest
        ):
            raise ValueError("Loaded release was mutated")

    def identity(
        self, resolved_model: str | None = None, requested_model: str | None = None
    ) -> dict[str, Any]:
        self.assert_intact()
        m = self.manifest
        return ReleaseIdentity(
            role=m.role,
            release_id=m.release_id,
            version=m.version,
            release_digest=self.digest,
            prompt_digest=m.prompt.digest,
            tool_contract_digest=m.tool_contract.digest,
            result_schema=m.result_schema.path,
            data_release_policy_digest=m.data_release_policy.digest,
            memory_policy_digest=m.memory_policy.digest,
            requested_model=requested_model or m.provider.model,
            rubric_digest=m.rubric.digest if m.rubric else None,
            resolved_model=resolved_model,
        ).model_dump()

    def validate_budget(self, limits: Limits) -> None:
        # A caller can reduce its allowance, including to zero, but cannot buy
        # extra capability by constructing a larger per-run budget.
        self.assert_intact()
        for key, actual in vars(limits).items():
            if actual > self.manifest.budget[key]:
                raise ValueError("Budget exceeds approved release")

    def validate_provider(self, provider: Any) -> None:
        self.assert_intact()
        model = getattr(provider, "model", None)
        if model is not None and model not in self.manifest.provider.allowed_models:
            raise ValueError("Model override is outside approved release")
        if model is not None:
            instructions = getattr(provider, "instructions", None)
            if (
                instructions is not None
                and content_digest(instructions.encode()) != self.manifest.prompt.digest
            ):
                raise ValueError("Actual provider prompt differs from approved release")
            endpoint = str(getattr(getattr(provider, "client", None), "base_url", "")).rstrip("/")
            if endpoint not in self.manifest.provider.allowed_base_urls:
                raise ValueError("Actual SDK endpoint is outside approved release")
            output = getattr(provider, "max_output_tokens", None)
            if type(output) is not int or output < 1:
                raise ValueError("Invalid provider output budget")
            provider.max_output_tokens = min(output, self.manifest.provider.max_output_tokens)


def _resource(path: str, root: Path | None = None) -> bytes:
    parts = Path(path).parts
    if not parts or Path(path).is_absolute() or any(p in {"..", "."} for p in parts):
        raise ValueError("Invalid release resource identifier")
    resource = (
        root.joinpath(*parts) if root else files("market_explorer").joinpath("resources", *parts)
    )
    raw = resource.read_bytes()
    if len(raw) > 256000:
        raise ValueError("Release resource exceeds size budget")
    return raw


def _asset(asset: Asset, root: Path | None) -> Any:
    raw = _resource(asset.path, root)
    value = json.loads(raw) if asset.encoding == "json" else raw.decode()
    if content_digest(value if asset.encoding == "json" else raw) != asset.digest:
        raise ValueError("Release asset digest mismatch")
    return value


def load_release(
    role: Role = "operations",
    release_id: str | None = None,
    *,
    resource_root: Path | None = None,
    validate_environment: bool = True,
) -> ReleasedAgent:
    """Resolve only a reviewed packaged identifier; never a model-supplied path."""
    if role not in TOOLS:
        raise ValueError("Unsupported agent role")
    from market_explorer.data_release import POLICY_DIGEST
    from market_explorer.result_models import IncidentReport, MarketAnalysis

    selected = release_id or os.environ.get(
        f"{role.upper()}_AGENT_RELEASE", f"{role}-{CURRENT_RELEASE_VERSION}"
    )
    if not re.fullmatch(rf"{role}-\d+\.\d+\.\d+", selected):
        raise ValueError("Invalid role-specific release identifier")
    try:
        m = ReleaseManifest.model_validate_json(
            _resource(f"releases/{selected}.json", resource_root)
        )
    except ValueError:
        raise ValueError("Invalid release manifest contract") from None
    if m.role != role or m.release_id != selected or selected != f"{role}-{m.version}":
        raise ValueError("Release role/version mismatch")
    if role != "operations" and m.strategy != "baseline":
        raise ValueError("Unsupported role-specific strategy")
    if set(m.capabilities) != TOOLS[role] or len(m.capabilities) != len(TOOLS[role]):
        raise ValueError("Release cannot change hard tool permissions")
    if m.provider.model not in m.provider.allowed_models:
        raise ValueError("Default model is outside approved release")
    if set(m.budget) != set(vars(Limits())):
        raise ValueError("Release budget contract mismatch")
    Limits(**m.budget)
    if any(value > vars(Limits())[key] for key, value in m.budget.items()):
        raise ValueError("Release cannot relax hard budget ceilings")
    # These hashes bind executable bytes, so even formatting changes need a new
    # reviewed manifest. Selecting an archived version cannot bypass that check:
    # rollback requires its matching image/code, not just an older JSON filename.
    if m.implementation_digests != implementation_digests(role):
        raise ValueError("Release implementation fingerprint mismatch")
    prompt = _asset(m.prompt, resource_root)
    contract = _asset(m.tool_contract, resource_root)
    schema = _asset(m.result_schema, resource_root)
    protocol_tools = TOOLS[role] | ({"get_workload_health"} if role == "operations" else set())
    if (
        not isinstance(contract, dict)
        or set(contract) != {"version", "tools"}
        or {t.get("name") for t in contract.get("tools", [])} != protocol_tools
    ):
        raise ValueError("Unsupported MCP capabilities in release")
    if _asset(m.memory_policy, resource_root) != MEMORY_POLICY:
        raise ValueError("Unsupported memory policy semantics")
    _asset(m.data_release_policy, resource_root)
    if role == "judge":
        from market_explorer.judge import Grade

        if m.rubric is None:
            raise ValueError("Judge release needs a reviewed rubric")
        definition = _asset(m.rubric, resource_root)
        if definition.get("version") != "quality-v1":
            raise ValueError("Unsupported judge rubric")
        expected = Grade.model_json_schema()
    else:
        expected = (MarketAnalysis if role == "market" else IncidentReport).model_json_schema()
    if schema != expected or m.data_release_policy.digest != POLICY_DIGEST:
        raise ValueError("Release policy/result schema is incompatible with executable code")
    if (
        not isinstance(prompt, str)
        or not prompt.strip()
        or contract.get("version") != "bounded-tools-v3"
    ):
        raise ValueError("Unsupported prompt/tool contract")
    if validate_environment:
        model = os.environ.get("OPENAI_MODEL", m.provider.model)
        if model not in m.provider.allowed_models:
            raise ValueError("Model override is outside approved release")
        endpoint = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        if endpoint not in m.provider.allowed_base_urls:
            raise ValueError("Model endpoint is outside approved release")
    release = ReleasedAgent(m, content_digest(m.model_dump()), prompt, contract)
    validate_build_binding(release)
    return release


def verify_tool_contract(release: ReleasedAgent, tools: list[Any]) -> None:
    actual = {
        "version": "bounded-tools-v3",
        "tools": [
            {"name": t.name, "inputSchema": t.inputSchema}
            for t in sorted(tools, key=lambda t: t.name)
        ],
    }
    if content_digest(actual) != release.manifest.tool_contract.digest:
        raise ValueError("Discovered MCP schema differs from approved release")


def current_release_identities() -> dict[str, dict[str, Any]]:
    return {
        role: load_release(role, validate_environment=False).identity()
        for role in ("market", "operations", "judge")
    }


def implementation_digests(role: Role) -> dict[str, str]:
    """Pin policy code too: a JSON version label alone cannot freeze behaviour."""
    names = [
        "agent_release.py",
        "data_release.py",
        "agent_memory.py",
        "budget.py",
        "provider.py",
        "execution.py",
        "result_models.py",
        "targets.py",
        "sre.py",
        "metric_catalogue.py",
        "metrics.py",
    ]
    names += (
        ["agent.py", "market_mcp.py"]
        if role == "market"
        else (
            ["judge.py"]
            if role == "judge"
            else [
                "ops_agent.py",
                "ops_mcp.py",
                "ops_service.py",
                "ops_client.py",
                "ops_gateway.py",
                "investigation_job.py",
                "overnight.py",
            ]
        )
    )
    return {
        name: content_digest(files("market_explorer").joinpath(name).read_bytes())
        for name in sorted(names)
    }


def safe_resolved_model(requested: str, value: Any) -> str | None:
    """Only a known family/date identifier may enter exported provenance."""
    if value == requested:
        return requested
    if not isinstance(value, str) or not value.startswith(requested + "-"):
        return None
    suffix = value[len(requested) + 1 :]
    try:
        return (
            value
            if len(suffix) == 10 and date.fromisoformat(suffix).isoformat() == suffix
            else None
        )
    except ValueError:
        return None


def build_record(
    source_commit: str | None = None, image_digest: str | None = None
) -> dict[str, Any]:
    if source_commit is not None and not re.fullmatch(r"[0-9a-f]{40,64}", source_commit):
        raise ValueError("Invalid source commit binding")
    if image_digest is not None and not re.fullmatch(r"sha256:[0-9a-f]{64}", image_digest):
        raise ValueError("Invalid image digest binding")
    return {
        "schema_version": "1",
        "source_commit": source_commit,
        "image_digest": image_digest,
        "releases": current_release_identities(),
    }


def validate_build_binding(release: ReleasedAgent) -> dict[str, Any] | None:
    """Images bind reviewed resources after the source commit exists."""
    path = os.environ.get("AGENT_BUILD_RECORD")
    if not path:
        return None
    raw = Path(path).read_bytes()
    if len(raw) > 128000:
        raise ValueError("Build record exceeds size limit")
    record = json.loads(raw)
    if (
        set(record) != {"schema_version", "source_commit", "image_digest", "releases"}
        or record["schema_version"] != "1"
    ):
        raise ValueError("Invalid build record contract")
    if record["releases"].get(release.manifest.role) != release.identity():
        raise ValueError("Image/build release binding mismatch")
    configured = os.environ.get("APP_COMMIT_SHA", "unavailable")
    expected = configured if re.fullmatch(r"[0-9a-f]{40,64}", configured) else None
    if record["source_commit"] != expected:
        raise ValueError("Image/build source binding mismatch")
    return {"source_commit": record["source_commit"], "image_digest": record["image_digest"]}


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["inspect", "build-record", "promotion-record"])
    parser.add_argument("--role", choices=["market", "operations", "judge"], default="operations")
    parser.add_argument("--release")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--image-digest")
    parser.add_argument("--experiment", type=Path)
    parser.add_argument("--reviewer", choices=["local-reviewer", "demo-reviewer"])
    parser.add_argument("--approve", action="store_true")
    parser.add_argument("--acknowledge-simulation", action="store_true")
    args = parser.parse_args()
    try:
        if args.action == "inspect":
            body = load_release(args.role, args.release, validate_environment=False).identity()
        elif args.action == "build-record":
            sha = args.commit or os.environ.get("APP_COMMIT_SHA")
            body = build_record(None if sha in {None, "unavailable"} else sha, args.image_digest)
        else:
            if not args.approve or not args.reviewer or args.experiment is None:
                raise ValueError("Explicit local human review is required")
            raw = args.experiment.read_bytes()
            if len(raw) > 256000:
                raise ValueError("Experiment report exceeds size limit")
            experiment = json.loads(raw)
            if (
                experiment.get("promotion") != "human_review_required"
                or experiment.get("challenger_eligible") is not True
            ):
                raise ValueError("Experiment is not eligible for human review")
            if experiment.get("simulated") and not args.acknowledge_simulation:
                raise ValueError("Simulated results require explicit acknowledgement")
            body = {
                "schema_version": "1",
                "decision": "approved_for_local_review",
                "reviewer": args.reviewer,
                "experiment_digest": content_digest(experiment),
                "suggested_release_diff": experiment.get("suggested_release_diff"),
                "simulated": experiment.get("simulated"),
                "running_release_changed": False,
                "next_step": "Review and commit a compatible versioned manifest/image; no automatic deployment",
            }
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(body, indent=2) + "\n")
        else:
            print(json.dumps(body, indent=2))
        return 0
    except (ValueError, OSError, KeyError, TypeError):
        print("Release operation failed: invalid or incompatible reviewed configuration")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())


def provider_configuration(provider: Any) -> dict[str, Any]:
    """Fingerprint a scripted plan, never export its raw inputs or proposals."""
    plan = getattr(provider, "steps", None)
    kind = (
        "scripted_steps"
        if plan is not None
        else "sdk" if hasattr(provider, "model") else "scripted_policy"
    )
    return {
        "provider_kind": kind,
        "plan_digest": content_digest(plan) if plan is not None else None,
        "strategy": getattr(provider, "strategy", None),
        "model": getattr(provider, "model", None),
        "max_output_tokens": getattr(provider, "max_output_tokens", None),
    }
