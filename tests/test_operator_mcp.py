"""Configuration and credential construction checks; no live cluster claims."""

import importlib.util
import json
import tomllib
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_script(name):
    spec = importlib.util.spec_from_file_location(
        name.replace("-", "_"), ROOT / "scripts" / f"{name}.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_reviewer_config_has_no_administrator_credentials():
    module = load_script("lens-reviewer")
    config = module.reviewer_config("https://127.0.0.1:6443", "public-ca", "fixture-token")
    assert config["users"] == [{"name": "lens-reviewer", "user": {"token": "fixture-token"}}]
    assert config["contexts"][0]["context"]["namespace"] == "bluecrest"
    assert config["current-context"] == "kind-bluecrest-demo"
    for server, ca, token in [
        ("http://unsafe", "ca", "token"),
        ("https://safe", "", "token"),
        ("https://safe", "ca", ""),
    ]:
        with pytest.raises(ValueError):
            module.reviewer_config(server, ca, token)


def test_reviewer_role_is_namespace_read_only():
    resources = list(yaml.safe_load_all((ROOT / "infra/rbac/lens-reviewer.yaml").read_text()))
    role = next(resource for resource in resources if resource["kind"] == "Role")
    assert all(resource["metadata"]["namespace"] == "bluecrest" for resource in resources)
    actual = {
        (group, resource, verb)
        for rule in role["rules"]
        for group in rule["apiGroups"]
        for resource in rule["resources"]
        for verb in rule["verbs"]
    }
    expected = {
        (group, resource, verb)
        for group, names in [
            ("", ["pods", "services", "endpoints", "events"]),
            ("apps", ["deployments", "replicasets"]),
        ]
        for resource in names
        for verb in ["get", "list", "watch"]
    }
    assert actual == expected
    account = next(resource for resource in resources if resource["kind"] == "ServiceAccount")
    assert account["automountServiceAccountToken"] is False


def test_operator_templates_match_verified_restricted_surface():
    code = json.loads((ROOT / "configs/mcp/vscode.operator.example.json").read_text())["servers"]
    codex = tomllib.loads((ROOT / "configs/mcp/codex.operator.example.toml").read_text())[
        "mcp_servers"
    ]
    for name in code:
        assert code[name]["args"] == codex[name]["args"]
        assert codex[name]["enabled"] is False
    azure_args = code["azureGuidance"]["args"]
    tools = [azure_args[i + 1] for i, argument in enumerate(azure_args) if argument == "--tool"]
    assert set(tools) == {
        "get_azure_bestpractices_get",
        "get_azure_bestpractices_ai_app",
        "azureterraformbestpractices_get",
    }
    assert "--read-only" in azure_args and "--disable-proxy-tools" in azure_args
    assert code["aksOperator"]["args"] == [
        "--access-level",
        "readonly",
        "--enabled-components",
        "kubectl",
        "--allow-namespaces",
        "bluecrest",
        "--timeout",
        "15",
    ]
    assert "lens-reviewer.kubeconfig" in code["aksOperator"]["env"]["KUBECONFIG"]


def test_pins_are_official_immutable_release_assets():
    pins = json.loads((ROOT / "configs/mcp/operator-pins.json").read_text())
    for name, prefix in [
        ("azure", "https://github.com/microsoft/mcp/releases/download/Azure.Mcp.Server-3.0.3/"),
        ("aks", "https://github.com/Azure/aks-mcp/releases/download/v0.0.22/"),
    ]:
        assert pins[name]["url"].startswith(prefix)
        assert len(pins[name]["sha256"]) == 64
        assert all(character in "0123456789abcdef" for character in pins[name]["sha256"])


@pytest.mark.parametrize("unexpected_permission", [False, True])
def test_reviewer_writes_private_credential_and_removes_it_on_failed_denial(
    monkeypatch, tmp_path, unexpected_permission
):
    import subprocess

    module = load_script("lens-reviewer")
    monkeypatch.setattr(module, "ROOT", tmp_path)
    (tmp_path / ".local").mkdir()
    calls = []

    def operator(arguments, env):
        calls.append(arguments)
        assert env["KUBECONFIG"] == str(tmp_path / ".local/demo/kubeconfig")
        if "assert-owned" in arguments or "apply" in arguments:
            return ""
        context_index = arguments.index("--context")
        assert arguments[context_index + 1] == "kind-bluecrest-demo"
        assert "--request-timeout=10s" in arguments
        if "view" in arguments:
            assert "--raw" not in arguments
            return json.dumps(
                {
                    "clusters": [{"cluster": {"server": "https://127.0.0.1:6443"}}],
                    "users": [{"user": {"client-key-data": "never-copy-this"}}],
                }
            )
        if "configmap" in arguments:
            return json.dumps({"data": {"ca.crt": "fixture-public-ca"}})
        if "token" in arguments:
            assert "--duration=1h" in arguments
            return "fixture-short-lived-token"
        if "can-i" in arguments:
            return "yes"
        raise AssertionError(arguments)

    monkeypatch.setattr(module, "run", operator)
    denied_calls = []

    def deny(arguments, **kwargs):
        denied_calls.append(arguments)
        assert arguments[1:3] == ["--kubeconfig", str(tmp_path / ".local/lens-reviewer.kubeconfig")]
        return subprocess.CompletedProcess(
            arguments,
            0 if unexpected_permission else 1,
            stdout="yes\n" if unexpected_permission else "no\n",
            stderr="",
        )

    monkeypatch.setattr(module.subprocess, "run", deny)
    output = tmp_path / ".local/lens-reviewer.kubeconfig"
    if unexpected_permission:
        with pytest.raises(RuntimeError, match="denial"):
            module.main()
        assert not output.exists()
    else:
        module.main()
        assert output.stat().st_mode & 0o777 == 0o600
        assert "never-copy-this" not in output.read_text()
        assert json.loads(output.read_text())["users"][0]["user"] == {
            "token": "fixture-short-lived-token"
        }
        assert len(denied_calls) == 5
    assert "assert-owned" in calls[0]
