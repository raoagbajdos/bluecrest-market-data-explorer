"""Release tampering and package boundaries, with no provider/cluster credentials."""

import json
import os
import shutil
import subprocess
import venv
from importlib.resources import files
from pathlib import Path

import pytest
from openai import AsyncOpenAI

from market_explorer.agent_release import content_digest, load_release, safe_resolved_model
from market_explorer.budget import Limits


@pytest.mark.parametrize("role", ["market", "operations", "judge"])
def test_packaged_release_loads_without_git(role, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    release = load_release(role, validate_environment=False)
    assert release.identity()["release_digest"] == release.digest
    assert len(release.manifest.implementation_digests) >= 7


@pytest.fixture
def resource_copy(tmp_path):
    destination = tmp_path / "resources"
    shutil.copytree(files("market_explorer").joinpath("resources"), destination)
    return destination


def mutate_manifest(root, change):
    path = root / "releases/operations-1.0.0.json"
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
    client = AsyncOpenAI(api_key="fixture-only", base_url="https://unapproved.invalid/v1")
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
