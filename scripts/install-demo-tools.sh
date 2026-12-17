#!/usr/bin/env bash
# Optional workspace-only bootstrap; never installs a daemon or creates a cluster.
set -euo pipefail
cd "$(dirname "$0")/.."
system=$(uname -s | tr '[:upper:]' '[:lower:]')
case "$(uname -m)" in x86_64) arch=amd64 ;; arm64|aarch64) arch=arm64 ;; *) echo 'Unsupported architecture' >&2; exit 2 ;; esac
case "$system" in linux|darwin) ;; *) echo 'Use Linux/macOS or WSL2 with Docker' >&2; exit 2 ;; esac
workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
mkdir -p .local/bin
curl -fsSL "https://kind.sigs.k8s.io/dl/v0.31.0/kind-$system-$arch" -o "$workspace/kind"
curl -fsSL "https://kind.sigs.k8s.io/dl/v0.31.0/kind-$system-$arch.sha256sum" -o "$workspace/kind.sha"
printf '%s  %s\n' "$(awk '{print $1}' "$workspace/kind.sha")" "$workspace/kind" | shasum -a 256 -c -
curl -fsSL "https://dl.k8s.io/release/v1.35.0/bin/$system/$arch/kubectl" -o "$workspace/kubectl"
curl -fsSL "https://dl.k8s.io/release/v1.35.0/bin/$system/$arch/kubectl.sha256" -o "$workspace/kubectl.sha"
printf '%s  %s\n' "$(cat "$workspace/kubectl.sha")" "$workspace/kubectl" | shasum -a 256 -c -
curl -fsSL "https://get.helm.sh/helm-v3.19.0-$system-$arch.tar.gz" -o "$workspace/helm.tar.gz"
curl -fsSL "https://get.helm.sh/helm-v3.19.0-$system-$arch.tar.gz.sha256" -o "$workspace/helm.sha"
printf '%s  %s\n' "$(cat "$workspace/helm.sha")" "$workspace/helm.tar.gz" | shasum -a 256 -c -
tar xzf "$workspace/helm.tar.gz" -C "$workspace"
install -m 755 "$workspace/kind" .local/bin/kind
install -m 755 "$workspace/kubectl" .local/bin/kubectl
install -m 755 "$workspace/$system-$arch/helm" .local/bin/helm
bash scripts/install-promtool.sh
echo 'Installed kind0.31.0 kubectl1.35.0 Helm3.19.0 promtool3.17.0 under .local/bin only'
