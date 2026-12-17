"""Validate actual provisioned dashboard JSON and PromQL, requiring promtool on PATH."""

import json
import shutil
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parent
promtool = shutil.which("promtool") or str(root.parents[1] / ".local/bin/promtool")
count = 0
for path in (root / "dashboards").glob("*.yaml"):
    config = json.loads(path.read_text())
    for contents in config["data"].values():
        dashboard = json.loads(contents)
        assert dashboard["uid"].startswith("bluecrest-")
        for panel in dashboard["panels"]:
            for target in panel["targets"]:
                expression = target["expr"]
                assert '\\"' not in expression, f"Literal escaped quotes in {path}: {expression}"
                expression = expression.replace("$namespace", "bluecrest").replace(
                    "$workload", "market-explorer"
                )
                result = subprocess.run(
                    [promtool, "--experimental", "promql", "format", expression],
                    capture_output=True,
                    text=True,
                    check=True,
                )
                assert result.stdout.strip() and "parse error" not in result.stdout.lower(), result
                count += 1
print(f"{count} actual decoded dashboard target expressions passed promtool parsing")
