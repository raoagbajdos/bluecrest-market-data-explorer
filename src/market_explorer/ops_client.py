"""Streamlit and MCP use HTTP only; no Kubernetes credentials enter this client."""

import os

import requests

from market_explorer.ops_service import OPERATIONS, envelope
from market_explorer.targets import load_target


class OpsClient:
    def __init__(self, url=None, token=None):
        self.target = load_target()
        self.url = (url or os.environ.get("OPS_GATEWAY_URL", "http://127.0.0.1:8080")).rstrip("/")
        self.token = token if token is not None else os.environ.get("OPS_GATEWAY_TOKEN", "")

    @classmethod
    def from_env(cls):
        return cls()

    def call(self, operation, arguments=None):
        if operation not in OPERATIONS:
            raise ValueError("Unsupported operation")
        if not self.token:
            return envelope(state="unavailable", error="Operations gateway token is not configured")
        try:
            with requests.post(
                self.url + "/v1/" + operation,
                json=arguments or {},
                headers={
                    "Authorization": "Bearer " + self.token,
                    "X-Bluecrest-Environment": self.target.environment,
                    "X-Bluecrest-Cluster": self.target.cluster_ref,
                },
                timeout=(2, 8),
                stream=True,
                allow_redirects=False,
            ) as response:
                if response.is_redirect:
                    raise ValueError("Gateway redirects are forbidden")
                response.raise_for_status()
                raw = bytearray()
                for chunk in response.iter_content(8192):
                    raw.extend(chunk)
                    if len(raw) > 256000:
                        raise ValueError("Gateway response exceeds byte budget")
            import json

            value = json.loads(raw)
            observed = value.get("target") if isinstance(value, dict) else None
            if isinstance(observed, dict):
                expected = self.target.safe_identity(verified=True)
                if observed != expected:
                    raise ValueError("Gateway target identity differs from trusted client")
            elif self.target.environment != "kind-bluecrest-demo":
                raise ValueError("Cloud gateway target identity absent")
            return value
        except (requests.RequestException, ValueError):
            return envelope(
                state="unavailable",
                error="Operations gateway request failed; no demonstration fallback",
            )
