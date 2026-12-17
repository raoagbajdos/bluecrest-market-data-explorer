"""Synthetic authority fixtures exercise pre-contact refusal, not live cloud access."""

import json
from types import SimpleNamespace

import pytest

from market_explorer.targets import (
    LOCAL,
    Target,
    load_target,
    request_target_matches,
    verify_api_target,
)


def definition(environment="prod"):
    return {
        "environment": environment,
        "platform": "aks",
        "context": "bluecrest-" + environment,
        "namespace": "bluecrest",
        "workloads": ["market-explorer", "incident-demo"],
        "cluster_resource_id": f"/subscriptions/{'1' * 8}-1111-1111-1111-{'1' * 12}/resourceGroups/bluecrest-{environment}/providers/Microsoft.ContainerService/managedClusters/aks-{environment}",
        "cluster_uid": "cluster-" + environment,
        "namespace_uid": "namespace-" + environment,
        "api_server": f"https://aks-{environment}.private.example:443",
        "tenant_id": "22222222-2222-2222-2222-222222222222",
        "subscription_id": "11111111-1111-1111-1111-111111111111",
    }


def registry(tmp_path, entries=None):
    p = tmp_path / "targets.json"
    p.write_text(json.dumps({"schema_version": "1", "targets": entries or {"prod": definition()}}))
    return {"OPS_TARGET": "prod", "OPS_TARGET_REGISTRY": str(p)}


def test_no_cloud_fallback_or_implicit_context(tmp_path):
    with pytest.raises(ValueError, match="Trusted target"):
        load_target({"OPS_TARGET": "prod"})
    target = load_target({"MARKET_PROJECT_ROOT": str(tmp_path)})
    assert target.environment == LOCAL and not target.configured
    with pytest.raises(ValueError, match="Observed cluster identity"):
        verify_api_target(object(), target)


@pytest.mark.parametrize("change", ["namespace", "context", "workloads", "registry_key", "secret"])
def test_configuration_mismatch_fails_without_echoing_rejected_values(tmp_path, change):
    entries = {"prod": definition()}
    env = registry(tmp_path, entries)
    if change == "namespace":
        env["OPS_NAMESPACE"] = "another-team"
    elif change == "context":
        env["OPS_KUBE_CONTEXT"] = "kind-bluecrest-demo"
    elif change == "workloads":
        env["OPS_WORKLOADS"] = "private-workload"
    else:
        if change == "secret":
            entries["prod"]["credential"] = "PRIVATE_OPERATOR_TOKEN"
        else:
            entries = {"dev": definition("prod")}
        env = registry(tmp_path, entries)
    with pytest.raises(ValueError) as result:
        load_target(env)
    assert "PRIVATE_OPERATOR_TOKEN" not in str(result.value)


def test_wrong_endpoint_and_tls_refused_before_identity_probe(tmp_path):
    target = load_target(registry(tmp_path))
    calls = []
    for host, ssl in [
        ("https://other.private.example", True),
        (target.api_server, False),
        (target.api_server, None),
        (target.api_server, 0),
    ]:
        api = SimpleNamespace(configuration=SimpleNamespace(host=host, verify_ssl=ssl))
        with pytest.raises(ValueError, match="endpoint or TLS"):
            verify_api_target(api, target, namespace_reader=lambda *a, **k: calls.append(a))
    assert not calls


def test_live_namespace_uid_binding_is_required(tmp_path):
    target = load_target(registry(tmp_path))
    api = SimpleNamespace(configuration=SimpleNamespace(host=target.api_server, verify_ssl=True))
    calls = []

    def read(name, **kwargs):
        assert kwargs == {"_request_timeout": 5}
        calls.append(name)
        return SimpleNamespace(metadata=SimpleNamespace(uid="different-cluster"))

    with pytest.raises(ValueError, match="identity mismatch"):
        verify_api_target(api, target, namespace_reader=read)
    assert calls == ["kube-system"]

    def correct(name, **kwargs):
        uid = target.cluster_uid if name == "kube-system" else target.namespace_uid
        return SimpleNamespace(metadata=SimpleNamespace(uid=uid))

    identity = verify_api_target(api, target, namespace_reader=correct)
    assert identity["verified"] is True
    assert target.subscription_id not in json.dumps(identity)
    assert target.api_server not in json.dumps(identity)


def test_identical_workload_names_do_not_collapse_environment_authority(tmp_path):
    values = {env: Target.model_validate(definition(env)) for env in ("dev", "uat", "prod")}
    assert len({t.cluster_ref for t in values.values()}) == 3
    assert len({t.safe_identity()["target_ref"] for t in values.values()}) == 3
    prod = values["prod"]
    assert not request_target_matches({}, prod)
    assert not request_target_matches(
        {"x-bluecrest-environment": "dev", "x-bluecrest-cluster": prod.cluster_ref}, prod
    )
    assert request_target_matches(
        {"x-bluecrest-environment": "prod", "x-bluecrest-cluster": prod.cluster_ref}, prod
    )


def test_hostname_override_cannot_disable_tls_identity(tmp_path):
    target = load_target(registry(tmp_path))
    for override in (False, "different.private.example"):
        api = SimpleNamespace(
            configuration=SimpleNamespace(
                host=target.api_server, verify_ssl=True, assert_hostname=override
            )
        )
        with pytest.raises(ValueError, match="endpoint or TLS"):
            verify_api_target(
                api, target, namespace_reader=lambda *a, **k: pytest.fail("API contacted")
            )


def test_closed_client_cannot_reuse_previous_verification(monkeypatch):
    from market_explorer import ops_service
    from market_explorer.ops_service import Operations

    service = Operations()
    service.api = SimpleNamespace(close=lambda: None)
    service._target_verified = True
    service.close()
    assert not service._target_verified and service.api is None
    monkeypatch.setenv("DIAGNOSTIC_KUBECONFIG", "fixture-only")
    monkeypatch.setattr(ops_service.config, "load_kube_config", lambda *a, **k: None)
    monkeypatch.setattr(ops_service.client, "ApiClient", lambda *a, **k: SimpleNamespace())
    calls = []
    monkeypatch.setattr(ops_service, "verify_api_target", lambda *a: calls.append(a))
    service.connect()
    assert len(calls) == 1 and service._target_verified
