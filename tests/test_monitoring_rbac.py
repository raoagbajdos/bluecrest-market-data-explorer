"""Execute production Bash RBAC commands with a controlled Kubernetes authorizer."""

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.mark.parametrize("leak", [False, True])
def test_real_permission_checks_use_explicit_subresources(tmp_path, leak):
    source = Path("scripts/verify-observability.sh").read_text()
    tail = source[source.index("check_permission() {") :]
    output = tmp_path / ".local/evidence"
    output.mkdir(parents=True)
    report = output / "monitoring-checks.json"
    report.write_text(json.dumps({"passed": False}))
    binary = tmp_path / "bin"
    binary.mkdir()
    uv = binary / "uv"
    uv.write_text("#!/bin/sh\nshift 2\nexec " + shlex.quote(sys.executable) + ' "$@"\n')
    uv.chmod(0o755)
    kubectl = tmp_path / "authorizer.py"
    kubectl.write_text("""import json,sys,os
from pathlib import Path
args=sys.argv[1:]
with Path('calls.jsonl').open('a') as f:f.write(json.dumps(args)+'\\n')
namespace=args[args.index('-n')+1]
verb,resource=args[args.index('can-i')+1:args.index('can-i')+3]
sub=next((x.split('=',1)[1] for x in args if x.startswith('--subresource=')),None)
allowed=namespace=='bluecrest' and verb=='get' and ((resource in {'pods','deployments.apps','replicasets.apps','events'} and sub is None) or (resource=='pods' and sub=='log'))
if os.environ.get('LEAK')=='1' and sub=='proxy':allowed=True
print('yes' if allowed else 'no')
raise SystemExit(0 if allowed else 1)
""")
    harness = (
        "set -Eeuo pipefail\nrecord_check() { :; }\nD=("
        + shlex.quote(sys.executable)
        + " "
        + shlex.quote(str(kubectl))
        + ")\n"
        + tail
    )
    result = subprocess.run(
        ["bash", "-c", harness],
        cwd=tmp_path,
        env={
            **os.environ,
            "PATH": str(binary) + os.pathsep + os.environ["PATH"],
            "LEAK": "1" if leak else "0",
        },
        timeout=30,
        capture_output=True,
        text=True,
    )
    checks = json.loads(report.read_text())["rbac_checks"]
    assert (tmp_path / "calls.jsonl").exists(), result.stderr
    calls = [json.loads(line) for line in (tmp_path / "calls.jsonl").read_text().splitlines()]
    assert any("--subresource=log" in call for call in calls)
    assert any("--subresource=exec" in call for call in calls)
    assert any("--subresource=attach" in call for call in calls)
    assert any("--subresource=proxy" in call for call in calls)
    assert not any("pods/" in arg for call in calls for arg in call)
    if leak:
        assert result.returncode != 0
        assert checks[-1]["subresource"] == "proxy" and checks[-1]["passed"] is False
    else:
        assert result.returncode == 0, result.stderr
        assert len(checks) == 13 and all(row["passed"] for row in checks)
