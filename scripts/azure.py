"""Optional Azure application controller. No provisioning in local setup or CI."""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import re
import secrets
import socket
import subprocess
import sys
import time
import uuid
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
ACCEPTANCE_SCRIPT = '\nimport json, math, os, time\nfrom pathlib import Path\nfrom urllib.parse import urlencode\nfrom urllib.request import Request, urlopen\n\ndef get(url, *, body=None, headers=None):\n    request = Request(url, data=body, headers=headers or {})\n    with urlopen(request, timeout=10) as response:\n        if response.status != 200:\n            raise RuntimeError("Non-success acceptance response")\n        return response.read(262145)\n\nif os.environ["CHECK_MODE"] == "client":\n    if get("http://market-explorer.bluecrest.svc:8501/_stcore/health").strip() != b"ok":\n        raise RuntimeError("Application Service health failed")\n    headers = {"Authorization": "Bearer " + Path("/auth/token").read_text().strip(),\n        "Content-Type": "application/json",\n        "X-Bluecrest-Environment": os.environ["TARGET_ENVIRONMENT"],\n        "X-Bluecrest-Cluster": os.environ["TARGET_CLUSTER"]}\n    response = json.loads(get("http://ops-gateway.bluecrest.svc:8080/v1/get_workload_health",\n        body=b\'{}\', headers=headers))\n    if response.get("state") != "connected":\n        raise RuntimeError("Gateway Kubernetes source is unavailable")\nelse:\n    queries = [\'up{namespace="bluecrest",service="market-explorer"}\',\n               \'up{namespace="bluecrest",service="ops-gateway"}\']\n    for selector in queries:\n        # PromQL instant-vector timestamps reflect query evaluation. timestamp(up)\n        # inspects the source scrape timestamp and rejects stale successful scrapes.\n        query = selector + \' == 1 and (time() - timestamp(\' + selector + \') < 90)\'\n        for attempt in range(12):\n            response = json.loads(get("http://bluecrest-monitoring-kube-prometheus.monitoring.svc:9090/api/v1/query?" + urlencode({"query": query})))\n            samples = response.get("data", {}).get("result", [])\n            if response.get("status") == "success" and samples and all(\n                math.isfinite(float(sample["value"][1])) and float(sample["value"][1]) == 1\n                and 0 <= time.time() - float(sample["value"][0]) <= 90 for sample in samples):\n                break\n            time.sleep(5)\n        else:\n            raise RuntimeError("Required fresh successful scrape samples absent")\nprint("Scoped acceptance passed")\n'
VERSIONS = {"az": "2.74.0", "azd": "1.41.0", "terraform": "1.17.3", "helm": "3.19.0"}


class AzureError(RuntimeError):
    pass


