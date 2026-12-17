#!/usr/bin/env bash
# The full Python suite evaluates PromQL with this workspace-only executable.
set -euo pipefail
cd "$(dirname "$0")/.."
system=$(uname -s | tr '[:upper:]' '[:lower:]')
case "$(uname -m)" in x86_64) arch=amd64 ;; arm64|aarch64) arch=arm64 ;; *) exit 2 ;; esac
case "$system" in linux|darwin) ;; *) exit 2 ;; esac
workspace=$(mktemp -d)
trap 'rm -rf "$workspace"' EXIT
version=3.17.0
archive="prometheus-$version.$system-$arch.tar.gz"
base="https://github.com/prometheus/prometheus/releases/download/v$version"
curl -fsSL "$base/$archive" -o "$workspace/$archive"
curl -fsSL "$base/sha256sums.txt" -o "$workspace/sums"
checksum=$(awk -v file="$archive" '$2 == file {print $1}' "$workspace/sums")
[[ "$checksum" =~ ^[a-f0-9]{64}$ ]] || { echo 'Missing pinned archive checksum' >&2; exit 1; }
printf '%s  %s\n' "$checksum" "$workspace/$archive" | shasum -a 256 -c -
member="prometheus-$version.$system-$arch/promtool"
tar xzf "$workspace/$archive" -C "$workspace" "$member"
mkdir -p .local/bin
install -m 755 "$workspace/$member" .local/bin/promtool
.local/bin/promtool --version
