"""Validate actual provisioned dashboard JSON and PromQL, requiring promtool on PATH."""

import argparse
import ast
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import yaml


def check_stack(path, repository):
    """Check consumers against actual Helm output, never a copied list of names."""
    objects = [x for x in yaml.safe_load_all(Path(path).read_text()) if x]
    services = {
        x["metadata"]["name"]: x
        for x in objects
        if x.get("kind") == "Service" and x["metadata"].get("namespace") == "monitoring"
    }
    tree = ast.parse((repository / "scripts/demo.py").read_text())
    access = next(
        ast.literal_eval(n.value)
        for n in tree.body
        if isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "ACCESS" for t in n.targets)
    )
    for key in ("prometheus", "grafana", "alertmanager"):
        namespace, name, _, target_port = access[key]
        assert namespace == "monitoring" and name in services, (
            f"Access service absent from rendered chart: {name}"
        )
        assert target_port in [p["port"] for p in services[name]["spec"]["ports"]], (
            f"Access port differs from rendered Service: {name}"
        )
    prometheus = access["prometheus"][1]
    assert any(
        x.get("kind") == "Prometheus" and x["metadata"]["name"] == prometheus for x in objects
    ), "Prometheus CR/Service names differ"
    values = yaml.safe_load((repository / "infra/helm/market-explorer/values.yaml").read_text())
    url = urlparse(values["gateway"]["prometheusUrl"])
    assert url.hostname == prometheus + ".monitoring" and url.port == access["prometheus"][3], (
        "Gateway URL differs from actual monitoring Service"
    )
    script = (repository / "scripts/verify-observability.sh").read_text()
    assert re.search(r"get prometheus ([\w-]+)", script).group(1) == prometheus, (
        "Verifier Prometheus CR name differs"
    )
    assert re.search(r"get secret ([\w-]+)", script).group(1) == "prometheus-" + prometheus, (
        "Operator generated-secret name differs"
    )
    for name in re.findall(
        r"service/(bluecrest-monitoring-[\w-]+)",
        script + "\n" + (repository / "scripts/incident-demo.sh").read_text(),
    ):
        assert name in services, f"Script forwarding service absent: {name}"
    print(
        "Monitoring access, gateway URL, CR and generated-secret contracts match actual Helm output"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rendered-stack", type=Path)
    args = parser.parse_args()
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
                    assert '\\"' not in expression, (
                        f"Literal escaped quotes in {path}: {expression}"
                    )
                    expression = expression.replace("$namespace", "bluecrest").replace(
                        "$workload", "market-explorer"
                    )
                    result = subprocess.run(
                        [promtool, "--experimental", "promql", "format", expression],
                        capture_output=True,
                        text=True,
                        check=True,
                    )
                    assert result.stdout.strip() and "parse error" not in result.stdout.lower(), (
                        result
                    )
                    count += 1
    print(f"{count} actual decoded dashboard target expressions passed promtool parsing")
    if args.rendered_stack:
        check_stack(args.rendered_stack, root.parents[1])


if __name__ == "__main__":
    main()
