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
