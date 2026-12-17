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
    for action in (c.provision, c.deploy, c.down, c.verify, lambda: c.verify_dataplane("unused")):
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

    c = Azure(tmp_path, failing, {"BLUECREST_ENABLE_AZURE": "1"}, environment="dev")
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


def planned_controller(tmp_path):
    """Use local inert plan bytes: this exercises approvals, never a provider."""
    import hashlib
    import json
    import time

    calls = []

    def provider(args, **kwargs):
        calls.append(args)
        return json.dumps(owned_group_plan()) if "show" in args else ""

    c = Azure(
        tmp_path,
        provider,
        {"AZURE_SUBSCRIPTION_ID": "selected", "TF_VAR_name_suffix": "demo123"},
        environment="dev",
    )
    c.env.update(BLUECREST_AZURE_REVIEWED_PLAN=hashlib.sha256(b"mock-plan").hexdigest())
    c.backend_init = lambda: None
    path = c.directory / "provision.tfplan"
    path.write_bytes(b"mock-plan")
    metadata = {
        "environment": "dev",
        "operation": "provision",
        "plan_digest": c.env["BLUECREST_AZURE_REVIEWED_PLAN"],
        "binding": c.plan_binding(),
        "expires_at": time.time() + 1800,
    }
    record = c.directory / "provision-review.json"
    record.write_text(json.dumps(metadata))
    return c, path, record, calls


def test_apply_uses_exact_saved_plan_once_without_replanning(tmp_path):
    c, path, record, calls = planned_controller(tmp_path)
    c.apply_reviewed("provision")
    assert calls == [
        ["terraform", "-chdir=infra/terraform", "show", "-json", str(path)],
        ["terraform", "-chdir=infra/terraform", "apply", "-input=false", str(path)],
    ]
    assert not record.exists()
    with pytest.raises(AzureError, match="reviewed plan"):
        c.apply_reviewed("provision")
    assert len(calls) == 2


@pytest.mark.parametrize(
    "tamper", ["plan", "scope", "source", "expiry", "approval", "environment", "operation"]
)
def test_changed_review_plan_scope_source_or_expiry_never_applies(tmp_path, tamper):
    import json

    c, path, record, calls = planned_controller(tmp_path)
    metadata = json.loads(record.read_text())
    if tamper == "plan":
        path.write_bytes(b"other")
    elif tamper == "scope":
        c.env["TF_VAR_subscription_id"] = "other"
    elif tamper == "source":
        source = tmp_path / "infra/terraform/main.tf"
        source.parent.mkdir(parents=True)
        source.write_text("changed")
    elif tamper == "expiry":
        metadata["expires_at"] = 0
    elif tamper == "approval":
        c.env.pop("BLUECREST_AZURE_REVIEWED_PLAN")
    elif tamper == "environment":
        metadata["environment"] = "prod"
    else:
        metadata["operation"] = "destroy"
    record.write_text(json.dumps(metadata))
    with pytest.raises(AzureError, match="reviewed plan"):
        c.apply_reviewed("provision")
    assert calls == []


def test_foreign_monitoring_namespace_rejected_without_mutation(tmp_path):
    calls = []

    def provider(args, **kwargs):
        calls.append(args)
        return '{"metadata":{"labels":{"bluecrest.environment":"prod"}}}'

    c = Azure(tmp_path, provider, {"BLUECREST_ENABLE_AZURE": "1"}, environment="dev")
    with pytest.raises(AzureError, match="foreign monitoring"):
        c.install_monitoring()
    assert len(calls) == 1
    assert "get" in calls[0]


def test_invalid_subscription_and_tenant_uuid_fail_closed(tmp_path):
    c = Azure(
        tmp_path,
        env={
            "AZURE_SUBSCRIPTION_ID": "1" * 36,
            "AZURE_TENANT_ID": "tenant",
            "AZURE_RESOURCE_GROUP": "bluecrest-dev",
        },
        environment="dev",
    )
    with pytest.raises(AzureError, match="UUID"):
        c.config(partial=True)


@pytest.mark.parametrize("failure", [None, "version", "sku", "quota", "missingquota"])
def test_regional_readiness_fails_closed_on_unknown_or_insufficient_capacity(tmp_path, failure):
    import json

    calls = []

    def provider(args, **kwargs):
        calls.append(args)
        if "get-versions" in args:
            return json.dumps(
                {"values": [{"patchVersions": {"1.35.0": {}}, "isPreview": failure == "version"}]}
            )
        if "list-skus" in args:
            return json.dumps(
                [
                    {
                        "name": "Standard_D2s_v5",
                        "restrictions": ["restricted"] if failure == "sku" else [],
                    }
                ]
            )
        return json.dumps(
            []
            if failure == "missingquota"
            else [
                {
                    "name": {"value": name},
                    "currentValue": 0,
                    "limit": 2 if failure == "quota" else 10,
                }
                for name in ["cores", "standardDSv5Family"]
            ]
        )

    c = Azure(
        tmp_path,
        provider,
        {
            "AZURE_SUBSCRIPTION_ID": "scope",
            "AZURE_LOCATION": "uksouth",
            "AZURE_KUBERNETES_VERSION": "1.35.0",
        },
        environment="dev",
    )
    if failure:
        with pytest.raises(AzureError):
            c.regional_capacity()
    else:
        c.regional_capacity()
    assert all("--subscription" in call and "scope" in call for call in calls)
    assert not any("create" in call or "apply" in call for call in calls)


