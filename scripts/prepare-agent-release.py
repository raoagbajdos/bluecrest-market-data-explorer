"""Prepare reviewed package resources explicitly; never called by an optimiser.

Default output is an unpromoted local proposal. --write-reviewed-resources is a
local development action requiring source review/commit, not enterprise approval
or a mechanism to alter a running process. Immutable images are the rollback unit.
"""

import argparse
import json
import re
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
    path = f"schemas/{role}-v3.json"
    schema_path = resource_root / path
    definition = schema.model_json_schema()
    if schema_path.exists():
        # Existing manifests reference this shared asset. A changed schema needs
        # its own reviewed asset version instead of rewriting their dependency.
        if json.loads(schema_path.read_text()) != definition:
            raise ValueError("A changed result schema needs a new reviewed schema asset")
    else:
        schema_path.parent.mkdir(parents=True, exist_ok=True)
        schema_path.write_text(json.dumps(definition, indent=2) + "\n")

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
        tool_contract=asset(f"contracts/{role}-v3.json"),
        result_schema=asset(path),
        provider={
            "provider": "openai",
            "model": "gpt-4.1-mini",
            "allowed_models": ["gpt-4.1-mini"],
            "allowed_base_urls": ["https://api.openai.com/v1"],
            "max_output_tokens": 400 if role == "judge" else 600,
        },
        budget=vars(Limits()),
        memory_policy=asset("policies/memory-v2.json"),
        data_release_policy=asset("policies/data-release-v2.json"),
        capabilities=sorted(TOOLS[role]),
        implementation_digests=implementation_digests(role),
        strategy=strategy,
        rubric=asset("rubrics/quality-v1.json") if role == "judge" else None,
    )
    return manifest.model_dump()


def version_argument(value: str) -> str:
    """Validate before using a version in a filename or preparing any resources."""
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", value):
        raise argparse.ArgumentTypeError("Use a numeric major.minor.patch version")
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=version_argument, required=True)
    parser.add_argument("--write-reviewed-resources", action="store_true")
    args = parser.parse_args()
    resource_root = (
        RESOURCES if args.write_reviewed_resources else ROOT / ".local/release-proposals/resources"
    )
    roles = ("market", "operations", "judge")
    names = [f"{role}-{args.version}.json" for role in roles]
    try:
        # Reusing an identifier would give different bytes the same reviewed
        # version. Refuse both existing package releases and earlier proposals.
        if any(
            (root / "releases" / name).exists()
            for root in (RESOURCES, resource_root)
            for name in names
        ):
            raise ValueError("Choose a new release version")
        if not args.write_reviewed_resources:
            # A proposal contains its own schema/assets. Preparing it must not alter
            # the installed/incumbent release, even if the schema has changed.
            shutil.copytree(RESOURCES, resource_root, dirs_exist_ok=True)
        # Validate every role before publishing any manifest. A rejected schema
        # must not leave a partly prepared set advertised as a complete release.
        bodies = {role: prepare(role, args.version, "baseline", resource_root) for role in roles}
        destination = resource_root / "releases"
        destination.mkdir(parents=True, exist_ok=True)
        for role, body in bodies.items():
            path = destination / f"{role}-{args.version}.json"
            with path.open("x") as handle:
                handle.write(json.dumps(body, indent=2) + "\n")
            print(f"Prepared {role}: {content_digest(body)}")
    except (OSError, ValueError):
        print("Release preparation failed: use a new version and compatible reviewed assets")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
