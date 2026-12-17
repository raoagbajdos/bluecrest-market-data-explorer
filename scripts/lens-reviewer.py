"""Mint a one-hour local reviewer credential after checking demo ownership.

Construct a fresh kubeconfig from the public API endpoint and namespace CA.
Never copy administrator users/certificates, print tokens or modify default config.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTEXT = "kind-bluecrest-demo"


def run(arguments: list[str], env: dict[str, str]) -> str:
    return subprocess.run(
        arguments, cwd=ROOT, env=env, check=True, capture_output=True, text=True, timeout=40
    ).stdout.strip()


def reviewer_config(server: str, ca: str, token: str) -> dict:
    if not server.startswith("https://") or not ca or not token:
        raise ValueError("Missing reviewer trust or credential")
    return {
        "apiVersion": "v1",
        "kind": "Config",
        "current-context": CONTEXT,
        "clusters": [
            {"name": CONTEXT, "cluster": {"server": server, "certificate-authority-data": ca}}
        ],
        "users": [{"name": "lens-reviewer", "user": {"token": token}}],
        "contexts": [
            {
                "name": CONTEXT,
                "context": {"cluster": CONTEXT, "user": "lens-reviewer", "namespace": "bluecrest"},
            }
        ],
    }


def main():
    import base64

    env = dict(os.environ, KUBECONFIG=str(ROOT / ".local/demo/kubeconfig"))
    env["PATH"] = str(ROOT / ".local/bin") + os.pathsep + env.get("PATH", "")
    run([sys.executable, "scripts/demo.py", "assert-owned"], env)
    operator = ["kubectl", "--context", CONTEXT, "--request-timeout=10s"]
    run(operator + ["apply", "-f", "infra/rbac/lens-reviewer.yaml"], env)
    public = json.loads(run(operator + ["config", "view", "--minify", "-o", "json"], env))
    server = public["clusters"][0]["cluster"]["server"]
    ca = json.loads(
        run(
            operator + ["-n", "bluecrest", "get", "configmap", "kube-root-ca.crt", "-o", "json"],
            env,
        )
    )["data"]["ca.crt"]
    token = run(
        operator + ["-n", "bluecrest", "create", "token", "lens-reviewer", "--duration=1h"], env
    )
    output = ROOT / ".local/lens-reviewer.kubeconfig"
    # Exclusive temporary creation and replace avoid leaving a partially written
    # credential; 0600 applies before any token bytes are written.
    temporary = output.with_suffix(".tmp")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w") as stream:
            json.dump(
                reviewer_config(server, base64.b64encode(ca.encode()).decode(), token), stream
            )
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)
    reviewer = [
        "kubectl",
        "--kubeconfig",
        str(output),
        "--context",
        CONTEXT,
        "--request-timeout=10s",
        "-n",
        "bluecrest",
    ]
    try:
        for verb, resource in [("list", "pods"), ("watch", "deployments.apps")]:
            if run(reviewer + ["auth", "can-i", verb, resource], env) != "yes":
                raise RuntimeError("Reviewer read permission missing")
        for verb, resource in [
            ("get", "secrets"),
            ("create", "pods/exec"),
            ("get", "pods/log"),
            ("delete", "pods"),
            ("list", "nodes"),
        ]:
            result = subprocess.run(
                reviewer + ["auth", "can-i", verb, resource],
                cwd=ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            if result.returncode != 1 or result.stdout.strip() != "no":
                raise RuntimeError("Reviewer permission denial was not established")
    except Exception:
        output.unlink(missing_ok=True)
        raise
    print("Created .local/lens-reviewer.kubeconfig; one-hour identity, read/deny checks passed")


if __name__ == "__main__":
    main()
