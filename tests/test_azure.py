"""Controlled Azure CLI boundaries; no cloud provisioning or credentials used."""

import json
import runpy
import subprocess
from pathlib import Path

import pytest

M = runpy.run_path(str(Path("scripts/azure.py").resolve()))
Azure, AzureError = M["Azure"], M["AzureError"]
ENV = {
    "AZURE_SUBSCRIPTION_ID": "11111111-1111-1111-1111-111111111111",
    "AZURE_ENV_NAME": "sandbox",
    "AZURE_LOCATION": "uksouth",
    "AZURE_KUBERNETES_VERSION": "1.35.0",
    "AZURE_RESOURCE_GROUP": "bluecrest-sandbox",
    "AZURE_AKS_NAME": "aks-demo",
    "AZURE_CONTAINER_REGISTRY_NAME": "bluecrestdemo",
    "AZURE_CONTAINER_REGISTRY_ENDPOINT": "bluecrestdemo.azurecr.io",
}


def fake(args, **kwargs):
    if args[:3] == ["az", "account", "show"]:
        return json.dumps({"id": ENV["AZURE_SUBSCRIPTION_ID"], "state": "Enabled"})
    if args[:3] == ["az", "account", "get-access-token"]:
        return '{"accessToken":"never-export-this"}'
    if args[:3] == ["az", "group", "show"]:
        return json.dumps(
            {
                "tags": {
                    "owner": "azd-bluecrest-demo",
                    "environment": "sandbox",
                    "application": "bluecrest-market-explorer",
                }
            }
        )
    if args[0] == "az" and args[1] in ["aks", "acr"]:
        key = "AZURE_AKS_NAME" if args[1] == "aks" else "AZURE_CONTAINER_REGISTRY_NAME"
        resource_type = (
            "Microsoft.ContainerService/managedClusters"
            if args[1] == "aks"
            else "Microsoft.ContainerRegistry/registries"
        )
        return json.dumps(
            {
                "id": f"/subscriptions/{ENV['AZURE_SUBSCRIPTION_ID']}/resourceGroups/bluecrest-sandbox/providers/{resource_type}/{ENV[key]}",
                "name": ENV[key],
                "loginServer": ENV["AZURE_CONTAINER_REGISTRY_ENDPOINT"],
            }
        )
    raise AssertionError(args)


def test_valid_readonly_check_discards_credentials(tmp_path):
    azure = Azure(tmp_path, fake, ENV)
    assert "never-export" not in json.dumps(azure.check())


def test_wrong_subscription_stops_before_resources(tmp_path):
    def wrong(args, **kwargs):
        assert args == ["az", "account", "show", "-o", "json"]
        return '{"id":"other","state":"Enabled"}'

    with pytest.raises(AzureError, match="Wrong selected subscription"):
        Azure(tmp_path, wrong, ENV).check()


@pytest.mark.parametrize("kind", ["owner", "environment", "application"])
def test_wrong_ownership_never_reaches_deployment(tmp_path, kind):
    def wrong(args, **kwargs):
        body = fake(args, **kwargs)
        if args[:3] == ["az", "group", "show"]:
            data = json.loads(body)
            data["tags"][kind] = "foreign"
            return json.dumps(data)
        return body

    with pytest.raises(AzureError, match="tags mismatch"):
        Azure(tmp_path, wrong, ENV).check()


@pytest.mark.parametrize(
    "key,value",
    [
        ("AZURE_ENV_NAME", "../foreign"),
        ("AZURE_RESOURCE_GROUP", "foreign"),
        ("AZURE_CONTAINER_REGISTRY_ENDPOINT", "attacker.example"),
    ],
)
def test_configuration_scope_rejection(tmp_path, key, value):
    with pytest.raises(AzureError):
        Azure(
            tmp_path,
            lambda *a, **k: pytest.fail("No CLI before scope validation"),
            {**ENV, key: value},
        ).check()


def test_missing_configuration_and_cloud_optin_never_call_cli(tmp_path):
    azure = Azure(tmp_path, lambda *a, **k: pytest.fail("No CLI"), {})
    with pytest.raises(AzureError, match="Missing configuration"):
        azure.check()
    for method in [azure.deploy, azure.down]:
        with pytest.raises(AzureError, match="disabled"):
            method()


@pytest.mark.parametrize(
    "failure,expected",
    [(FileNotFoundError(), "Missing executable"), (subprocess.TimeoutExpired("az", 1), "timeout")],
)
def test_executable_and_timeout_errors(monkeypatch, failure, expected):
    def fail(*args, **kwargs):
        raise failure

    monkeypatch.setattr(M["subprocess"], "run", fail)
    with pytest.raises(AzureError, match=expected):
        M["execute"](["az"], timeout=1)


def test_permission_or_auth_failure_is_nonzero_and_sanitized(monkeypatch):
    monkeypatch.setattr(
        M["subprocess"],
        "run",
        lambda *a, **k: subprocess.CompletedProcess(a, 7, "", "credential-secret"),
    )
    with pytest.raises(AzureError, match="exit 7") as error:
        M["execute"](["az"])
    assert "credential-secret" not in str(error.value)


def test_malformed_resource_output(tmp_path):
    with pytest.raises(AzureError, match="malformed JSON"):
        Azure(tmp_path, lambda *a, **k: "not-json", ENV).check()


def test_unsupported_tool_version(tmp_path):
    def command(args, **kwargs):
        return '{"azure-cli":"0.1.0"}'

    with pytest.raises(AzureError, match="Unsupported az"):
        Azure(tmp_path, command, ENV).doctor()


