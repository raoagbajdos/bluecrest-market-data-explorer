"""Controlled CLI identity observations, never a live kind acceptance claim."""

import json
import runpy
from pathlib import Path

import pytest

from market_explorer.targets import load_target

MODULE = runpy.run_path(str(Path("scripts/demo.py").resolve()))


@pytest.mark.parametrize("namespace_exists", [True, False])
def test_target_registry_uses_observed_uid_and_server(tmp_path, namespace_exists):
    calls = []
    existing = namespace_exists

    def runner(arguments, **kwargs):
        nonlocal existing
        calls.append(arguments)
        assert arguments[:5] == [
            "kubectl",
            "--kubeconfig",
            str(tmp_path / ".local/demo/kubeconfig"),
            "--context",
            "kind-bluecrest-demo",
        ]
        rest = arguments[5:]
        if rest[:3] == ["get", "namespace", "bluecrest"]:
            return json.dumps({"metadata": {"uid": "observed-namespace"}}) if existing else ""
        if rest == ["create", "namespace", "bluecrest"]:
            existing = True
            return ""
        if rest[:3] == ["config", "view", "--minify"]:
            assert "--raw" not in rest
            return "https://127.0.0.1:6443"
        raise AssertionError(rest)

    demo = MODULE["Demo"](tmp_path, runner)
    path = demo.register_target({"cluster_uid": "observed-cluster"})
    target = load_target({"OPS_TARGET_REGISTRY": str(path)})
    assert target.namespace_uid == "observed-namespace"
    assert target.cluster_uid == "observed-cluster"
    assert target.api_server == "https://127.0.0.1:6443"
    assert target.configured
    assert path.stat().st_mode & 0o777 == 0o600
    created = [call for call in calls if call[-3:] == ["create", "namespace", "bluecrest"]]
    assert len(created) == (0 if namespace_exists else 1)


@pytest.mark.parametrize("failure", ["observation", "empty_uid", "insecure_server"])
def test_invalid_identity_never_creates_a_registry(tmp_path, failure):
    def runner(arguments, **kwargs):
        rest = arguments[5:]
        if failure == "observation":
            raise MODULE["DemoError"]("Identity API unavailable")
        if rest[:3] == ["get", "namespace", "bluecrest"]:
            return json.dumps(
                {"metadata": {"uid": "" if failure == "empty_uid" else "observed-namespace"}}
            )
        return "http://wrong.example" if failure == "insecure_server" else "https://127.0.0.1:6443"

    demo = MODULE["Demo"](tmp_path, runner)
    with pytest.raises((MODULE["DemoError"], ValueError)):
        demo.register_target({"cluster_uid": "observed-cluster"})
    assert not (demo.directory / "target-registry.json").exists()
