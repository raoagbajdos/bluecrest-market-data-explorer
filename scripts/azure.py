"""Optional Azure lifecycle for one explicit dev, uat or prod environment.

Plan and independently review infrastructure before provisioning; deploy a
previously promoted image digest afterwards. Each environment keeps its own
metadata, kubeconfig and evidence under ``.local/azure``. Local setup and ordinary
CI do not provision cloud resources.
"""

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
ACCEPTANCE_SCRIPT = r"""
import json, math, os, time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen


def get(url, *, body=None, headers=None):
    request = Request(url, data=body, headers=headers or {})
    with urlopen(request, timeout=10) as response:
        if response.status != 200:
            raise RuntimeError("Non-success acceptance response")
        return response.read(262145)


if os.environ["CHECK_MODE"] == "client":
    if get("http://market-explorer.bluecrest.svc:8501/_stcore/health").strip() != b"ok":
        raise RuntimeError("Application Service health failed")
    headers = {
        "Authorization": "Bearer " + Path("/auth/token").read_text().strip(),
        "Content-Type": "application/json",
        "X-Bluecrest-Environment": os.environ["TARGET_ENVIRONMENT"],
        "X-Bluecrest-Cluster": os.environ["TARGET_CLUSTER"],
    }
    response = json.loads(
        get(
            "http://ops-gateway.bluecrest.svc:8080/v1/get_workload_health",
            body=b"{}",
            headers=headers,
        )
    )
    if response.get("state") != "connected":
        raise RuntimeError("Gateway Kubernetes source is unavailable")
else:
    queries = [
        'up{namespace="bluecrest",service="market-explorer"}',
        'up{namespace="bluecrest",service="ops-gateway"}',
    ]
    for selector in queries:
        # PromQL instant-vector timestamps reflect query evaluation. timestamp(up)
        # inspects the source scrape timestamp and rejects stale successful scrapes.
        query = selector + " == 1 and (time() - timestamp(" + selector + ") < 90)"
        for attempt in range(12):
            response = json.loads(
                get(
                    "http://bluecrest-monitoring-kube-prometheus.monitoring.svc:9090/api/v1/query?"
                    + urlencode({"query": query})
                )
            )
            samples = response.get("data", {}).get("result", [])
            if (
                response.get("status") == "success"
                and samples
                and all(
                    math.isfinite(float(sample["value"][1]))
                    and float(sample["value"][1]) == 1
                    and 0 <= time.time() - float(sample["value"][0]) <= 90
                    for sample in samples
                )
            ):
                break
            time.sleep(5)
        else:
            raise RuntimeError("Required fresh successful scrape samples absent")
print("Scoped acceptance passed")
"""
VERSIONS = {
    "az": "2.74.0",
    "azd": "1.41.0",
    "terraform": "1.17.3",
    "helm": "3.19.0",
    "kubelogin": "0.2.22",
}


class AzureError(RuntimeError):
    """Report a blocked prerequisite or failed scoped Azure operation."""

    pass