def test_wrong_registry_resource_id_stops_check(tmp_path):
    def foreign(args, **kwargs):
        value = fake(args, **kwargs)
        if args[:3] == ["az", "acr", "show"]:
            data = json.loads(value)
            data["id"] = "/subscriptions/foreign/resourceGroups/foreign/acr"
            return json.dumps(data)
        return value

    with pytest.raises(AzureError, match="outside selected sandbox"):
        Azure(tmp_path, foreign, ENV).check()


def test_verify_rejects_wrong_cluster_endpoint_before_rollout(tmp_path, monkeypatch):
    azure = Azure(tmp_path, fake, ENV)
    azure.kubeconfig.touch()
    monkeypatch.setattr(azure, "check", lambda: {})
    monkeypatch.setattr(azure, "az", lambda *args: {"fqdn": "intended.example"})
    monkeypatch.setattr(
        azure,
        "run",
        lambda *args, **kwargs: json.dumps(
            {"clusters": [{"cluster": {"server": "https://foreign.example"}}]}
        ),
    )
    monkeypatch.setattr(
        azure, "kube", lambda *args: pytest.fail("Foreign cluster must not be queried")
    )
    with pytest.raises(AzureError, match="endpoint differs"):
        azure.verify()


@pytest.mark.parametrize("version", ["2.74.01", "12.74.0", "2.74.0.1"])
def test_version_prefix_is_not_supported(tmp_path, version):
    with pytest.raises(AzureError, match="Unsupported az"):
        Azure(tmp_path, lambda *a, **k: json.dumps({"azure-cli": version}), ENV).doctor()


def test_partial_cleanup_needs_no_child_resources(tmp_path):
    calls = []
    env = {
        k: v
        for k, v in ENV.items()
        if k in ["AZURE_SUBSCRIPTION_ID", "AZURE_ENV_NAME", "AZURE_RESOURCE_GROUP"]
    }
    env.update(BLUECREST_ENABLE_AZURE="1", BLUECREST_AZURE_DELETE_ENV="sandbox")

    def command(args, **kwargs):
        calls.append(args)
        if args[:3] == ["az", "group", "exists"]:
            return "true"
        if args[:3] == ["az", "group", "delete"]:
            return ""
        assert args[1] not in ["aks", "acr"]
        return fake(args, **kwargs)

    assert Azure(tmp_path, command, env).down()["outcome"] == "passed"
    assert calls[-1][:3] == ["az", "group", "delete"]


def test_absent_owned_environment_cleanup_is_idempotent(tmp_path):
    def command(args, **kwargs):
        if args[:3] == ["az", "group", "exists"]:
            return "false"
        assert args[:3] != ["az", "group", "delete"]
        return fake(args, **kwargs)

    result = Azure(
        tmp_path,
        command,
        {**ENV, "BLUECREST_ENABLE_AZURE": "1", "BLUECREST_AZURE_DELETE_ENV": "sandbox"},
    ).down()
    assert "already absent" in result["scope"]


@pytest.mark.parametrize("mode", ["success", "wrong-image", "helm-failure", "browser-failure"])
def test_production_deploy_build_helm_observation_and_browser_agree(tmp_path, monkeypatch, mode):
    import contextlib

    sha = "a" * 40
    image = ENV["AZURE_CONTAINER_REGISTRY_ENDPOINT"] + "/market-explorer:" + sha
    calls = []

    def command(args, **kwargs):
        calls.append(args)
        if args[:3] == ["git", "status", "--porcelain"]:
            return ""
        if args[:3] == ["git", "rev-parse", "HEAD"]:
            return sha
        if args[:3] == ["az", "aks", "get-credentials"]:
            (tmp_path / ".local/azure/kubeconfig").touch()
            return ""
        if args[0] == "helm" and mode == "helm-failure":
            raise AzureError("helm failed exit 1")
        if args[0] == "uv" and mode == "browser-failure":
            raise AzureError("browser failed exit 1")
        if args[:3] == ["az", "acr", "build"] or args[0] in ["helm", "uv"]:
            return ""
        if args[0] == "kubectl":
            if "view" in args:
                return json.dumps(
                    {"clusters": [{"cluster": {"server": "https://correct.example"}}]}
                )
            if "get" in args:
                return json.dumps(
                    {
                        "spec": {
                            "template": {
                                "spec": {
                                    "containers": [
                                        {
                                            "image": (
                                                image
                                                if mode != "wrong-image"
                                                else image + "foreign"
                                            )
                                        }
                                    ]
                                }
                            }
                        },
                        "status": {"updatedReplicas": 1, "availableReplicas": 1},
                    }
                )
            return ""
        result = fake(args, **kwargs)
        if args[:3] == ["az", "aks", "show"]:
            body = json.loads(result)
            body["fqdn"] = "correct.example"
            return json.dumps(body)
        return result

    azure = Azure(tmp_path, command, {**ENV, "BLUECREST_ENABLE_AZURE": "1"})
    monkeypatch.setattr(azure, "doctor", lambda: {})

    @contextlib.contextmanager
    def forward():
        yield "http://127.0.0.1:34567"

    monkeypatch.setattr(azure, "forward", forward)
    if mode != "success":
        with pytest.raises(AzureError):
            azure.deploy()
        if mode == "helm-failure":
            assert not any(c[0] == "kubectl" for c in calls)
        return
    assert azure.deploy()["image"] == image
    build = next(c for c in calls if c[:3] == ["az", "acr", "build"])
    helm = next(c for c in calls if c[0] == "helm")
    browser = next(c for c in calls if c[0] == "uv")
    assert "market-explorer:" + sha in build
    assert "image.tag=" + sha in helm
    assert (
        "image.repository=" + ENV["AZURE_CONTAINER_REGISTRY_ENDPOINT"] + "/market-explorer" in helm
    )
    assert browser[browser.index("--url") + 1] == "http://127.0.0.1:34567"
    assert "--expect-unavailable" in browser
