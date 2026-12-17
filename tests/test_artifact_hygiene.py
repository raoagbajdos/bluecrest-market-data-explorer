import importlib.util
import json
from pathlib import Path


def test_integration_export_omits_unrestricted_debug_payloads(tmp_path):
    spec = importlib.util.spec_from_file_location(
        "safe_integration_export", Path("scripts/sanitize-integration-evidence.py")
    )
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    source = tmp_path / "raw"
    source.mkdir()
    for name in (
        "prometheus-generated.yaml",
        "gateway.kubeconfig",
        "events.txt",
        "environment.txt",
    ):
        (source / name).write_text("sk-seeded-private-in-test-fixture")
    (source / "alert-states.json").write_text(
        json.dumps(
            [
                {
                    "name": "ApplicationScrapeUnavailable",
                    "state": "firing",
                    "health": "ok",
                    "lastError": "private-event-text",
                },
                {
                    "name": "unapproved-alert",
                    "state": "firing",
                    "token": "sk-seeded-private-in-test-fixture",
                },
            ]
        )
    )
    output = tmp_path / "safe"
    module.summarize(source, output, "failure")
    files = list(output.iterdir())
    assert len(files) == 1
    body = json.loads(files[0].read_text())
    assert body["job_outcome"] == "failure"
    assert body["alert_states"] == [
        {"name": "ApplicationScrapeUnavailable", "state": "firing", "evaluation_health": "ok"}
    ]
    assert "sk-seeded-private" not in files[0].read_text()
    assert "private-event" not in files[0].read_text()
