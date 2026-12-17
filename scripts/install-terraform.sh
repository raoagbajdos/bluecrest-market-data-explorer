#!/usr/bin/env bash
# Workspace-only pinned toolchain bootstrap. No Azure login or resource operation.
set -euo pipefail
cd "$(dirname "$0")/.."
system=$(uname -s | tr '[:upper:]' '[:lower:]')
case "$(uname -m)" in x86_64) arch=amd64 ;; arm64|aarch64) arch=arm64 ;; *) exit 2 ;; esac
case "$system" in linux|darwin) ;; *) exit 2 ;; esac
workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
version=1.17.3
archive="terraform_${version}_${system}_${arch}.zip"
curl -fsSL "https://releases.hashicorp.com/terraform/$version/$archive" -o "$workspace/$archive"
curl -fsSL "https://releases.hashicorp.com/terraform/$version/terraform_${version}_SHA256SUMS" -o "$workspace/sums"
python3 - "$workspace" "$archive" <<'PY'
import hashlib
import pathlib
import sys
import zipfile
root, name = pathlib.Path(sys.argv[1]), sys.argv[2]
entries = [line.split() for line in (root / 'sums').read_text().splitlines()]
expected = [row[0] for row in entries if len(row) == 2 and row[1] == name]
assert len(expected) == 1
assert hashlib.sha256((root / name).read_bytes()).hexdigest() == expected[0]
with zipfile.ZipFile(root / name) as archive:
    # Extract exactly the expected executable, never arbitrary archive paths.
    (root / 'terraform').write_bytes(archive.read('terraform'))
PY
mkdir -p .local/bin
install -m 755 "$workspace/terraform" .local/bin/terraform
.local/bin/terraform version
