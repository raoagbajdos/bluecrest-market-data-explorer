"""Run the actual sample-verifier block against separate app/gateway scrape fixtures."""

import json
import re
from pathlib import Path
from types import SimpleNamespace

import requests


def test_application_samples_exclude_gateway_default_gauge(monkeypatch, tmp_path):
    script = Path("scripts/verify-observability.sh").read_text()
    blocks = re.findall(r"uv run python - <<'PY'\n(.*?)\nPY\n", script, re.S)
    sample_check = next(block for block in blocks if "market_dataset_rows" in block)
    evidence = tmp_path / ".local/evidence"
    evidence.mkdir(parents=True)
    (evidence / "app-counter-before").write_text("5")
    (evidence / "monitoring-checks.json").write_text(json.dumps({"observations": {}}))
    observations = {
        "market_dataset_rows": [("market-explorer", 520), ("ops-gateway", 0)],
        "market_csv_load_total": [("market-explorer", 6), ("ops-gateway", 0)],
    }
    queries = []

    def query(url, *, params, timeout):
        expression = params["query"]
        queries.append(expression)
        metric = next(name for name in observations if name in expression)
        selected = re.search(r'service="([^"]+)"', expression)
        rows = [
            (service, value)
            for service, value in observations[metric]
            if selected is None or selected.group(1) == service
        ]
        if expression.startswith("sum("):
            rows = [("aggregate", sum(value for _, value in rows))]
        return SimpleNamespace(
            json=lambda: {
                "data": {
                    "result": [
                        {"metric": {"service": service}, "value": [1, str(value)]}
                        for service, value in rows
                    ]
                }
            }
        )

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(requests, "get", query)
    exec(compile(sample_check, "actual-monitoring-verifier", "exec"), {})
    saved = json.loads((evidence / "monitoring-checks.json").read_text())
    assert saved["observations"]["app_gauge_values"] == [520]
    assert saved["observations"]["app_counter_after"] == 6
    assert len(queries) == 2