def execute(args, *, timeout=30, env=None, cwd=ROOT):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd
        )
    except FileNotFoundError as exc:
        raise AzureError(f"Missing executable: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AzureError(f"{args[0]} timeout after {timeout}s") from exc
    if result.returncode:
        # Never echo stderr: Azure errors can include complete credential records.
        raise AzureError(
            f"{args[0]} failed with exit {result.returncode}; check authentication, permission and selected scope"
        )
    return result.stdout.strip()


class Azure:
    def __init__(self, root=ROOT, runner=execute, env=None, environment=None):
        self.root = Path(root)
        self.environment = environment or (os.environ if env is None else env).get("AZURE_ENV_NAME")
        if self.environment not in {"dev", "uat", "prod"}:
            raise AzureError("Explicit canonical environment dev, uat or prod required")
        self.directory = self.root / ".local/azure" / self.environment
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.env = dict(os.environ if env is None else env)
        self.env["PATH"] = str(self.root / ".local/bin") + os.pathsep + self.env.get("PATH", "")
        if self.env.get("AZURE_ENV_NAME") not in {None, "", self.environment}:
            raise AzureError("Explicit environment conflicts with selected azd metadata")
        self.env["AZURE_ENV_NAME"] = self.environment
        self.env["TF_DATA_DIR"] = str(self.directory / "terraform-data")
        # Helm must not mutate a reviewer’s global repository or credential cache.
        self.env.update(
            HELM_CONFIG_HOME=str(self.directory / "helm/config"),
            HELM_CACHE_HOME=str(self.directory / "helm/cache"),
            HELM_DATA_HOME=str(self.directory / "helm/data"),
        )
        self.runner = runner
        self.kubeconfig = self.directory / "kubeconfig"

    def run(self, *args, timeout=30):
        return self.runner(list(args), timeout=timeout, env=self.env, cwd=self.root)

    def json(self, *args, timeout=30):
        try:
            value = json.loads(self.run(*args, timeout=timeout))
        except ValueError as exc:
            raise AzureError(f"{args[0]} returned malformed JSON") from exc
        if not isinstance(value, dict):
            raise AzureError(f"{args[0]} returned unexpected JSON shape")
        return value

    def config(self, partial=False):
        names = [
            "AZURE_SUBSCRIPTION_ID",
            "AZURE_TENANT_ID",
            "AZURE_ENV_NAME",
            "AZURE_LOCATION",
            "AZURE_KUBERNETES_VERSION",
            "AZURE_RESOURCE_GROUP",
            "AZURE_AKS_NAME",
            "AZURE_CONTAINER_REGISTRY_NAME",
            "AZURE_CONTAINER_REGISTRY_ENDPOINT",
        ]
        if partial:
            names = [
                "AZURE_SUBSCRIPTION_ID",
                "AZURE_TENANT_ID",
                "AZURE_ENV_NAME",
                "AZURE_RESOURCE_GROUP",
            ]
        values = {k: self.env.get(k, "") for k in names}
        if not all(values.values()):
            raise AzureError(
                "Missing configuration: " + ", ".join(k for k, v in values.items() if not v)
            )
        for key in ("AZURE_SUBSCRIPTION_ID", "AZURE_TENANT_ID"):
            try:
                if str(uuid.UUID(values[key])) != values[key].lower():
                    raise ValueError
            except ValueError:
                raise AzureError(
                    "Subscription and tenant must be explicit canonical UUIDs"
                ) from None
        if values["AZURE_ENV_NAME"] not in {"dev", "uat", "prod"}:
            raise AzureError("Environment must be a lowercase sandbox identifier (3-24 chars)")
        if values["AZURE_RESOURCE_GROUP"] != "bluecrest-" + values["AZURE_ENV_NAME"]:
            raise AzureError("Resource group does not match environment")
        if partial:
            return values
        for key in ["AZURE_LOCATION", "AZURE_AKS_NAME", "AZURE_CONTAINER_REGISTRY_NAME"]:
            if not re.fullmatch(r"[a-zA-Z0-9-]+", values[key]):
                raise AzureError("Invalid resource identifier: " + key)
        if (
            values["AZURE_CONTAINER_REGISTRY_ENDPOINT"]
            != values["AZURE_CONTAINER_REGISTRY_NAME"] + ".azurecr.io"
        ):
            raise AzureError("Registry endpoint does not match registry name")
        return values

    def doctor(self):
        measured = {}
        for tool, args in [
            ("az", ["version", "-o", "json"]),
            ("azd", ["version"]),
            ("terraform", ["version"]),
            ("helm", ["version", "--short"]),
        ]:
            value = self.run(tool, *args)
            version = (
                self.json("az", "version", "-o", "json").get("azure-cli") if tool == "az" else value
            )
            matches = re.findall(r"(?<![\d.])\d+\.\d+\.\d+(?![\d.])", str(version))
            if VERSIONS[tool] not in matches:
                raise AzureError(f"Unsupported {tool}: require {VERSIONS[tool]}")
            measured[tool] = VERSIONS[tool]
        self.run("kubectl", "version", "--client", "-o", "json")
        self.run("kubelogin", "--version")
        return {"outcome": "passed", "tool_versions": measured, "authentication": "not tested"}

    def validate(self):
        import yaml

        document = yaml.safe_load((self.root / "azure.yaml").read_text())
        if document.get("infra", {}).get("provider") != "terraform":
            raise AzureError("Terraform must be the sole active infrastructure owner")
        self.run("terraform", "-chdir=infra/terraform", "fmt", "-check", "-recursive")
        self.run(
            "terraform",
            "-chdir=infra/terraform",
            "init",
            "-backend=false",
            "-input=false",
            timeout=180,
        )
        self.run("terraform", "-chdir=infra/terraform", "validate")
        self.run("helm", "lint", "infra/helm/market-explorer", "-f", "infra/azure/values.yaml")
        return {
            "outcome": "passed",
            "scope": "offline Terraform/provider-schema/chart validation; no authenticated plan",
        }

    @contextlib.contextmanager
    def locked(self):
        owner_path = self.directory / "operation-owner.json"
        inherited = self.env.get("BLUECREST_AZURE_PARENT_LOCK")
        if inherited and owner_path.exists():
            owner = json.loads(owner_path.read_text())
            if owner.get("token") == inherited:
                try:
                    os.kill(owner["pid"], 0)
                except (OSError, KeyError, TypeError):
                    raise AzureError("Expired parent operation lock") from None
                yield
                return
        with (self.directory / "operation.lock").open("a+") as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise AzureError("Selected environment already has an active operation") from None
            token = secrets.token_hex(32)
            owner_path.write_text(json.dumps({"token": token, "pid": os.getpid()}))
            owner_path.chmod(0o600)
            self.env["BLUECREST_AZURE_PARENT_LOCK"] = token
            try:
                yield
            finally:
                self.env.pop("BLUECREST_AZURE_PARENT_LOCK", None)
                owner_path.unlink(missing_ok=True)

    def preflight(self):
        c = self.config(partial=True)
        self.auth_group(c, allow_absent=True)
        for name in (
            "AZURE_LOCATION",
            "AZURE_KUBERNETES_VERSION",
            "TF_VAR_name_suffix",
            "TF_VAR_operator_group_ids",
            "RS_STORAGE_ACCOUNT",
            "RS_CONTAINER_NAME",
            "RS_RESOURCE_GROUP",
        ):
            if not self.env.get(name):
                raise AzureError("Explicit reviewed Terraform configuration missing: " + name)
        self.env.update(
            TF_VAR_environment=self.environment,
            TF_VAR_subscription_id=c["AZURE_SUBSCRIPTION_ID"],
            TF_VAR_tenant_id=c["AZURE_TENANT_ID"],
            TF_VAR_location=self.env["AZURE_LOCATION"],
            TF_VAR_kubernetes_version=self.env["AZURE_KUBERNETES_VERSION"],
        )
        return {
            "outcome": "passed",
            "scope": "authenticated scope/configuration checks, no provisioning",
        }

    def plan(self):
        self.preflight()
        self.run(
            "terraform",
            "-chdir=infra/terraform",
            "init",
            "-input=false",
            "-reconfigure",
            "-backend-config=storage_account_name=" + self.env["RS_STORAGE_ACCOUNT"],
            "-backend-config=container_name=" + self.env["RS_CONTAINER_NAME"],
            "-backend-config=resource_group_name=" + self.env["RS_RESOURCE_GROUP"],
            "-backend-config=key=bluecrest/" + self.environment + "/infrastructure.tfstate",
            "-backend-config=use_azuread_auth=true",
            timeout=180,
        )
        plan = self.directory / "reviewed.tfplan"
        self.run(
            "terraform",
            "-chdir=infra/terraform",
            "plan",
            "-input=false",
            "-out=" + str(plan),
            timeout=300,
        )
        plan.chmod(0o600)
        return {
            "outcome": "passed",
            "scope": "authenticated Terraform plan only",
            "plan_digest": hashlib.sha256(plan.read_bytes()).hexdigest(),
        }

    def provision(self):
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud provisioning disabled")
        self.preflight()
        self.run("azd", "provision", "--environment", self.environment, timeout=1800)
        return {
            "outcome": "passed",
            "scope": "selected azd Terraform provision returned; deployment unverified",
        }

    def az(self, *args):
        return self.json(
            "az", *args, "--subscription", self.config()["AZURE_SUBSCRIPTION_ID"], "-o", "json"
        )

    def auth_group(self, c, allow_absent=False):
        account = self.json(
            "az", "account", "show", "--subscription", c["AZURE_SUBSCRIPTION_ID"], "-o", "json"
        )
        if (
            account.get("id") != c["AZURE_SUBSCRIPTION_ID"]
            or account.get("state") != "Enabled"
            or account.get("tenantId") != c["AZURE_TENANT_ID"]
        ):
            raise AzureError("Wrong selected subscription or disabled authentication context")
        # Actually acquire a token, but discard it without storing/logging it.
        self.json(
            "az",
            "account",
            "get-access-token",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-o",
            "json",
        )
        if allow_absent:
            present = json.loads(
                self.run(
                    "az",
                    "group",
                    "exists",
                    "-n",
                    c["AZURE_RESOURCE_GROUP"],
                    "--subscription",
                    c["AZURE_SUBSCRIPTION_ID"],
                    "-o",
                    "json",
                )
            )
            if not isinstance(present, bool):
                raise AzureError("Malformed resource group existence response")
            if not present:
                return False
        group = self.json(
            "az",
            "group",
            "show",
            "-n",
            c["AZURE_RESOURCE_GROUP"],
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-o",
            "json",
        )
        if group.get("tags", {}) != {
            **group.get("tags", {}),
            "owner": "azd-bluecrest-demo",
            "environment": c["AZURE_ENV_NAME"],
            "application": "bluecrest-market-explorer",
            "infra_owner": "terraform",
        }:
            raise AzureError("Resource group ownership/environment tags mismatch")
        return True

    def check(self):
        c = self.config()
        self.auth_group(c)
        for kind, key in [("aks", "AZURE_AKS_NAME"), ("acr", "AZURE_CONTAINER_REGISTRY_NAME")]:
            resource = self.az(kind, "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c[key])
            resource_type = (
                "Microsoft.ContainerService/managedClusters"
                if kind == "aks"
                else "Microsoft.ContainerRegistry/registries"
            )
            expected = f"/subscriptions/{c['AZURE_SUBSCRIPTION_ID']}/resourceGroups/{c['AZURE_RESOURCE_GROUP']}/providers/{resource_type}/{c[key]}"
            if (
                str(resource.get("id", "")).lower() != expected.lower()
                or resource.get("name") != c[key]
            ):
                raise AzureError("Resource ID/name outside selected sandbox")
            if (
                kind == "acr"
                and resource.get("loginServer") != c["AZURE_CONTAINER_REGISTRY_ENDPOINT"]
            ):
                raise AzureError("Actual registry endpoint mismatch")
        return {
            "outcome": "passed",
            "scope": "authenticated read-only resource identity checks; deployment permissions unproven",
        }

    def mutation(self):
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud mutation disabled: explicit BLUECREST_ENABLE_AZURE=1 required")
        self.doctor()
        self.check()

    def credentials(self):
        c = self.config()
        self.run(
            "az",
            "aks",
            "get-credentials",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-g",
            c["AZURE_RESOURCE_GROUP"],
            "-n",
            c["AZURE_AKS_NAME"],
            "--file",
            str(self.kubeconfig),
            "--context",
            "bluecrest-" + self.environment,
            "--overwrite-existing",
        )
        self.kubeconfig.chmod(0o600)
        # Entra exec credentials remain in a selected environment's file only.
        self.run(
            "kubelogin",
            "convert-kubeconfig",
            "--login",
            "azurecli",
            "--kubeconfig",
            str(self.kubeconfig),
        )

    def register_target(self):
        c = self.config()
        cluster = self.az("aks", "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c["AZURE_AKS_NAME"])
        config = json.loads(
            self.run(
                "kubectl",
                "--kubeconfig",
                str(self.kubeconfig),
                "--context",
                "bluecrest-" + self.environment,
                "config",
                "view",
                "--minify",
                "-o",
                "json",
            )
        )
        endpoint = config["clusters"][0]["cluster"]["server"]
        if urlparse(endpoint).hostname != cluster.get("privateFqdn") or not cluster.get(
            "apiServerAccessProfile", {}
        ).get("enablePrivateCluster"):
            raise AzureError("Private AKS endpoint identity mismatch")
        system = json.loads(self.kube("get", "namespace", "kube-system", "-o", "json"))
        namespace = json.loads(self.kube("get", "namespace", "bluecrest", "-o", "json"))
        labels = namespace["metadata"].get("labels", {})
        if (
            labels.get("bluecrest.environment") != self.environment
            or labels.get("bluecrest.owner") != "azd-bluecrest-demo"
        ):
            raise AzureError("Namespace must be bootstrapped by the reviewed environment owner")
        target = {
            "environment": self.environment,
            "platform": "aks",
            "context": "bluecrest-" + self.environment,
            "namespace": "bluecrest",
            "workloads": ["market-explorer", "incident-demo"],
            "cluster_resource_id": cluster["id"],
            "cluster_uid": system["metadata"]["uid"],
            "namespace_uid": namespace["metadata"]["uid"],
            "api_server": endpoint,
            "tenant_id": c["AZURE_TENANT_ID"],
            "subscription_id": c["AZURE_SUBSCRIPTION_ID"],
        }
        path = self.directory / "target-registry.json"
        path.write_text(
            json.dumps({"schema_version": "1", "targets": {self.environment: target}}, indent=2)
            + "\n"
        )
        path.chmod(0o600)
        return path

    def kube(self, *args, namespace="bluecrest"):
        return self.run(
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            "bluecrest-" + self.environment,
            "-n",
            namespace,
            *args,
            timeout=200,
        )

    def manifest(self, name, document):
        """Private temporary manifests keep credentials out of argv and Terraform state."""
        path = self.directory / (name + ".json")
        path.write_text(json.dumps(document))
        path.chmod(0o600)
        try:
            self.kube(
                "apply",
                "-f",
                str(path),
                namespace=document["metadata"].get("namespace", "bluecrest"),
            )
        finally:
            path.unlink(missing_ok=True)

    def install_monitoring(self):
        """Install the existing chart once per selected cluster, before its CR users."""
        self.manifest(
            "monitoring-namespace",
            {
                "apiVersion": "v1",
                "kind": "Namespace",
                "metadata": {"name": "monitoring"},
            },
        )
        for namespace, name, keys in (
            ("bluecrest", "ops-gateway-auth", {"token": "ops-token"}),
            ("monitoring", "grafana-admin", {"admin-password": "grafana-password"}),
        ):
            values = {}
            for key, filename in keys.items():
                path = self.directory / filename
                if not path.exists():
                    path.write_text(secrets.token_hex(32))
                path.chmod(0o600)
                values[key] = path.read_text().strip()
            if name == "grafana-admin":
                values["admin-user"] = "admin"
            self.manifest(
                name,
                {
                    "apiVersion": "v1",
                    "kind": "Secret",
                    "metadata": {"namespace": namespace, "name": name},
                    "stringData": values,
                },
            )
        self.run(
            "helm",
            "repo",
            "add",
            "prometheus-community",
            "https://prometheus-community.github.io/helm-charts",
            "--force-update",
        )
        self.run(
            "helm",
            "upgrade",
            "--install",
            "bluecrest-monitoring",
            "prometheus-community/kube-prometheus-stack",
            "--version",
            (self.root / "infra/monitoring/chart-version").read_text().strip(),
            "--kubeconfig",
            str(self.kubeconfig),
            "--kube-context",
            "bluecrest-" + self.environment,
            "-n",
            "monitoring",
            "-f",
            "infra/monitoring/values.yaml",
            "--wait",
            "--atomic",
            "--timeout",
            "600s",
            timeout=630,
        )
        self.kube(
            "wait",
            "--for=condition=Established",
            "crd/servicemonitors.monitoring.coreos.com",
            "--timeout=90s",
        )
        for path in ("infra/monitoring/dashboards", "infra/monitoring/rules.yaml"):
            self.kube("apply", "-f", path, namespace="monitoring")

    def verify_dataplane(self, image):
        """Finite clients use the deployed digest; neither receives API credentials.

        The bluecrest client has the existing app and access labels, so it exercises
        app ingress and gateway egress rules. A separate monitoring client queries
        Prometheus: giving the app direct Prometheus access would widen its policy.
        These positive probes do not establish deny-path policy enforcement.
        """
        registry = json.loads((self.directory / "target-registry.json").read_text())
        from market_explorer.targets import Target

        target = Target.model_validate(registry["targets"][self.environment])
        for mode, namespace in (("client", "bluecrest"), ("metrics", "monitoring")):
            name = "bluecrest-acceptance-" + secrets.token_hex(4)
            pod = {
                "automountServiceAccountToken": False,
                "restartPolicy": "Never",
                "securityContext": {
                    "runAsNonRoot": True,
                    "runAsUser": 10001,
                    "seccompProfile": {"type": "RuntimeDefault"},
                },
                "containers": [
                    {
                        "name": "check",
                        "image": image,
                        "command": ["python", "-c", ACCEPTANCE_SCRIPT],
                        "env": [
                            {"name": "CHECK_MODE", "value": mode},
                            {"name": "TARGET_ENVIRONMENT", "value": self.environment},
                            {"name": "TARGET_CLUSTER", "value": target.cluster_ref},
                        ],
                        "resources": {
                            "requests": {"cpu": "25m", "memory": "64Mi"},
                            "limits": {"cpu": "250m", "memory": "128Mi"},
                        },
                        "securityContext": {
                            "allowPrivilegeEscalation": False,
                            "readOnlyRootFilesystem": True,
                            "capabilities": {"drop": ["ALL"]},
                        },
                    }
                ],
            }
            if mode == "client":
                pod["volumes"] = [{"name": "auth", "secret": {"secretName": "ops-gateway-auth"}}]
                pod["containers"][0]["volumeMounts"] = [
                    {"name": "auth", "mountPath": "/auth", "readOnly": True}
                ]
            document = {
                "apiVersion": "batch/v1",
                "kind": "Job",
                "metadata": {
                    "name": name,
                    "namespace": namespace,
                    "labels": {"bluecrest.environment": self.environment},
                },
                "spec": {
                    "backoffLimit": 0,
                    "activeDeadlineSeconds": 150,
                    "ttlSecondsAfterFinished": 300,
                    "template": {
                        "metadata": {
                            "labels": {"app": "market-explorer", "access": "market-explorer"}
                        },
                        "spec": pod,
                    },
                },
            }
            self.manifest(name, document)
            try:
                # Explicit namespace overrides the wrapper's default bluecrest.
                self.kube(
                    "wait",
                    "--for=condition=complete",
                    "job/" + name,
                    "--timeout=160s",
                    namespace=namespace,
                )
            finally:
                self.kube("delete", "job", name, "--ignore-not-found=true", namespace=namespace)

    def deploy(self):
        self.mutation()
        c = self.config()
        if self.run("git", "status", "--porcelain"):
            raise AzureError("Commit reviewed source before building an identified image")
        self.credentials()
        registry = self.register_target()
        image = self.env.get("BLUECREST_IMAGE_DIGEST", "")
        if not re.fullmatch(
            re.escape(c["AZURE_CONTAINER_REGISTRY_ENDPOINT"])
            + r"/market-explorer@sha256:[0-9a-f]{64}",
            image,
        ):
            raise AzureError(
                "Explicit immutable promoted registry image digest required; deploy never rebuilds"
            )
        self.install_monitoring()
        self.run(
            "helm",
            "upgrade",
            "--install",
            "market-explorer",
            "infra/helm/market-explorer",
            "--kubeconfig",
            str(self.kubeconfig),
            "--kube-context",
            "bluecrest-" + self.environment,
            "-n",
            "bluecrest",
            "--create-namespace",
            "-f",
            "infra/azure/values.yaml",
            "--set-string",
            "image.repository=" + image.split("@", 1)[0],
            "--set-string",
            "image.digest=" + image.split("@", 1)[1],
            "--set-file",
            "target.registryJson=" + str(registry),
            "--set-string",
            "target.environment=" + self.environment,
            "--wait",
            "--atomic",
            "--timeout",
            "5m",
            timeout=330,
        )
        return self.verify(expected_image=image)

    def verify(self, expected_image=None):
        self.check()
        if not self.kubeconfig.exists():
            raise AzureError(
                "Dedicated kubeconfig absent; obtain credentials for the checked sandbox explicitly"
            )
        c = self.config()
        cluster = self.az("aks", "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c["AZURE_AKS_NAME"])
        try:
            config = json.loads(
                self.run(
                    "kubectl",
                    "--kubeconfig",
                    str(self.kubeconfig),
                    "--context",
                    "bluecrest-" + self.environment,
                    "config",
                    "view",
                    "--minify",
                    "-o",
                    "json",
                )
            )
            server = urlparse(config["clusters"][0]["cluster"]["server"]).hostname
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise AzureError("Malformed dedicated kubeconfig observation") from exc
        if not server or server not in {cluster.get("fqdn"), cluster.get("privateFqdn")}:
            raise AzureError("Dedicated kubeconfig endpoint differs from selected AKS cluster")
        self.register_target()
        self.kube("rollout", "status", "deployment/market-explorer", "--timeout=180s")
        try:
            deployment = json.loads(self.kube("get", "deployment", "market-explorer", "-o", "json"))
            images = [x["image"] for x in deployment["spec"]["template"]["spec"]["containers"]]
            endpoint = (
                self.config()["AZURE_CONTAINER_REGISTRY_ENDPOINT"] + "/market-explorer@sha256:"
            )
            if (
                len(images) != 1
                or not images[0].startswith(endpoint)
                or (expected_image and images != [expected_image])
            ):
                raise AzureError("Installed image differs from intended build/registry")
            if (
                deployment["status"].get("updatedReplicas") != 1
                or deployment["status"].get("availableReplicas") != 1
            ):
                raise AzureError("Deployment is not updated and available")
        except (ValueError, KeyError, TypeError) as exc:
            raise AzureError("Malformed deployment observation") from exc
        self.verify_dataplane(images[0])
        with self.forward() as url:
            args = [
                "uv",
                "run",
                "python",
                "scripts/browser-smoke.py",
                "--url",
                url,
                "--screenshots",
                str(self.directory / "screenshots"),
            ]
            browser = self.env.get("DEMO_BROWSER_EXECUTABLE")
            chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if not browser and sys.platform == "darwin" and Path(chrome).is_file():
                browser = chrome
            if browser:
                args += ["--browser-executable", browser]
            self.run(*args, timeout=180)
        return {
            "outcome": "passed",
            "image": images[0],
            "scope": "rollout, immutable image, Service HTTP, authenticated gateway, fresh app/gateway Prometheus samples and browser; deny-path CNI enforcement not established",
        }

    @contextlib.contextmanager
    def forward(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        args = [
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            "bluecrest-" + self.environment,
            "-n",
            "bluecrest",
            "port-forward",
            "--address",
            "127.0.0.1",
            "service/market-explorer",
            f"{port}:8501",
        ]
        with subprocess.Popen(
            args, env=self.env, cwd=self.root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ) as child:
            try:
                url = f"http://127.0.0.1:{port}"
                for _ in range(30):
                    if child.poll() is not None:
                        raise AzureError("Azure port-forward exited before readiness")
                    try:
                        with urlopen(url + "/_stcore/health", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise AzureError("Azure port-forward readiness timeout")
                yield url
            finally:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)

    def down(self):
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud mutation disabled")
        c = self.config(partial=True)
        if self.env.get("BLUECREST_AZURE_DELETE_ENV") != c["AZURE_ENV_NAME"]:
            raise AzureError(
                "Deletion requires exact BLUECREST_AZURE_DELETE_ENV environment confirmation"
            )
        # An absent RG does not prove that remote Terraform state is clean.
        self.auth_group(c, allow_absent=True)
        if (
            self.environment == "prod"
            and self.env.get("BLUECREST_AZURE_PROD_REVIEW") != "destroy-reviewed-prod"
        ):
            raise AzureError("Prod destruction requires separate explicit review confirmation")
        self.preflight()
        self.run("azd", "down", "--environment", self.environment, timeout=1800)
        return {
            "outcome": "passed",
            "scope": "selected Terraform-owned azd teardown returned; backend/shared resources retained",
        }

    def access(self):
        self.check()
        return {
            "outcome": "configured",
            "command": [
                "kubectl",
                "--kubeconfig",
                str(self.kubeconfig),
                "--context",
                "bluecrest-" + self.environment,
                "-n",
                "bluecrest",
                "port-forward",
                "--address",
                "127.0.0.1",
                "service/market-explorer",
                "18501:8501",
            ],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "doctor",
            "validate",
            "check",
            "preflight",
            "plan",
            "provision",
            "deploy",
            "verify",
            "access",
            "down",
        ],
    )
    parser.add_argument("--environment", choices=["dev", "uat", "prod"], required=True)
    args = parser.parse_args()
    controller = Azure(environment=args.environment)
    try:
        with controller.locked():
            result = getattr(controller, args.action)()
    except (ValueError, KeyError, TypeError, IndexError):
        result = {
            "outcome": "failed",
            "reason": "Malformed configuration or CLI output",
            "action": args.action,
        }
        code = 1
    except (AzureError, OSError) as exc:
        result = {"outcome": "blocked or failed", "reason": str(exc), "action": args.action}
        code = 1
    else:
        code = 0
    result["action"] = args.action
    (controller.directory / (args.action + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
