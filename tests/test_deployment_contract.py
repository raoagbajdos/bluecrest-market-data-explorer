"""Controlled CLI decision tests, never evidence of an actual cluster rollout."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("existing", ["unrelated-cluster", "bluecrest-demo"])
def test_deploy_decisions_load_same_image_and_use_explicit_demo_context(tmp_path, existing):
    workspace = controlled_commands(tmp_path)
    result = subprocess.run(
        ["bash", "scripts/deploy-local.sh"],
        cwd=workspace,
        env={**os.environ, "CONTRACT_CLUSTER": existing},
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    calls = [json.loads(line) for line in (workspace / "commands.jsonl").read_text().splitlines()]
    creations = [call for call in calls if call[:3] == ["kind", "create", "cluster"]]
    assert len(creations) == (0 if existing == "bluecrest-demo" else 1)
    assert all("bluecrest-demo" in call for call in creations)
    built = next(call for call in calls if call[:2] == ["docker", "build"])
    image = built[built.index("-t") + 1]
    loaded = next(call for call in calls if call[:3] == ["kind", "load", "docker-image"])
    assert loaded[3] == image and loaded[-2:] == ["--name", "bluecrest-demo"]
    helm = next(call for call in calls if call[0] == "helm")
    assert helm[helm.index("--kube-context") + 1] == "kind-bluecrest-demo"
    kubectl = [call for call in calls if call[0] == "kubectl"]
    assert kubectl and all(
        call[call.index("--context") + 1] == "kind-bluecrest-demo" for call in kubectl
    )


def test_daemon_failure_preserves_exit_and_never_deploys(tmp_path):
    workspace = controlled_commands(tmp_path)
    result = subprocess.run(
        ["bash", "scripts/deploy-local.sh"],
        cwd=workspace,
        env={**os.environ, "CONTRACT_DOCKER_EXIT": "125"},
        check=False,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 125
    calls = [json.loads(line) for line in (workspace / "commands.jsonl").read_text().splitlines()]
    assert calls == [["docker", "info"]]


def controlled_commands(tmp_path):
    (tmp_path / "scripts").mkdir()
    (tmp_path / ".local/bin").mkdir(parents=True)
    shutil.copyfile(ROOT / "scripts/deploy-local.sh", tmp_path / "scripts/deploy-local.sh")
    # Health/readiness is a stub in this decision test; real integration is separate.
    (tmp_path / "scripts/verify-local.sh").write_text("#!/bin/sh\nexit 0\n")
    body = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
name=Path(sys.argv[0]).name
with Path('commands.jsonl').open('a') as output:
    output.write(json.dumps([name,*sys.argv[1:]])+'\\n')
if name=='docker' and sys.argv[1:]==['info']:
    raise SystemExit(int(os.environ.get('CONTRACT_DOCKER_EXIT','0')))
if name=='kind' and sys.argv[1:]==['get','clusters']:
    print(os.environ.get('CONTRACT_CLUSTER','unrelated-cluster'))
"""
    for name in ("docker", "kind", "kubectl", "helm"):
        path = tmp_path / ".local/bin" / name
        path.write_text(body)
        path.chmod(0o755)
    return tmp_path
