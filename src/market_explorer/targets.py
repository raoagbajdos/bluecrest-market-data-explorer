"""Trusted deployment selection, independent of model proposals and context names.

Example: dev and prod may both contain a Deployment called market-explorer.
Their namespace and cluster UIDs differ, so the derived references differ too.
A dev lesson or gateway response therefore cannot become prod evidence merely
because its workload name matches. A configured identity is not an observation:
the gateway still verifies TLS endpoint and live namespace UIDs before reads.
"""

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any, Literal, Mapping
from urllib.parse import urlparse

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ENVIRONMENTS = ("dev", "uat", "prod")
LOCAL = "kind-bluecrest-demo"
ALLOWED_WORKLOADS = frozenset({"market-explorer", "incident-demo"})


def reference(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def endpoint(value: str) -> str:
    """Compare URLs structurally; a familiar hostname inside a query is no proof."""
    try:
        parsed = urlparse(value)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ValueError
        return f"https://{parsed.hostname.lower()}:{parsed.port or 443}"
    except (ValueError, TypeError):
        raise ValueError("Invalid approved API endpoint") from None


class Target(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    environment: Literal["kind-bluecrest-demo", "dev", "uat", "prod"]
    platform: Literal["kind", "aks"]
    context: str
    namespace: Literal["bluecrest"] = "bluecrest"
    workloads: tuple[str, ...] = ("market-explorer", "incident-demo")
    cluster_resource_id: str
    cluster_uid: str | None = None
    namespace_uid: str | None = None
    api_server: str | None = None
    tenant_id: str | None = None
    subscription_id: str | None = None

    @field_validator("workloads", mode="before")
    @classmethod
    def immutable_workloads(cls, value):
        return tuple(value) if isinstance(value, list) else value

    @model_validator(mode="after")
    def scope(self):
        if not self.workloads or len(set(self.workloads)) != len(self.workloads):
            raise ValueError("Invalid approved workloads")
        if not set(self.workloads) <= ALLOWED_WORKLOADS:
            raise ValueError("Unsupported workload authority")
        if self.platform == "kind":
            if (
                self.environment != LOCAL
                or self.context != LOCAL
                or self.cluster_resource_id != "kind://bluecrest-demo"
                or self.tenant_id is not None
                or self.subscription_id is not None
            ):
                raise ValueError("Named local cluster guard mismatch")
        else:
            if (
                self.environment not in ENVIRONMENTS
                or self.context != f"bluecrest-{self.environment}"
            ):
                raise ValueError("Azure environment/context mismatch")
            if any(
                not isinstance(v, str)
                or not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", v)
                for v in (self.tenant_id, self.subscription_id)
            ):
                raise ValueError("Explicit Azure identity required")
            prefix = f"/subscriptions/{self.subscription_id}/resourcegroups/".lower()
            if (
                not self.cluster_resource_id.lower().startswith(prefix)
                or "/providers/microsoft.containerservice/managedclusters/"
                not in self.cluster_resource_id.lower()
            ):
                raise ValueError("Cluster resource outside approved subscription")
            if not self.configured:
                raise ValueError("Azure target needs observed cluster/namespace identity")
        for value in (self.cluster_uid, self.namespace_uid):
            if value is not None and not re.fullmatch(r"[A-Za-z0-9-]{1,128}", value):
                raise ValueError("Invalid observed identity")
        if self.api_server is not None:
            endpoint(self.api_server)
        return self

    @property
    def configured(self) -> bool:
        return bool(self.cluster_uid and self.namespace_uid and self.api_server)

    @property
    def cluster_ref(self) -> str:
        return reference(
            [self.platform, self.cluster_resource_id.lower(), self.cluster_uid, self.tenant_id]
        )

    def safe_identity(self, *, verified: bool = False) -> dict:
        return {
            "environment": self.environment,
            "cluster_ref": self.cluster_ref,
            "namespace": self.namespace,
            "target_ref": reference(self.model_dump(mode="json")),
            "verified": verified,
        }


class TargetIdentity(BaseModel):
    """Disclosable identity references; raw tenant, endpoint and resource IDs stay local."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    environment: Literal["kind-bluecrest-demo", "dev", "uat", "prod"]
    cluster_ref: str = Field(pattern=r"^[a-f0-9]{64}$")
    namespace: Literal["bluecrest"]
    target_ref: str = Field(pattern=r"^[a-f0-9]{64}$")
    verified: bool


def load_target(environ: Mapping[str, str] | None = None) -> Target:
    """Only trusted process configuration selects a registry or environment."""
    env = os.environ if environ is None else environ
    selected = env.get("OPS_TARGET", LOCAL)
    if selected not in (*ENVIRONMENTS, LOCAL):
        raise ValueError("Unsupported trusted environment")
    configured = env.get("OPS_TARGET_REGISTRY")
    default_path = Path(env.get("MARKET_PROJECT_ROOT", ".")) / ".local/demo/target-registry.json"
    path = Path(configured) if configured else default_path
    try:
        if configured or path.exists():
            with path.open("rb") as stream:
                raw = stream.read(65537)
            if len(raw) > 65536:
                raise ValueError
            body = json.loads(raw)
            if (
                not isinstance(body, dict)
                or set(body) != {"schema_version", "targets"}
                or body["schema_version"] != "1"
                or not isinstance(body["targets"], dict)
                or not 1 <= len(body["targets"]) <= 4
            ):
                raise ValueError
            targets = {key: Target.model_validate(v) for key, v in body["targets"].items()}
            if any(key != value.environment for key, value in targets.items()):
                raise ValueError
            target = targets[selected]
            if not target.configured:
                raise ValueError
        elif selected == LOCAL:
            # A standalone UI may describe unavailable local telemetry. This
            # placeholder cannot open an API connection or claim verified health.
            target = Target(
                environment=LOCAL,
                platform="kind",
                context=LOCAL,
                cluster_resource_id="kind://bluecrest-demo",
            )
        else:
            raise ValueError
        if env.get("OPS_NAMESPACE", target.namespace) != target.namespace:
            raise ValueError
        if env.get("OPS_KUBE_CONTEXT", target.context) != target.context:
            raise ValueError
        if "OPS_WORKLOADS" in env and tuple(env["OPS_WORKLOADS"].split(",")) != target.workloads:
            raise ValueError
        return target
    except (OSError, ValueError, KeyError, TypeError):
        raise ValueError("Trusted target configuration missing or inconsistent") from None


def verify_api_target(api: Any, target: Target, *, namespace_reader=None, environ=None) -> dict:
    """Perform identity probes, never workload observations, until identity matches."""
    env = os.environ if environ is None else environ
    if not target.configured:
        raise ValueError("Observed cluster identity required before Kubernetes access")
    observed = endpoint(api.configuration.host)
    assert target.api_server is not None  # configured was checked before any API probe
    allowed = {endpoint(target.api_server)}
    if env.get("OPS_IN_CLUSTER") == "true":
        host = env.get("KUBERNETES_SERVICE_HOST")
        port = env.get("KUBERNETES_SERVICE_PORT_HTTPS", "443")
        if host and port.isdigit():
            allowed.add(endpoint(f"https://{host}:{port}"))
    if (
        observed not in allowed
        or api.configuration.verify_ssl is not True
        or getattr(api.configuration, "assert_hostname", None) not in (None, True)
    ):
        raise ValueError("API endpoint or TLS verification differs from approved target")
    if namespace_reader is None:
        from kubernetes import client

        namespace_reader = client.CoreV1Api(api).read_namespace
    for namespace, uid in (
        ("kube-system", target.cluster_uid),
        (target.namespace, target.namespace_uid),
    ):
        result = namespace_reader(namespace, _request_timeout=5)
        if result.metadata.uid != uid:
            raise ValueError("Observed cluster/namespace identity mismatch")
    return target.safe_identity(verified=True)


def request_target_matches(headers: Mapping[str, str], target: Target) -> bool:
    """Wrong environments fail before a worker or an API client is started.

    Legacy local operator probes may omit headers only for the named local demo.
    Cloud gateways require both explicit references; neither comes from the model.
    """
    environment = headers.get("x-bluecrest-environment")
    cluster = headers.get("x-bluecrest-cluster")
    if environment is None and cluster is None:
        return target.environment == LOCAL
    return environment == target.environment and cluster == target.cluster_ref
