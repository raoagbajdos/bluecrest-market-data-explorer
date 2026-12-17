"""Controlled producer/consumer names: static agreement is not scrape arrival."""

import importlib.util

import pytest
import yaml

spec = importlib.util.spec_from_file_location(
    "monitoring_contract", "infra/monitoring/verify-static.py"
)
assert spec and spec.loader
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)


@pytest.fixture
def contract(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / "infra/helm/market-explorer").mkdir(parents=True)
    (tmp_path / "scripts/demo.py").write_text(
        "ACCESS = {'prometheus': ('monitoring', 'bluecrest-monitoring-prom', 19090, 9090), 'grafana': ('monitoring', 'grafana', 13000, 80), 'alertmanager': ('monitoring', 'alerts', 19093, 9093)}"
    )
    (tmp_path / "scripts/verify-observability.sh").write_text(
        "get prometheus bluecrest-monitoring-prom\nget secret prometheus-bluecrest-monitoring-prom\nservice/bluecrest-monitoring-prom"
    )
    (tmp_path / "scripts/incident-demo.sh").write_text("service/bluecrest-monitoring-prom")
    (tmp_path / "infra/helm/market-explorer/values.yaml").write_text(
        "gateway:\n  prometheusUrl: http://bluecrest-monitoring-prom.monitoring:9090\n"
    )
    objects = [
        {
            "kind": "Service",
            "metadata": {"name": name, "namespace": "monitoring"},
            "spec": {"ports": [{"port": port}]},
        }
        for name, port in [("bluecrest-monitoring-prom", 9090), ("grafana", 80), ("alerts", 9093)]
    ]
    objects.append({"kind": "Prometheus", "metadata": {"name": "bluecrest-monitoring-prom"}})
    rendered = tmp_path / "rendered.yaml"
    rendered.write_text(yaml.safe_dump_all(objects))
    return tmp_path, rendered


def test_consistent_chart_interfaces(contract):
    root, rendered = contract
    validator.check_stack(rendered, root)


def test_renamed_upstream_service_cannot_pass(contract):
    root, rendered = contract
    rendered.write_text(
        rendered.read_text().replace("bluecrest-monitoring-prom", "upstream-renamed")
    )
    with pytest.raises(AssertionError, match="Access service absent"):
        validator.check_stack(rendered, root)


def test_wrong_gateway_port_cannot_pass(contract):
    root, rendered = contract
    values = root / "infra/helm/market-explorer/values.yaml"
    values.write_text(values.read_text().replace(":9090", ":9999"))
    with pytest.raises(AssertionError, match="Gateway URL"):
        validator.check_stack(rendered, root)


def test_wrong_operator_secret_cannot_pass(contract):
    root, rendered = contract
    script = root / "scripts/verify-observability.sh"
    script.write_text(script.read_text().replace("get secret prometheus-", "get secret extra-"))
    with pytest.raises(AssertionError, match="generated-secret"):
        validator.check_stack(rendered, root)


def test_dashboard_link_matches_actual_reviewer_forward(monkeypatch):
    import runpy
    from urllib.parse import urlparse

    from market_explorer import ops_views

    monkeypatch.delenv("GRAFANA_URL", raising=False)
    links = []
    monkeypatch.setattr(ops_views.st, "link_button", lambda label, url: links.append(url))
    ops_views.grafana_link("bluecrest-health")
    access = runpy.run_path("scripts/demo.py")["ACCESS"]
    assert urlparse(links[0]).port == access["grafana"][2]
    assert "/d/bluecrest-health" in links[0]
