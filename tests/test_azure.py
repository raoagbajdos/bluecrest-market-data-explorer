"""Provider-mocked environment boundaries; never cloud acceptance evidence."""

import runpy
from pathlib import Path

import pytest

M = runpy.run_path(str(Path("scripts/azure.py").resolve()))
Azure, AzureError = M["Azure"], M["AzureError"]


@pytest.mark.parametrize("environment", ["dev", "uat", "prod"])
def test_environment_paths_and_state_isolated(tmp_path, environment):
    controller = Azure(tmp_path, env={}, environment=environment)
    assert controller.kubeconfig == tmp_path / ".local/azure" / environment / "kubeconfig"
    assert controller.env["TF_DATA_DIR"].endswith(environment + "/terraform-data")


@pytest.mark.parametrize("environment", [None, "test", "../prod", "production"])
def test_invalid_environment_rejected_before_commands(tmp_path, environment):
    with pytest.raises(AzureError, match="canonical"):
        Azure(tmp_path, env={}, environment=environment)


def test_mutation_missing_optin_never_calls_provider(tmp_path):
    def forbidden(*args, **kwargs):
        pytest.fail("No cloud command may run")

    c = Azure(tmp_path, forbidden, {}, environment="prod")
    for action in (c.provision, c.deploy, c.down):
        with pytest.raises(AzureError):
            action()


def test_same_environment_operations_conflict_but_other_environment_does_not(tmp_path):
    first = Azure(tmp_path, env={}, environment="dev")
    second = Azure(tmp_path, env={}, environment="dev")
    other = Azure(tmp_path, env={}, environment="uat")
    with first.locked():
        with pytest.raises(AzureError, match="active operation"):
            with second.locked():
                pass
        with other.locked():
            pass


def test_legacy_group_refused_before_mutation(tmp_path):
    import json

    config = {
        "AZURE_SUBSCRIPTION_ID": "1" * 36,
        "AZURE_TENANT_ID": "tenant",
        "AZURE_ENV_NAME": "dev",
        "AZURE_RESOURCE_GROUP": "bluecrest-dev",
    }
    calls = []

    def fake(args, **kwargs):
        calls.append(args)
        if args[1:3] == ["account", "show"]:
            return json.dumps({"id": "1" * 36, "tenantId": "tenant", "state": "Enabled"})
        if args[1:3] == ["account", "get-access-token"]:
            return "{}"
        if args[1:3] == ["group", "exists"]:
            return "true"
        return json.dumps(
            {
                "tags": {
                    "owner": "azd-bluecrest-demo",
                    "environment": "dev",
                    "application": "bluecrest-market-explorer",
                }
            }
        )

    c = Azure(tmp_path, fake, config, environment="dev")
    with pytest.raises(AzureError, match="tags mismatch"):
        c.auth_group(config, allow_absent=True)
    assert not any("delete" in x or "provision" in x for x in calls)


@pytest.mark.parametrize("output", ["not-json", "[]", '"token"'])
def test_provider_json_malformed_fails_closed(tmp_path, output):
    c = Azure(tmp_path, lambda *args, **kwargs: output, {}, environment="dev")
    with pytest.raises(AzureError, match="JSON"):
        c.json("az", "account", "show")


def test_execute_timeout_never_exports_provider_credentials(monkeypatch):
    import subprocess

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("az", 30, stderr="secret-token")

    monkeypatch.setattr(subprocess, "run", timeout)
    with pytest.raises(AzureError, match="timeout") as error:
        M["execute"](["az"])
    assert "secret-token" not in str(error.value)


def test_version_mismatch_fails_before_authentication(tmp_path):
    c = Azure(tmp_path, lambda *args, **kwargs: '{"azure-cli":"0.0.0"}', {}, environment="dev")
    with pytest.raises(AzureError, match="Unsupported az"):
        c.doctor()


def test_conflicting_selected_metadata_rejected(tmp_path):
    with pytest.raises(AzureError, match="conflicts"):
        Azure(tmp_path, env={"AZURE_ENV_NAME": "uat"}, environment="prod")


@pytest.mark.parametrize("namespace", ["bluecrest", "monitoring"])
def test_kubernetes_always_scopes_context_file_namespace(tmp_path, namespace):
    calls = []
    c = Azure(tmp_path, lambda args, **kw: calls.append((args, kw)) or "", {}, environment="uat")
    c.kube("get", "pods", namespace=namespace)
    args, kwargs = calls[0]
    assert args == [
        "kubectl",
        "--kubeconfig",
        str(c.kubeconfig),
        "--context",
        "bluecrest-uat",
        "-n",
        namespace,
        "get",
        "pods",
    ]
    assert kwargs["env"]["HELM_CONFIG_HOME"].endswith("uat/helm/config")


def test_manifests_credentials_private_and_removed_even_when_apply_fails(tmp_path):
    import json
    import stat

    def failing(args, **kwargs):
        path = Path(args[-1])
        assert stat.S_IMODE(path.stat().st_mode) == 0o600
        assert json.loads(path.read_text())["stringData"] == {"token": "secret"}
        assert "secret" not in " ".join(args)
        raise AzureError("blocked")

    c = Azure(tmp_path, failing, {}, environment="dev")
    with pytest.raises(AzureError):
        c.manifest(
            "auth",
            {
                "metadata": {"name": "auth", "namespace": "bluecrest"},
                "stringData": {"token": "secret"},
            },
        )
    assert not (c.directory / "auth.json").exists()


def test_prod_down_requires_additional_review_before_provider_teardown(tmp_path):
    c = Azure(
        tmp_path,
        env={"BLUECREST_ENABLE_AZURE": "1", "BLUECREST_AZURE_DELETE_ENV": "prod"},
        environment="prod",
    )
    c.config = lambda **kwargs: {"AZURE_ENV_NAME": "prod"}
    c.auth_group = lambda *args, **kwargs: False
    with pytest.raises(AzureError, match="separate explicit review"):
        c.down()


def test_authentication_wrong_tenant_stops_before_resource_reads(tmp_path):
    import json

    calls = []

    def provider(args, **kwargs):
        calls.append(args)
        return json.dumps({"id": "subscription", "state": "Enabled", "tenantId": "other"})

    c = Azure(tmp_path, provider, {}, environment="dev")
    with pytest.raises(AzureError, match="subscription"):
        c.auth_group({"AZURE_SUBSCRIPTION_ID": "subscription", "AZURE_TENANT_ID": "selected"})
    assert len(calls) == 1


def test_positive_dataplane_probe_has_no_api_credentials_and_finite_deadline(tmp_path):
    source = Path("scripts/azure.py").read_text()
    assert '"automountServiceAccountToken": False' in source
    assert '"activeDeadlineSeconds": 150' in source
    assert '"backoffLimit": 0' in source
    compile(M["ACCEPTANCE_SCRIPT"], "acceptance", "exec")