def test_dataplane_jobs_bounded_scoped_and_cleaned_on_failure(tmp_path, monkeypatch):
    import json
    from types import SimpleNamespace

    from market_explorer.targets import Target

    monkeypatch.setattr(
        Target, "model_validate", lambda raw: SimpleNamespace(cluster_ref="observed-cluster")
    )
    c = Azure(tmp_path, env={"BLUECREST_ENABLE_AZURE": "1"}, environment="dev")
    (c.directory / "target-registry.json").write_text(json.dumps({"targets": {"dev": {}}}))
    created, cleanup = [], []

    def create(name, document):
        created.append(document)
        raise AzureError("Creation acknowledgement lost")

    c.manifest = create
    c.kube = lambda *args, **kwargs: cleanup.append((args, kwargs))
    with pytest.raises(AzureError, match="acknowledgement"):
        c.verify_dataplane("registry/app@sha256:" + "a" * 64)
    job = created[0]
    pod = job["spec"]["template"]["spec"]
    assert job["metadata"]["namespace"] == "bluecrest"
    assert pod["automountServiceAccountToken"] is False
    assert pod["restartPolicy"] == "Never"
    assert job["spec"]["template"]["metadata"]["labels"]["app"] == "bluecrest-acceptance"
    assert job["spec"]["activeDeadlineSeconds"] == 150
    assert cleanup == [
        (
            ("delete", "job", job["metadata"]["name"], "--ignore-not-found=true"),
            {"namespace": "bluecrest"},
        )
    ]


def owned_group_plan():
    return {
        "resource_changes": [
            {
                "address": "module.platform.azurerm_resource_group.environment",
                "mode": "managed",
                "type": "azurerm_resource_group",
                "change": {
                    "actions": ["delete"],
                    "before": {
                        "id": "/subscriptions/selected/resourceGroups/bluecrest-dev",
                        "name": "bluecrest-dev",
                        "tags": {
                            "owner": "azd-bluecrest-demo",
                            "environment": "dev",
                            "application": "bluecrest-market-explorer",
                            "infra_owner": "terraform",
                        },
                    },
                    "after": None,
                },
            }
        ]
    }


@pytest.mark.parametrize(
    "foreign",
    ["bluecrest-prod", "bluecrest-state-backend", "unowned", "unknownaddress", "unknowngroup"],
)
def test_reviewed_dev_plan_never_applies_foreign_or_unknown_resources(tmp_path, foreign):
    import json

    c, _, _, calls = planned_controller(tmp_path)
    plan = owned_group_plan()
    resource = plan["resource_changes"][0]
    if foreign in {"bluecrest-prod", "bluecrest-state-backend"}:
        resource["change"]["before"]["id"] = "/subscriptions/selected/resourceGroups/" + foreign
    elif foreign == "unowned":
        resource["change"]["before"]["tags"] = {}
    elif foreign == "unknownaddress":
        resource["address"] = "module.platform.azurerm_storage_account.state"
    else:
        resource["change"]["before"].pop("id")

    def provider(args, **kwargs):
        calls.append(args)
        return json.dumps(plan)

    c.runner = provider
    with pytest.raises(AzureError):
        c.apply_reviewed("provision")
    assert len(calls) == 1 and "show" in calls[0]
    assert not any("apply" in command for command in calls)


def test_create_scope_needs_known_name_tags_and_explicit_computed_id(tmp_path):
    c, _, _, _ = planned_controller(tmp_path)
    plan = owned_group_plan()
    change = plan["resource_changes"][0]["change"]
    change.update(
        actions=["create"], after=change["before"], before=None, after_unknown={"id": True}
    )
    change["after"].pop("id")
    c.validate_plan_scope(plan)
    change["after_unknown"] = {}
    with pytest.raises(AzureError, match="computed create"):
        c.validate_plan_scope(plan)


