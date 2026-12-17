"""Render actual Azure services: acceptance clients must never serve application traffic."""

import json
import runpy
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from market_explorer.targets import Target

ROOT = Path(__file__).resolve().parents[1]
MODULE = runpy.run_path(str(ROOT / "scripts/azure.py"))


def test_probe_labels_cannot_match_rendered_serving_selectors(tmp_path, monkeypatch):
    helm = ROOT / ".local/bin/helm"
    executable = str(helm) if helm.exists() else shutil.which("helm")
    assert executable, "Helm is required; missing chart verification must fail"
    rendered = subprocess.run(
        [
            executable,
            "template",
            "market-explorer",
            "infra/helm/market-explorer",
            "-n",
            "bluecrest",
            "-f",
            "infra/azure/values.yaml",
            "--api-versions",
            "monitoring.coreos.com/v1/ServiceMonitor",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    ).stdout
    monkeypatch.setattr(
        Target, "model_validate", lambda raw: SimpleNamespace(cluster_ref="observed")
    )
    controller = MODULE["Azure"](tmp_path, env={"BLUECREST_ENABLE_AZURE": "1"}, environment="dev")
    (controller.directory / "target-registry.json").write_text(json.dumps({"targets": {"dev": {}}}))
    jobs = []

    def capture(name, document):
        jobs.append(document)
        raise MODULE["AzureError"]("Captured inert client")

    controller.manifest = capture
    controller.kube = lambda *args, **kwargs: ""
    with pytest.raises(MODULE["AzureError"], match="Captured"):
        controller.verify_dataplane("registry/app@sha256:" + "a" * 64)
    labels = jobs[0]["spec"]["template"]["metadata"]["labels"]
    services, monitors = [], []
    for document in yaml.safe_load_all(rendered):
        if document and document["kind"] == "Service":
            services.append(document)
            selector = document["spec"]["selector"]
            assert not all(labels.get(key) == value for key, value in selector.items())
        if document and document["kind"] == "ServiceMonitor":
            monitors.append(document)
            for expression in document["spec"]["selector"]["matchExpressions"]:
                if expression["key"] == "app" and expression["operator"] == "In":
                    assert labels["app"] not in expression["values"]
    assert services and monitors, "Required serving/scrape selectors were not rendered"
