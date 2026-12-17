import importlib.util
import json
import subprocess
import sys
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


def run_browser_export(source: Path, destination: Path):
    """Exercise the same executable used by Actions, rather than matching YAML text."""
    script = Path("scripts/sanitize-browser-evidence.py").resolve()
    return subprocess.run(
        [sys.executable, str(script), "--source", str(source), "--output", str(destination)],
        capture_output=True,
        text=True,
        timeout=5,
    )


def test_browser_export_excludes_raw_logs_unknown_fields_and_unapproved_files(tmp_path):
    source = tmp_path / "raw" / "screenshots"
    source.mkdir(parents=True)
    secret = "sk-seeded-private-browser-test"
    (source.parent / "streamlit.log").write_text(secret)
    (source / "environment.txt").write_text(secret)
    (source / "unknown.png").write_text(secret)
    # A minimal PNG signature is sufficient to test byte copying, not image rendering.
    picture = b"\x89PNG\r\n\x1a\nsynthetic-fixture"
    (source / "markets-desktop.png").write_bytes(picture)
    (source / "failure.json").write_text(
        json.dumps(
            {
                "stage": "navigation",
                "error_type": "AssertionError",
                "health_status": 200,
                "page_error_count": 1,
                "token": secret,
                "exception": {"message": secret},
            }
        )
    )
    output = tmp_path / "safe"
    result = run_browser_export(source, output)
    assert result.returncode == 0, result.stderr
    assert {p.name for p in output.iterdir()} == {"browser-summary.json", "markets-desktop.png"}
    summary = json.loads((output / "browser-summary.json").read_text())
    assert summary["stage"] == "navigation" and summary["health_status"] == 200
    assert summary["page_error_count"] == 1
    assert (output / "markets-desktop.png").read_bytes() == picture
    assert all(secret.encode() not in p.read_bytes() for p in output.iterdir())
    assert (source.parent / "streamlit.log").read_text() == secret


def test_browser_export_rejects_untrusted_metadata_values(tmp_path):
    source = tmp_path / "raw"
    source.mkdir()
    (source / "failure.json").write_text(
        json.dumps(
            {
                "stage": "private-stage-value",
                "error_type": {"message": "private-error"},
                "health_status": True,
                "page_error_count": "private-count",
            }
        )
    )
    output = tmp_path / "safe"
    result = run_browser_export(source, output)
    assert result.returncode == 0, result.stderr
    summary = json.loads((output / "browser-summary.json").read_text())
    assert summary == {
        "schema_version": "1",
        "stage": "unavailable",
        "error_type": "unavailable",
        "health_status": None,
        "page_error_count": None,
        "screenshots": [],
    }


def test_browser_export_refuses_symlinked_inputs_and_destinations(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "secret.txt").write_text("sk-private-symlink-fixture")
    source = tmp_path / "raw"
    source.mkdir()
    linked_image = source / "markets-desktop.png"
    linked_image.symlink_to(outside / "secret.txt")
    output = tmp_path / "safe"
    assert run_browser_export(source, output).returncode != 0
    assert not output.exists()
    linked_image.unlink()
    linked_parent = tmp_path / "linked-parent"
    linked_parent.symlink_to(outside, target_is_directory=True)
    assert run_browser_export(source, linked_parent / "new").returncode != 0
    assert not (outside / "new").exists()
    linked_source = tmp_path / "linked-source"
    linked_source.symlink_to(source, target_is_directory=True)
    assert run_browser_export(linked_source, output).returncode != 0
    assert not output.exists()


def test_browser_export_refuses_existing_output_and_oversized_metadata(tmp_path):
    source = tmp_path / "raw"
    source.mkdir()
    output = tmp_path / "existing"
    output.mkdir()
    (output / "unowned.txt").write_text("preserve-me")
    assert run_browser_export(source, output).returncode != 0
    assert (output / "unowned.txt").read_text() == "preserve-me"
    (source / "failure.json").write_bytes(b"x" * 16_385)
    assert run_browser_export(source, tmp_path / "safe").returncode != 0
    assert not (tmp_path / "safe").exists()