def registration_controller(tmp_path, *, labels=None, tls=None, opted_in=True):
    import json

    sub = "11111111-1111-4111-8111-111111111111"
    tenant = "22222222-2222-4222-8222-222222222222"
    config = {
        "AZURE_SUBSCRIPTION_ID": sub,
        "AZURE_TENANT_ID": tenant,
        "AZURE_RESOURCE_GROUP": "bluecrest-dev",
        "AZURE_AKS_NAME": "bluecrest-dev-aks",
    }
    arm_id = f"/subscriptions/{sub}/resourceGroups/bluecrest-dev/providers/Microsoft.ContainerService/managedClusters/bluecrest-dev-aks"
    c = Azure(tmp_path, env={"BLUECREST_ENABLE_AZURE": "1"} if opted_in else {}, environment="dev")
    c.config = lambda: config
    c.az = lambda *args: {
        "name": "bluecrest-dev-aks",
        "id": arm_id,
        "privateFqdn": "approved.private.example",
        "apiServerAccessProfile": {"enablePrivateCluster": True},
    }
    c.run = lambda *args, **kwargs: json.dumps(
        {
            "clusters": [
                {"cluster": {"server": "https://approved.private.example:443", **(tls or {})}}
            ]
        }
    )
    events = []
    state = {"created": False}

    def kube(*args, **kwargs):
        events.append(args)
        if "kube-system" in args:
            return json.dumps({"metadata": {"name": "kube-system", "uid": "cluster-uid"}})
        if labels is None and not state["created"]:
            return ""
        return json.dumps(
            {
                "metadata": {
                    "name": "bluecrest",
                    "uid": "namespace-uid",
                    "labels": (
                        labels
                        if labels is not None
                        else {
                            "bluecrest.environment": "dev",
                            "bluecrest.owner": "azd-bluecrest-demo",
                        }
                    ),
                }
            }
        )

    def manifest(name, document, **kwargs):
        events.append(("create", name, document, kwargs))
        state["created"] = True

    c.kube, c.manifest = kube, manifest
    return c, events


def test_fresh_deploy_bootstrap_checks_cluster_identity_then_creates_owned_namespace(tmp_path):
    import json

    c, events = registration_controller(tmp_path)
    registry = json.loads(c.register_target(bootstrap=True).read_text())
    assert events[0][:3] == ("get", "namespace", "kube-system")
    create = next(event for event in events if event[0] == "create")
    assert create[2]["metadata"] == {
        "name": "bluecrest",
        "labels": {"bluecrest.environment": "dev", "bluecrest.owner": "azd-bluecrest-demo"},
    }
    assert create[3] == {"verb": "create"}
    assert registry["targets"]["dev"]["namespace_uid"] == "namespace-uid"


@pytest.mark.parametrize(
    "labels", [{}, {"bluecrest.environment": "prod", "bluecrest.owner": "azd-bluecrest-demo"}]
)
def test_existing_foreign_or_unlabelled_namespace_never_adopted(tmp_path, labels):
    c, events = registration_controller(tmp_path, labels=labels)
    with pytest.raises(AzureError, match="foreign"):
        c.register_target(bootstrap=True)
    assert not any(event[0] == "create" for event in events)


@pytest.mark.parametrize("bootstrap,opted_in", [(True, False), (False, True)])
def test_missing_namespace_requires_both_bootstrap_path_and_mutation_optin(
    tmp_path, bootstrap, opted_in
):
    c, events = registration_controller(tmp_path, opted_in=opted_in)
    with pytest.raises(AzureError):
        c.register_target(bootstrap=bootstrap)
    assert not any(event[0] == "create" for event in events)


@pytest.mark.parametrize(
    "tls", [{"insecure-skip-tls-verify": True}, {"tls-server-name": "alternate.example"}]
)
def test_reused_kubeconfig_tls_bypass_rejected_before_namespace_identity_reads(tmp_path, tls):
    c, events = registration_controller(tmp_path, tls=tls)
    with pytest.raises(AzureError, match="TLS"):
        c.register_target(bootstrap=True)
    assert events == []
    c.check = lambda: None
    c.kubeconfig.write_text("reused dedicated config")
    with pytest.raises(AzureError, match="TLS"):
        c.verify()
    assert events == []


def test_foreign_plan_refused_before_approval_record_written(tmp_path):
    import json

    c = Azure(
        tmp_path,
        env={"AZURE_SUBSCRIPTION_ID": "selected", "TF_VAR_name_suffix": "demo123"},
        environment="dev",
    )
    c.preflight = lambda **kwargs: None
    c.backend_init = lambda: None
    plan = owned_group_plan()
    plan["resource_changes"][0]["change"]["before"][
        "id"
    ] = "/subscriptions/selected/resourceGroups/bluecrest-prod"

    def provider(args, **kwargs):
        if "plan" in args:
            Path(
                next(arg.removeprefix("-out=") for arg in args if arg.startswith("-out="))
            ).write_bytes(b"inert foreign plan")
            return ""
        return json.dumps(plan)

    c.runner = provider
    with pytest.raises(AzureError):
        c.plan()
    assert not (c.directory / "provision-review.json").exists()


def test_new_computed_role_scope_can_be_omitted_only_when_explicitly_unknown(tmp_path):
    c, _, _, _ = planned_controller(tmp_path)
    plan = {
        "resource_changes": [
            {
                "address": "module.platform.azurerm_role_assignment.image_pull",
                "type": "azurerm_role_assignment",
                "mode": "managed",
                "change": {
                    "actions": ["create"],
                    "before": None,
                    "after": {"role_definition_name": "AcrPull"},
                    "after_unknown": {"id": True, "scope": True},
                },
            }
        ]
    }
    c.validate_plan_scope(plan)
    plan["resource_changes"][0]["change"]["after_unknown"].pop("scope")
    with pytest.raises(AzureError, match="references missing"):
        c.validate_plan_scope(plan)
