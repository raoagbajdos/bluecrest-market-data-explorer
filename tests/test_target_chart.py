"""Real Helm rendering, not live admission, RBAC or CNI acceptance."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
DIGEST = "sha256:" + "a" * 64


def registry(environment):
    local = environment == "kind-bluecrest-demo"
    return {
        "schema_version": "1",
        "targets": {
            environment: {
                "environment": environment,
                "platform": "kind" if local else "aks",
                "context": "kind-bluecrest-demo" if local else "bluecrest-" + environment,
                "namespace": "bluecrest",
                "workloads": ["market-explorer", "incident-demo"],
                "cluster_resource_id": (
                    "kind://bluecrest-demo"
                    if local
                    else "/subscriptions/11111111-1111-1111-1111-111111111111/resourceGroups/bluecrest-"
                    + environment
                    + "/providers/Microsoft.ContainerService/managedClusters/aks-"
                    + environment
                ),
                "cluster_uid": "observed-cluster-" + environment,
                "namespace_uid": "observed-namespace-" + environment,
                "api_server": (
                    "https://127.0.0.1:6443"
                    if local
                    else "https://aks-" + environment + ".private.example:443"
                ),
                "tenant_id": None if local else "22222222-2222-2222-2222-222222222222",
                "subscription_id": None if local else "11111111-1111-1111-1111-111111111111",
            }
        },
    }


@pytest.mark.parametrize("profile", ["app", "full", "dev", "uat", "prod"])
def test_real_chart_preserves_target_digest_and_scoped_authority(tmp_path, profile):
    executable = ROOT / ".local/bin/helm"
    helm = str(executable) if executable.is_file() else shutil.which("helm")
    assert helm, "Required Helm renderer unavailable; install supported Helm, never skip"
    environment = "kind-bluecrest-demo" if profile in {"app", "full"} else profile
    raw = json.dumps(registry(environment), indent=2) + "\n"
    target = tmp_path / "registry.json"
    target.write_text(raw)
    arguments = [
        helm,
        "template",
        "market-explorer",
        "infra/helm/market-explorer",
        "--namespace",
        "bluecrest",
    ]
    if profile == "full":
        arguments += ["-f", "infra/helm/market-explorer/values-desks.yaml"]
    elif profile != "app":
        arguments += ["-f", "infra/azure/values.yaml"]
    if profile != "app":
        arguments += [
            "--set",
            "gateway.enabled=true,monitoring.enabled=true,networkPolicy.enabled=true,investigation.enabled=true",
            # Template capability fixture only; no CRDs or live cluster claimed.
            "--api-versions",
            "monitoring.coreos.com/v1/ServiceMonitor",
        ]
    arguments += [
        "--set-string",
        "image.repository=registry.example/market-explorer",
        "--set-string",
        "image.digest=" + DIGEST,
        "--set-string",
        "target.environment=" + environment,
        "--set-file",
        "target.registryJson=" + str(target),
    ]
    result = subprocess.run(arguments, cwd=ROOT, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0, result.stderr
    documents = [doc for doc in yaml.safe_load_all(result.stdout) if doc]
    config = next(
        doc
        for doc in documents
        if doc["kind"] == "ConfigMap" and doc["metadata"]["name"] == "ops-target-registry"
    )
    assert config["data"]["registry.json"] == raw
    workloads = [doc for doc in documents if doc["kind"] in {"Deployment", "Job"}]
    assert workloads
    for workload in workloads:
        pod = workload["spec"]["template"]["spec"]
        for container in pod["containers"]:
            assert container["image"] == "registry.example/market-explorer@" + DIGEST
        name = workload["metadata"]["name"]
        if name not in {"market-explorer", "ops-gateway", "ops-investigator"}:
            continue
        container = pod["containers"][0]
        env = {entry["name"]: entry.get("value") for entry in container["env"]}
        assert env["OPS_TARGET"] == environment
        assert env["OPS_TARGET_REGISTRY"] == "/etc/bluecrest-target/registry.json"
        assert {
            "name": "target",
            "mountPath": "/etc/bluecrest-target",
            "readOnly": True,
        } in container["volumeMounts"]
        assert {"name": "target", "configMap": {"name": "ops-target-registry"}} in pod["volumes"]
        if name in {"market-explorer", "ops-investigator"}:
            assert pod["automountServiceAccountToken"] is False
            assert not any("serviceAccountToken" in json.dumps(volume) for volume in pod["volumes"])
    cluster_roles = [doc for doc in documents if doc["kind"] == "ClusterRole"]
    if profile == "app":
        assert not cluster_roles
    else:
        assert len(cluster_roles) == 1
        assert cluster_roles[0]["rules"] == [
            {
                "apiGroups": [""],
                "resources": ["namespaces"],
                "resourceNames": ["kube-system", "bluecrest"],
                "verbs": ["get"],
            }
        ]
        binding = next(doc for doc in documents if doc["kind"] == "ClusterRoleBinding")
        assert binding["subjects"] == [
            {"kind": "ServiceAccount", "name": "ops-gateway", "namespace": "bluecrest"}
        ]
        gateway_role = next(
            doc
            for doc in documents
            if doc["kind"] == "Role" and doc["metadata"]["name"] == "ops-gateway"
        )
        assert all(set(rule["verbs"]) <= {"get", "list"} for rule in gateway_role["rules"])
        assert all(
            not set(rule["resources"]) & {"secrets", "nodes", "pods/exec"}
            for rule in gateway_role["rules"]
        )
