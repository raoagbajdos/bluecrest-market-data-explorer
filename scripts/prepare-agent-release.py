"""Prepare reviewed package resources explicitly; never called by an optimiser.

Default output is an unpromoted local proposal. --write-reviewed-resources is a
local development action requiring source review/commit, not enterprise approval
or a mechanism to alter a running process. Immutable images are the rollback unit.
"""

import argparse
import json
import shutil
from pathlib import Path

from market_explorer.agent_release import (
    TOOLS,
    Asset,
    ReleaseManifest,
    content_digest,
    implementation_digests,
)
from market_explorer.budget import Limits
from market_explorer.result_models import IncidentReport, MarketAnalysis

ROOT = Path(__file__).resolve().parents[1]
RESOURCES = ROOT / "src/market_explorer/resources"


def prepare(role: str, version: str, strategy: str, resource_root: Path) -> dict:
    from market_explorer.judge import Grade

    schema = {"market": MarketAnalysis, "operations": IncidentReport, "judge": Grade}[role]
    path = f"schemas/{role}-v2.json"
    (resource_root / path).parent.mkdir(parents=True, exist_ok=True)
    (resource_root / path).write_text(json.dumps(schema.model_json_schema(), indent=2) + "\n")

    def asset(path: str, encoding: str = "json") -> dict:
        raw = (resource_root / path).read_bytes()
        value = json.loads(raw) if encoding == "json" else raw
        return Asset(path=path, encoding=encoding, digest=content_digest(value)).model_dump()

    manifest = ReleaseManifest(
        schema_version="1",
        release_id=f"{role}-{version}",
        role=role,
        version=version,
        prompt=asset(f"prompts/{role}-v1.txt", "text"),
        tool_contract=asset(f"contracts/{role}-v2.json"),
        result_schema=asset(path),
        provider={
            "provider": "openai",
            "model": "gpt-4.1-mini",
            "allowed_models": ["gpt-4.1-mini"],
            "allowed_base_urls": ["https://api.openai.com/v1"],
            "max_output_tokens": 400 if role == "judge" else 600,
        },
        budget=vars(Limits()),
        memory_policy=asset("policies/memory-v1.json"),
        data_release_policy=asset("policies/data-release-v1.json"),
        capabilities=sorted(TOOLS[role]),
        implementation_digests=implementation_digests(role),
        strategy=strategy,
        rubric=asset("rubrics/quality-v1.json") if role == "judge" else None,
    )
    return manifest.model_dump()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-reviewed-resources", action="store_true")
    args = parser.parse_args()
    resource_root = (
        RESOURCES if args.write_reviewed_resources else ROOT / ".local/release-proposals/resources"
    )
    if not args.write_reviewed_resources:
        # A proposal contains its own schema/assets. Preparing it must not alter
        # the installed/incumbent release, even if the schema has changed.
        shutil.copytree(RESOURCES, resource_root, dirs_exist_ok=True)
    for role in ("market", "operations", "judge"):
        body = prepare(role, "1.0.0", "baseline", resource_root)
        destination = resource_root / "releases"
        destination.mkdir(parents=True, exist_ok=True)
        path = destination / f"{role}-1.0.0.json"
        path.write_text(json.dumps(body, indent=2) + "\n")
        print(f"Prepared {role}: {content_digest(body)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
