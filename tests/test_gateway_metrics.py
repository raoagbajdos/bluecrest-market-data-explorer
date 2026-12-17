from fastapi.testclient import TestClient

from market_explorer import ops_gateway
from market_explorer.metrics import Instruments


def test_actual_rejected_gateway_request_counted_once(monkeypatch):
    metrics = Instruments()
    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "test-only-local-token")
    monkeypatch.setattr(ops_gateway, "record_gateway", metrics.record_gateway)
    client = TestClient(ops_gateway.app)
    assert client.post("/v1/get_workload_health", json={}).status_code == 401
    assert (
        metrics.registry.get_sample_value(
            "ops_gateway_requests_total",
            {"operation": "get_workload_health", "status": "unauthorized"},
        )
        == 1
    )
    headers = {"Authorization": "Bearer test-only-local-token"}
    assert (
        client.post(
            "/v1/get_workload_health", json={"namespace": "secrets"}, headers=headers
        ).status_code
        == 400
    )
    assert (
        metrics.registry.get_sample_value(
            "ops_gateway_requests_total", {"operation": "get_workload_health", "status": "rejected"}
        )
        == 1
    )
    assert (
        client.post("/v1/get_workload_health", content="x" * 8193, headers=headers).status_code
        == 413
    )
    assert (
        metrics.registry.get_sample_value(
            "ops_gateway_requests_total", {"operation": "get_workload_health", "status": "rejected"}
        )
        == 2
    )
