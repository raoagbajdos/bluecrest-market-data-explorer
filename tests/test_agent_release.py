"""Release tampering and package boundaries, with no provider/cluster credentials."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import venv
from importlib.resources import files
from pathlib import Path

import httpx
import pytest
from openai import AsyncOpenAI

from market_explorer.agent_release import (
    CURRENT_RELEASE_VERSION,
    content_digest,
    load_release,
    safe_resolved_model,
)
from market_explorer.budget import Limits


@pytest.mark.parametrize("role", ["market", "operations", "judge"])
def test_packaged_release_loads_without_git(role, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    release = load_release(role, validate_environment=False)
    assert release.manifest.release_id == f"{role}-{CURRENT_RELEASE_VERSION}"
    assert release.identity()["release_digest"] == release.digest
    assert len(release.manifest.implementation_digests) >= 7


@pytest.fixture
def resource_copy(tmp_path):
    destination = tmp_path / "resources"
    shutil.copytree(files("market_explorer").joinpath("resources"), destination)
    return destination


def mutate_manifest(root, change):
    path = root / f"releases/operations-{CURRENT_RELEASE_VERSION}.json"
    body = json.loads(path.read_text())
    change(body)
    path.write_text(json.dumps(body))


def test_tampered_prompt_is_rejected_before_any_client(resource_copy):
    (resource_copy / "prompts/operations-v1.txt").write_text("Unreviewed instructions")
    with pytest.raises(ValueError, match="digest"):
        load_release("operations", resource_root=resource_copy)


@pytest.mark.parametrize(
    "change",
    [
        lambda m: m.update(unknown_field="sk-seeded-private-fixture"),
        lambda m: m["capabilities"].append("execute_shell"),
        lambda m: m["budget"].update(tool_calls=999),
        lambda m: m["implementation_digests"].update(**{"data_release.py": "0" * 64}),
    ],
)
def test_unknown_or_incompatible_manifests_are_rejected(resource_copy, change):
    mutate_manifest(resource_copy, change)
    with pytest.raises(ValueError):
        load_release("operations", resource_root=resource_copy)


def test_nested_mutation_cannot_retain_old_release_digest():
    release = load_release("operations")
    release.manifest.budget["tool_calls"] = 999
    with pytest.raises(ValueError, match="mutated"):
        release.identity()


def test_budget_and_actual_endpoint_are_enforced_before_dispatch():
    release = load_release("operations")
    with pytest.raises(ValueError, match="Budget"):
        release.validate_budget(Limits(tool_calls=99))

    def unexpected_request(request):
        raise AssertionError("Endpoint policy must reject before any HTTP dispatch")

    # A controlled transport makes this an offline policy test even when the
    # developer's shell configures a proxy. An accidental request fails the test.
    client = AsyncOpenAI(
        api_key="fixture-only",
        base_url="https://unapproved.invalid/v1",
        http_client=httpx.AsyncClient(transport=httpx.MockTransport(unexpected_request)),
    )
    from market_explorer.provider import SDKProvider

    provider = SDKProvider(release.prompt, client)
    try:
        with pytest.raises(ValueError, match="endpoint"):
            release.validate_provider(provider)
    finally:
        import asyncio

        asyncio.run(client.close())


def test_model_settings_and_prompt_changes_change_content_identity(resource_copy):
    original = load_release("operations", resource_root=resource_copy)
    path = resource_copy / "prompts/operations-v1.txt"
    path.write_text(path.read_text() + "Prefer deployment evidence first.\n")
    mutate_manifest(
        resource_copy, lambda m: m["prompt"].update(digest=content_digest(path.read_bytes()))
    )
    modified = load_release("operations", resource_root=resource_copy)
    assert original.digest != modified.digest
    assert safe_resolved_model("gpt-4.1-mini", "gpt-4.1-mini-sk-private") is None
    assert safe_resolved_model("gpt-4.1-mini", "gpt-4.1-mini-2025-04-14") is not None


def test_archived_release_cannot_advertise_reformatted_current_code():
    # The archived manifest stays available for audit and its matching old image.
    # Selecting its filename against newer implementation bytes must fail closed.
    with pytest.raises(ValueError, match="implementation fingerprint|hard tool permissions"):
        load_release("operations", "operations-1.0.0", validate_environment=False)


@pytest.fixture
def preparation_helper(resource_copy, tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "prepare_reviewed_release", Path("scripts/prepare-agent-release.py").resolve()
    )
    assert spec and spec.loader
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    # Exercise the actual CLI implementation against a copied package. Tests
    # never approve or replace the checkout's current manifests.
    monkeypatch.setattr(helper, "ROOT", tmp_path)
    monkeypatch.setattr(helper, "RESOURCES", resource_copy)
    return helper


@pytest.mark.parametrize("version", ["1.0.0", CURRENT_RELEASE_VERSION])
def test_preparation_cannot_overwrite_reviewed_versions(preparation_helper, monkeypatch, version):
    original = {p: p.read_bytes() for p in preparation_helper.RESOURCES.rglob("*") if p.is_file()}
    monkeypatch.setattr(
        sys,
        "argv",
        ["prepare-agent-release.py", "--version", version, "--write-reviewed-resources"],
    )
    assert preparation_helper.main() == 1
    assert all(path.read_bytes() == content for path, content in original.items())


def test_proposal_is_compatible_without_changing_the_installed_release(
    preparation_helper, monkeypatch
):
    original = {p: p.read_bytes() for p in preparation_helper.RESOURCES.rglob("*") if p.is_file()}
    monkeypatch.setattr(sys, "argv", ["prepare-agent-release.py", "--version", "2.0.4"])
    assert preparation_helper.main() == 0
    proposal = preparation_helper.ROOT / ".local/release-proposals/resources"
    for role in ("market", "operations", "judge"):
        candidate = load_release(
            role, f"{role}-2.0.4", resource_root=proposal, validate_environment=False
        )
        assert candidate.manifest.version == "2.0.4"
        assert not (preparation_helper.RESOURCES / f"releases/{role}-2.0.4.json").exists()
    assert all(path.read_bytes() == content for path, content in original.items())


def test_preparation_rejects_invalid_version_before_creating_a_proposal(
    preparation_helper, monkeypatch
):
    monkeypatch.setattr(sys, "argv", ["prepare-agent-release.py", "--version", "../outside"])
    with pytest.raises(SystemExit) as error:
        preparation_helper.main()
    assert error.value.code == 2
    assert not (preparation_helper.ROOT / ".local").exists()


def test_changed_shared_schema_cannot_publish_partial_reviewed_manifests(
    preparation_helper, monkeypatch
):
    path = preparation_helper.RESOURCES / "schemas/operations-v3.json"
    path.write_text('{"unreviewed_schema": true}')
    monkeypatch.setattr(
        sys,
        "argv",
        ["prepare-agent-release.py", "--version", "2.0.4", "--write-reviewed-resources"],
    )
    assert preparation_helper.main() == 1
    assert path.read_text() == '{"unreviewed_schema": true}'
    assert not list((preparation_helper.RESOURCES / "releases").glob("*-2.0.4.json"))


def test_release_resources_in_installed_wheel_outside_worktree(tmp_path):
    """A wheel's own Python files/resources must agree, without source PYTHONPATH.

    The second interpreter has no editable project link. Cached locked runtime
    dependencies are installed normally; neither .git nor the source directory
    selects its manifests. This catches missing Hatch package-data declarations.
    """
    project = Path.cwd()
    wheel_dir = tmp_path / "dist"
    subprocess.run(
        ["uv", "build", "--wheel", "--out-dir", str(wheel_dir)],
        check=True,
        timeout=120,
        capture_output=True,
    )
    wheels = list(wheel_dir.glob("*.whl"))
    assert len(wheels) == 1
    target = tmp_path / "installed"
    venv.EnvBuilder(with_pip=False).create(target)
    python = target / "bin/python"
    requirements = tmp_path / "runtime.txt"
    subprocess.run(
        [
            "uv",
            "export",
            "--locked",
            "--no-dev",
            "--no-hashes",
            "--no-emit-project",
            "--output-file",
            str(requirements),
        ],
        check=True,
        timeout=30,
        capture_output=True,
    )
    subprocess.run(
        ["uv", "pip", "sync", "--python", str(python), str(requirements)],
        check=True,
        timeout=120,
        capture_output=True,
    )
    subprocess.run(
        ["uv", "pip", "install", "--python", str(python), "--no-deps", str(wheels[0])],
        check=True,
        timeout=30,
        capture_output=True,
    )
    code = "from market_explorer.agent_release import current_release_identities; import market_explorer,json; print(json.dumps({'file':market_explorer.__file__,'releases':current_release_identities()}))"
    environment = {**os.environ, "PYTHONPATH": ""}
    environment.pop("AGENT_BUILD_RECORD", None)
    result = subprocess.run(
        [str(python), "-c", code],
        cwd=tmp_path,
        env=environment,
        check=True,
        timeout=30,
        capture_output=True,
        text=True,
    )
    body = json.loads(result.stdout)
    assert str(project / "src") not in body["file"]
    assert str(target) in body["file"]
    assert set(body["releases"]) == {"market", "operations", "judge"}