def execute(args, *, timeout=30, env=None, cwd=ROOT):
    """Run a bounded argument list and expose only sanitized failure context."""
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
    """Coordinate reviewed Terraform and Helm operations in one selected scope.

    Configuration comes from the supplied process environment, not an implicitly
    loaded dotenv file. An injected runner supports tests without cloud access.
    """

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
        """Validate explicit scope, using fewer fields before resources exist."""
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
        """Check pinned CLI versions without claiming authenticated Azure access."""
        measured = {}
        for tool, args in [
            ("az", ["version", "-o", "json"]),
            ("azd", ["version"]),
            ("terraform", ["version"]),
            ("helm", ["version", "--short"]),
            ("kubelogin", ["--version"]),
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
        return {"outcome": "passed", "tool_versions": measured, "authentication": "not tested"}

    def validate(self):
        """Check Terraform schemas, mocked security plans and Helm rendering.

        Backend initialization is disabled here. Passing these static checks
        does not prove cloud permissions, regional capacity or cluster access.
        """
        import yaml

        document = yaml.safe_load((self.root / "azure.yaml").read_text())
        if document.get("infra", {}).get("provider") != "terraform":
            raise AzureError("Terraform must be the sole active infrastructure owner")
        self.run("terraform", "-chdir=infra/terraform", "fmt", "-check", "-recursive")
        original_data = self.env["TF_DATA_DIR"]
        try:
            for relative in (
                "infra/terraform",
                "infra/terraform/backend-bootstrap",
                "infra/terraform/modules/platform",
            ):
                self.env["TF_DATA_DIR"] = str(
                    self.directory / ("validate-" + relative.rsplit("/", 1)[-1])
                )
                self.run(
                    "terraform",
                    "-chdir=" + relative,
                    "init",
                    "-backend=false",
                    "-input=false",
                    timeout=180,
                )
                self.run("terraform", "-chdir=" + relative, "validate")
            self.run(
                "terraform",
                "-chdir=infra/terraform/modules/platform",
                "test",
                "-no-color",
                timeout=180,
            )
        finally:
            self.env["TF_DATA_DIR"] = original_data
        # lint has no --api-versions; separately render the full profile against
        # the known installed CRD capability instead of suppressing its template.
        self.run(
            "helm",
            "lint",
            "infra/helm/market-explorer",
            "-f",
            "infra/azure/values.yaml",
            "--set",
            "monitoring.enabled=false",
        )
        for environment in ("dev", "uat", "prod"):
            self.run(
                "helm",
                "template",
                "market-explorer",
                "infra/helm/market-explorer",
                "-n",
                "bluecrest",
                "-f",
                "infra/azure/values.yaml",
                "--set-string",
                "target.environment=" + environment,
                "--api-versions",
                "monitoring.coreos.com/v1/ServiceMonitor",
            )
        return {
            "outcome": "passed",
            "scope": "offline provider schemas, three targeted provider-mocked security plans and three chart renders; no authenticated plan",
        }

    @contextlib.contextmanager
    def locked(self):
        """Serialize environment operations while allowing our own azd hooks.

        A hook inherits the live parent's token rather than taking a second
        conflicting lock; unrelated processes must acquire the kernel lock.
        """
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

    def preflight(self, capacity: bool = True) -> dict:
        """Check authenticated scope and required inputs without provisioning.

        Creation checks also query regional versions, SKU availability and quota.
        Destroy planning omits capacity checks because it creates no node pool.
        """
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
            ARM_SUBSCRIPTION_ID=c["AZURE_SUBSCRIPTION_ID"],
            ARM_TENANT_ID=c["AZURE_TENANT_ID"],
            TF_VAR_environment=self.environment,
            TF_VAR_subscription_id=c["AZURE_SUBSCRIPTION_ID"],
            TF_VAR_tenant_id=c["AZURE_TENANT_ID"],
            TF_VAR_location=self.env["AZURE_LOCATION"],
            TF_VAR_kubernetes_version=self.env["AZURE_KUBERNETES_VERSION"],
        )
        if capacity:
            self.regional_capacity()
        return {
            "outcome": "passed",
            "scope": "authenticated scope/configuration checks, no provisioning",
        }

    def regional_capacity(self) -> None:
        """Reject unsupported regional versions, SKU restrictions and missing quota.

        One D2s_v5 node needs two cores; reserve four for one upgrade surge node.
        A quota balance is a preflight observation, never a capacity reservation.
        """
        scope = [
            "--subscription",
            self.env["AZURE_SUBSCRIPTION_ID"],
            "--location",
            self.env["AZURE_LOCATION"],
            "-o",
            "json",
        ]
        versions = self.json("az", "aks", "get-versions", *scope)
        patches = {
            patch
            for version in versions.get("values", [])
            for patch in version.get("patchVersions", {})
            if not version.get("isPreview", False)
        }
        if self.env["AZURE_KUBERNETES_VERSION"] not in patches:
            raise AzureError("Selected Kubernetes patch is not a supported stable regional version")
        skus = json.loads(
            self.run(
                "az",
                "vm",
                "list-skus",
                "--size",
                "Standard_D2s_v5",
                "--all",
                "--resource-type",
                "virtualMachines",
                *scope,
            )
        )
        available = [
            sku
            for sku in skus
            if sku.get("name") == "Standard_D2s_v5" and not sku.get("restrictions")
        ]
        if not available:
            raise AzureError(
                "Selected node SKU is restricted or unavailable in the selected region"
            )
        usage = json.loads(self.run("az", "vm", "list-usage", *scope))
        quotas = {entry.get("name", {}).get("value", "").lower(): entry for entry in usage}
        for name in ("cores", "standarddsv5family"):
            entry = quotas.get(name, {})
            current, limit = entry.get("currentValue"), entry.get("limit")
            if (
                type(current) not in (int, float)
                or type(limit) not in (int, float)
                or limit - current < 4
            ):
                raise AzureError(
                    "Regional and Dsv5-family quota must each retain four available cores"
                )

    def backend_init(self) -> None:
        """Connect to the pre-existing state backend using this environment's key."""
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
            "-backend-config=subscription_id=" + self.env["AZURE_SUBSCRIPTION_ID"],
            "-backend-config=tenant_id=" + self.env["AZURE_TENANT_ID"],
            "-backend-config=use_azuread_auth=true",
            timeout=180,
        )

    def plan_binding(self) -> str:
        """Hash reviewed infrastructure bytes and exact trusted configuration.

        For example a dev plan and an identical prod module still have different
        bindings because environment and backend key differ. Editing one module
        byte or selecting a new region also invalidates the old approval.
        """
        source = {}
        for path in sorted((self.root / "infra/terraform").rglob("*")):
            relative = path.relative_to(self.root / "infra/terraform")
            if any(part in {".terraform", "backend-bootstrap"} for part in relative.parts):
                continue
            if path.is_file() and (
                path.suffix in {".tf", ".json", ".tfvars"} or path.name == ".terraform.lock.hcl"
            ):
                source[str(relative)] = hashlib.sha256(path.read_bytes()).hexdigest()
        config = {
            key: value
            for key, value in self.env.items()
            if key.startswith("TF_VAR_")
            or key
            in {
                "AZURE_ENV_NAME",
                "AZURE_SUBSCRIPTION_ID",
                "AZURE_TENANT_ID",
                "RS_STORAGE_ACCOUNT",
                "RS_CONTAINER_NAME",
                "RS_RESOURCE_GROUP",
            }
        }
        return hashlib.sha256(
            json.dumps({"source": source, "config": config}, sort_keys=True).encode()
        ).hexdigest()

    def validate_plan_scope(self, document: dict) -> None:
        """Treat state as untrusted: approval alone cannot authorise foreign resources.

        A dev state can accidentally import a prod AKS resource. Its address might
        look familiar, but its ARM ID and resource group expose the mismatch and
        block even a reviewed destroy plan. New resources lack IDs; their fixed
        module addresses, names, resource groups and ownership tags must still be
        known. Unknown values are allowed only for provider-computed create IDs.
        """
        subscription = self.env["AZURE_SUBSCRIPTION_ID"]
        group = "bluecrest-" + self.environment
        group_id = f"/subscriptions/{subscription}/resourceGroups/{group}"
        names = {
            "azurerm_resource_group.environment": group,
            "azurerm_virtual_network.environment": group + "-vnet",
            "azurerm_subnet.aks": "aks",
            "azurerm_subnet.endpoints": "private-endpoints",
            "azurerm_container_registry.application": "bc"
            + self.environment
            + self.env["TF_VAR_name_suffix"],
            "azurerm_private_dns_zone.registry": "privatelink.azurecr.io",
            "azurerm_private_dns_zone_virtual_network_link.registry": "registry",
            "azurerm_private_endpoint.registry": group + "-acr",
            "azurerm_kubernetes_cluster.environment": group + "-aks",
            "azurerm_network_security_group.aks": group + "-aks",
            "azurerm_network_security_group.endpoints": group + "-endpoints",
            "azurerm_role_assignment.image_pull": None,
            "azurerm_subnet_network_security_group_association.aks": None,
            "azurerm_subnet_network_security_group_association.endpoints": None,
        }
        network = group_id + "/providers/Microsoft.Network/"
        registry_id = (
            group_id
            + "/providers/Microsoft.ContainerRegistry/registries/"
            + names["azurerm_container_registry.application"]
        )
        ids = {
            "azurerm_resource_group.environment": group_id,
            "azurerm_virtual_network.environment": network + "virtualNetworks/" + group + "-vnet",
            "azurerm_subnet.aks": network + "virtualNetworks/" + group + "-vnet/subnets/aks",
            "azurerm_subnet.endpoints": network
            + "virtualNetworks/"
            + group
            + "-vnet/subnets/private-endpoints",
            "azurerm_container_registry.application": registry_id,
            "azurerm_private_dns_zone.registry": network + "privateDnsZones/privatelink.azurecr.io",
            "azurerm_private_dns_zone_virtual_network_link.registry": network
            + "privateDnsZones/privatelink.azurecr.io/virtualNetworkLinks/registry",
            "azurerm_private_endpoint.registry": network + "privateEndpoints/" + group + "-acr",
            "azurerm_kubernetes_cluster.environment": group_id
            + "/providers/Microsoft.ContainerService/managedClusters/"
            + group
            + "-aks",
            "azurerm_network_security_group.aks": network
            + "networkSecurityGroups/"
            + group
            + "-aks",
            "azurerm_network_security_group.endpoints": network
            + "networkSecurityGroups/"
            + group
            + "-endpoints",
            "azurerm_subnet_network_security_group_association.aks": network
            + "virtualNetworks/"
            + group
            + "-vnet/subnets/aks",
            "azurerm_subnet_network_security_group_association.endpoints": network
            + "virtualNetworks/"
            + group
            + "-vnet/subnets/private-endpoints",
        }
        tag_types = {
            "azurerm_resource_group",
            "azurerm_virtual_network",
            "azurerm_container_registry",
            "azurerm_kubernetes_cluster",
            "azurerm_network_security_group",
        }
        reference_keys = {
            "scope",
            "virtual_network_id",
            "subnet_id",
            "vnet_subnet_id",
            "network_security_group_id",
            "private_connection_resource_id",
            "private_dns_zone_ids",
        }

        def owned_id(value):
            return isinstance(value, str) and (
                value.lower() == group_id.lower()
                or value.lower().startswith(group_id.lower() + "/")
            )

        def references(value, unknown, allow_unknown):
            if isinstance(value, dict):
                unknown = unknown if isinstance(unknown, dict) else {}
                for key, child in value.items():
                    if key in reference_keys:
                        if child is None:
                            if not allow_unknown or unknown.get(key) is not True:
                                raise AzureError("Required plan ownership reference is unknown")
                            continue
                        for reference in child if isinstance(child, list) else [child]:
                            if not owned_id(reference):
                                raise AzureError(
                                    "Plan reference outside selected owned resource group"
                                )
                    else:
                        references(child, unknown.get(key), allow_unknown)
            elif isinstance(value, list):
                for index, child in enumerate(value):
                    nested = (
                        unknown[index]
                        if isinstance(unknown, list) and index < len(unknown)
                        else None
                    )
                    references(child, nested, allow_unknown)

        changes = document.get("resource_changes")
        if not isinstance(changes, list) or not changes:
            raise AzureError("Plan managed resource collection missing or empty")
        seen = set()
        for resource in changes:
            address = resource.get("address", "")
            short = address.removeprefix("module.platform.")
            if (
                resource.get("mode") != "managed"
                or not address.startswith("module.platform.")
                or short not in names
                or address in seen
            ):
                raise AzureError("Unknown or duplicate managed resource in selected plan")
            seen.add(address)
            kind = short.split(".", 1)[0]
            if resource.get("type") != kind:
                raise AzureError("Plan address/type mismatch")
            change = resource.get("change", {})
            actions = change.get("actions", [])
            if not actions or not set(actions) <= {"no-op", "create", "update", "delete"}:
                raise AzureError("Unsupported plan action")
            for phase in ("before", "after"):
                values = change.get(phase)
                if values is None:
                    continue
                if not isinstance(values, dict):
                    raise AzureError("Malformed managed resource values")
                identifier = values.get("id")
                if identifier is not None:
                    expected_id = ids.get(short)
                    matches = (
                        (isinstance(identifier, str) and identifier.lower() == expected_id.lower())
                        if expected_id
                        else bool(
                            re.fullmatch(
                                re.escape(
                                    registry_id
                                    + "/providers/Microsoft.Authorization/roleAssignments/"
                                )
                                + r"[a-fA-F0-9-]{36}",
                                str(identifier),
                                flags=re.IGNORECASE,
                            )
                        )
                    )
                    if not matches:
                        raise AzureError(
                            "Plan resource ID outside exact selected resource identity"
                        )
                if phase == "before" and not identifier:
                    raise AzureError("Existing resource has no enforceable ARM ownership identity")
                if (
                    phase == "after"
                    and not identifier
                    and (
                        "create" not in actions
                        or change.get("after_unknown", {}).get("id") is not True
                    )
                ):
                    raise AzureError(
                        "Unknown resource identity is only valid for a computed create ID"
                    )
                if names[short] is not None and values.get("name") != names[short]:
                    raise AzureError("Plan resource name differs from fixed environment identity")
                if (
                    kind
                    not in {
                        "azurerm_resource_group",
                        "azurerm_role_assignment",
                        "azurerm_subnet_network_security_group_association",
                    }
                    and values.get("resource_group_name") != group
                ):
                    raise AzureError("Plan resource group differs from selected environment")
                if kind in tag_types:
                    tags = values.get("tags") or {}
                    expected = {
                        "owner": "azd-bluecrest-demo",
                        "environment": self.environment,
                        "application": "bluecrest-market-explorer",
                        "infra_owner": "terraform",
                    }
                    if any(tags.get(key) != value for key, value in expected.items()):
                        raise AzureError("Plan resource ownership tags missing or foreign")
                if (
                    kind == "azurerm_role_assignment"
                    and values.get("role_definition_name") != "AcrPull"
                ):
                    raise AzureError("Plan role assignment is not the fixed image-pull role")
                required_references = {
                    "azurerm_role_assignment": {"scope"},
                    "azurerm_subnet_network_security_group_association": {
                        "subnet_id",
                        "network_security_group_id",
                    },
                }.get(kind, set())
                unknown_references = (
                    change.get("after_unknown", {})
                    if phase == "after" and "create" in actions
                    else {}
                )
                if any(
                    key not in values and unknown_references.get(key) is not True
                    for key in required_references
                ):
                    raise AzureError("Required plan ownership references missing")
                references(
                    values,
                    change.get("after_unknown", {}) if phase == "after" else {},
                    phase == "after" and "create" in actions,
                )

    def plan(self, destroy: bool = False) -> dict:
        """Save an authenticated plan and a one-hour review binding, without apply.

        The digest identifies exact plan bytes. Scope validation rejects foreign
        resources before an operator can approve either provision or destruction.
        """
        self.preflight(capacity=not destroy)
        self.backend_init()
        stem = "destroy" if destroy else "provision"
        plan = self.directory / (stem + ".tfplan")
        args = ["terraform", "-chdir=infra/terraform", "plan", "-input=false", "-out=" + str(plan)]
        if destroy:
            args.append("-destroy")
        self.run(*args, timeout=300)
        plan.chmod(0o600)
        self.validate_plan_scope(
            self.json("terraform", "-chdir=infra/terraform", "show", "-json", str(plan))
        )
        digest = hashlib.sha256(plan.read_bytes()).hexdigest()
        metadata = {
            "environment": self.environment,
            "operation": stem,
            "plan_digest": digest,
            "binding": self.plan_binding(),
            "expires_at": time.time() + 3600,
        }
        record = self.directory / (stem + "-review.json")
        record.write_text(json.dumps(metadata, sort_keys=True))
        record.chmod(0o600)
        return {
            "outcome": "passed",
            "scope": "authenticated Terraform plan only",
            "operation": stem,
            "plan_digest": digest,
            "review": "Set BLUECREST_AZURE_REVIEWED_PLAN to this digest after independent review; expires in one hour",
        }

    def plan_down(self) -> dict:
        """Prepare a separate destroy plan; never reuse a provisioning approval."""
        return self.plan(destroy=True)

    def apply_reviewed(self, operation: str) -> None:
        """Apply exactly the saved binary, never implicitly generate a new plan."""
        plan = self.directory / (operation + ".tfplan")
        try:
            metadata = json.loads((self.directory / (operation + "-review.json")).read_text())
            digest = hashlib.sha256(plan.read_bytes()).hexdigest()
            valid = (
                metadata["environment"] == self.environment
                and metadata["operation"] == operation
                and metadata["plan_digest"] == digest
                and self.env.get("BLUECREST_AZURE_REVIEWED_PLAN") == digest
                and metadata["binding"] == self.plan_binding()
                and 0 < metadata["expires_at"] - time.time() <= 3600
            )
        except (OSError, ValueError, KeyError, TypeError):
            valid = False
        if not valid:
            raise AzureError("Exact unexpired reviewed plan/configuration/source approval required")
        self.validate_plan_scope(
            self.json("terraform", "-chdir=infra/terraform", "show", "-json", str(plan))
        )
        self.backend_init()
        self.run(
            "terraform", "-chdir=infra/terraform", "apply", "-input=false", str(plan), timeout=1800
        )
        # A successful application consumes the local approval; Terraform also
        # rejects stale state serials, which local hashing cannot establish.
        (self.directory / (operation + "-review.json")).unlink()

    def provision(self):
        """Apply the approved infrastructure plan and export outputs into azd.

        Require explicit cloud opt-in. This creates infrastructure only; image
        promotion, application deployment and live acceptance are separate steps.
        """
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud provisioning disabled")
        self.preflight()
        # azd is the metadata/hook wrapper. Its built-in provision command is
        # intentionally guarded: it would generate another plan behind approval.
        self.env["BLUECREST_AZURE_HOOK_ONLY"] = "1"
        self.run("azd", "hooks", "run", "preprovision", "--environment", self.environment)
        self.apply_reviewed("provision")
        outputs = self.json("terraform", "-chdir=infra/terraform", "output", "-json")
        names = (
            "AZURE_RESOURCE_GROUP",
            "AZURE_AKS_NAME",
            "AZURE_CLUSTER_RESOURCE_ID",
            "AZURE_CONTAINER_REGISTRY_NAME",
            "AZURE_CONTAINER_REGISTRY_ENDPOINT",
        )
        # Persist outputs for later commands. Updating this child process and
        # azd metadata does not export values into the caller's existing shell.
        for name in names:
            value = outputs.get(name, {}).get("value")
            if not isinstance(value, str) or not value or "\n" in value:
                raise AzureError("Malformed Terraform output: " + name)
            self.env[name] = value
            self.run("azd", "env", "set", name, value, "--environment", self.environment)
        return {
            "outcome": "passed",
            "scope": "exact reviewed Terraform plan applied; azd metadata exported; deployment unverified",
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
        """Read Azure identities and ownership tags without changing resources.

        ARM access does not establish Kubernetes reachability or permissions.
        """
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

    def require_mutation(self) -> None:
        """Even acceptance Jobs mutate the cluster and need the same explicit opt-in."""
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud mutation disabled: explicit BLUECREST_ENABLE_AZURE=1 required")

    def mutation(self):
        self.require_mutation()
        self.doctor()
        self.check()

    def credentials(self):
        """Write Entra-based credentials to the dedicated environment kubeconfig.

        This does not grant network access: the caller still needs routing and
        DNS connectivity to the private AKS API endpoint.
        """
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

    def register_target(self, *, bootstrap: bool = False):
        """Bind the target registry to observed ARM, TLS and Kubernetes identities.

        Bootstrap may create the owned application namespace after cluster
        identity checks. Ordinary verification requires that namespace to exist.
        """
        c = self.config()
        cluster = self.az("aks", "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c["AZURE_AKS_NAME"])
        expected_id = (
            f"/subscriptions/{c['AZURE_SUBSCRIPTION_ID']}/resourceGroups/"
            f"{c['AZURE_RESOURCE_GROUP']}/providers/Microsoft.ContainerService/managedClusters/{c['AZURE_AKS_NAME']}"
        )
        if (
            str(cluster.get("id", "")).lower() != expected_id.lower()
            or cluster.get("name") != c["AZURE_AKS_NAME"]
        ):
            raise AzureError("AKS identity outside selected ARM scope")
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
        connection = config["clusters"][0]["cluster"]
        endpoint = connection["server"]
        if (
            connection.get("insecure-skip-tls-verify")
            or connection.get("tls-server-name")
            or urlparse(endpoint).scheme != "https"
        ):
            raise AzureError("AKS TLS verification must remain enabled")
        parsed = urlparse(endpoint)
        if (
            parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
            or parsed.port not in {None, 443}
        ):
            raise AzureError("Private AKS API URL must use the verified HTTPS endpoint")
        if urlparse(endpoint).hostname != cluster.get("privateFqdn") or not cluster.get(
            "apiServerAccessProfile", {}
        ).get("enablePrivateCluster"):
            raise AzureError("Private AKS endpoint identity mismatch")
        system = json.loads(self.kube("get", "namespace", "kube-system", "-o", "json"))
        system_metadata = system.get("metadata", {})
        cluster_uid = system_metadata.get("uid")
        if (
            system_metadata.get("name") != "kube-system"
            or not isinstance(cluster_uid, str)
            or not re.fullmatch(r"[A-Za-z0-9-]{1,128}", cluster_uid)
        ):
            raise AzureError("Observed kube-system cluster identity missing or malformed")
        # ARM identity, private TLS endpoint and kube-system UID have all been
        # checked before this first namespace bootstrap mutation. No workload
        # observation is allowed before the resulting namespace UID is recorded.
        namespace = self.namespace_identity(bootstrap=bootstrap)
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
        from market_explorer.targets import Target

        # Validate trusted configuration before any registry becomes consumable.
        Target.model_validate(target)
        path = self.directory / "target-registry.json"
        path.write_text(
            json.dumps({"schema_version": "1", "targets": {self.environment: target}}, indent=2)
            + "\n"
        )
        path.chmod(0o600)
        return path

    def namespace_identity(self, *, bootstrap: bool = False) -> dict:
        """Observe the owned namespace, creating it only during explicit bootstrap."""
        observed = self.kube("get", "namespace", "bluecrest", "--ignore-not-found", "-o", "json")
        if not observed:
            if not bootstrap:
                raise AzureError(
                    "Owned namespace absent; run explicitly authorised deploy to bootstrap"
                )
            self.require_mutation()
            self.manifest(
                "bluecrest-namespace",
                {
                    "apiVersion": "v1",
                    "kind": "Namespace",
                    "metadata": {
                        "name": "bluecrest",
                        "labels": {
                            "bluecrest.environment": self.environment,
                            "bluecrest.owner": "azd-bluecrest-demo",
                        },
                    },
                },
                verb="create",
            )
            # create, rather than apply, refuses a namespace created concurrently.
            observed = self.kube("get", "namespace", "bluecrest", "-o", "json")
        namespace = json.loads(observed)
        metadata = namespace.get("metadata", {})
        labels = metadata.get("labels", {})
        if (
            metadata.get("name") != "bluecrest"
            or labels.get("bluecrest.environment") != self.environment
            or labels.get("bluecrest.owner") != "azd-bluecrest-demo"
            or not isinstance(metadata.get("uid"), str)
            or not re.fullmatch(r"[A-Za-z0-9-]{1,128}", metadata["uid"])
        ):
            raise AzureError("Refusing to adopt foreign, unlabelled or unidentified namespace")
        return namespace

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

    def manifest(self, name: str, document: dict, *, verb: str = "apply") -> None:
        """Private temporary manifests keep credentials out of argv and Terraform state."""
        self.require_mutation()
        path = self.directory / (name + ".json")
        path.write_text(json.dumps(document))
        path.chmod(0o600)
        try:
            self.kube(
                verb,
                "-f",
                str(path),
                namespace=document["metadata"].get("namespace", "bluecrest"),
            )
        finally:
            path.unlink(missing_ok=True)

    def install_monitoring(self) -> None:
        """Install the existing chart once per selected cluster, before its CR users."""
        self.require_mutation()
        observed = self.kube("get", "namespace", "monitoring", "--ignore-not-found", "-o", "json")
        labels = {
            "bluecrest.environment": self.environment,
            "bluecrest.owner": "azd-bluecrest-demo",
        }
        if observed:
            existing = json.loads(observed).get("metadata", {}).get("labels", {})
            if any(existing.get(key) != value for key, value in labels.items()):
                raise AzureError("Refusing to adopt a foreign monitoring namespace")
        else:
            self.manifest(
                "monitoring-namespace",
                {
                    "apiVersion": "v1",
                    "kind": "Namespace",
                    "metadata": {"name": "monitoring", "labels": labels},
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

    def verify_dataplane(self, image: str) -> None:
        """Finite clients use the deployed digest; neither receives API credentials.

        The bluecrest client has the existing app and access labels, so it exercises
        app ingress and gateway egress rules. A separate monitoring client queries
        Prometheus: giving the app direct Prometheus access would widen its policy.
        These positive probes do not establish deny-path policy enforcement.
        """
        self.require_mutation()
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
                            "labels": {"app": "bluecrest-acceptance", "access": "market-explorer"}
                        },
                        "spec": pod,
                    },
                },
            }
            try:
                self.manifest(name, document)
                # Explicit namespace overrides the wrapper's default bluecrest.
                self.kube(
                    "wait",
                    "--for=condition=complete",
                    "job/" + name,
                    "--timeout=160s",
                    namespace=namespace,
                )
            finally:
                # Remove only this uniquely named acceptance Job, including on
                # timeout; the Job TTL is a fallback if the controller stops.
                self.kube("delete", "job", name, "--ignore-not-found=true", namespace=namespace)

    def deploy(self):
        """Install monitoring and the promoted app digest, then run live checks.

        Require explicit opt-in, a clean tree and access to the selected private
        cluster. This controller neither builds nor pushes the registry image.
        """
        self.mutation()
        c = self.config()
        if self.run("git", "status", "--porcelain"):
            raise AzureError("Commit reviewed source before building an identified image")
        self.credentials()
        registry = self.register_target(bootstrap=True)
        # An immutable digest prevents tag drift. Source provenance still needs
        # separate promotion evidence; this format check does not establish it.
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
        """Exercise rollout, image identity, Service traffic, metrics and browser.

        Acceptance creates temporary Jobs, so even this verification needs cloud
        mutation opt-in. Positive traffic probes do not prove denied paths stay
        blocked; the returned evidence explicitly retains that limitation.
        """
        # This command includes acceptance Jobs, so reject before even an API
        # identity read when the operator has not authorised cluster mutations.
        self.require_mutation()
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
        """Yield a healthy app URL through a temporary loopback-only port forward.

        The chosen port is local to this check, and the child process is reaped
        whether browser verification succeeds, fails or raises an exception.
        """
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
                # Terminate only the child we started, escalating if it does not
                # exit promptly so failed checks do not leave background tunnels.
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)

    def down(self):
        """Apply the separately approved destroy plan for the confirmed environment.

        Production also needs its explicit destruction confirmation. Shared
        backend resources are outside this plan and remain available afterwards.
        """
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
        self.preflight(capacity=False)
        self.apply_reviewed("destroy")
        return {
            "outcome": "passed",
            "scope": "exact reviewed Terraform destroy plan applied; backend/shared resources retained",
        }

    def access(self):
        """Return a scoped port-forward command after read-only resource checks.

        This prints configuration only; it does not start a browser or tunnel.
        """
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
    """Run one serialized action and write its sanitized result beside local state."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=[
            "doctor",
            "validate",
            "check",
            "preflight",
            "plan",
            "plan-down",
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
            result = getattr(controller, args.action.replace("-", "_"))()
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
