"""Opt-in pinned operator tools; never registers clients or logs in to Azure."""

import hashlib
import json
import platform
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    if (platform.system(), platform.machine()) != ("Darwin", "x86_64"):
        raise SystemExit(
            "Only reviewed darwin-amd64 assets are pinned; review another platform first"
        )
    for name, pin in json.loads((ROOT / "configs/mcp/operator-pins.json").read_text()).items():
        raw = urllib.request.urlopen(pin["url"], timeout=60).read(150_000_001)
        if len(raw) > 150_000_000 or hashlib.sha256(raw).hexdigest() != pin["sha256"]:
            raise SystemExit("Pinned operator archive identity mismatch")
        directory = ROOT / ".local/operator-mcp"
        directory.mkdir(parents=True, exist_ok=True)
        if name == "azure":
            archive = directory / "azure.zip"
            archive.write_bytes(raw)
            with zipfile.ZipFile(archive) as bundle:
                for member in bundle.infolist():
                    target = (directory / "azure" / member.filename).resolve()
                    target.relative_to((directory / "azure").resolve())
                bundle.extractall(directory / "azure")
            executable = directory / "azure/azmcp"
        else:
            executable = directory / "aks-mcp"
            executable.write_bytes(raw)
        executable.chmod(0o755)
    credentials = ROOT / ".local/operator-mcp/credentials"
    credentials.mkdir(mode=0o700, exist_ok=True)
    credentials.chmod(0o700)
    print("Pinned tools installed locally; client registration and cloud credentials unchanged")


if __name__ == "__main__":
    main()
