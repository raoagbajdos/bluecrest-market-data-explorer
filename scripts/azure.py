"""Optional Azure application controller. No provisioning in local setup or CI."""

import argparse
import contextlib
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = {"az": "2.74.0", "azd": "1.41.0", "bicep": "0.50.24", "helm": "3.19.0"}


class AzureError(RuntimeError):
    pass


def execute(args, *, timeout=30, env=None, cwd=ROOT):
    try:
        result = subprocess.run(
            args, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd
        )
    except FileNotFoundError as exc:
        raise AzureError(f"Missing executable: {args[0]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise AzureError(f"{args[0]} timeout after {timeout}s") from exc
    if result.returncode:
        # Never echo stderr: Azure errors can include complete credential records.
        raise AzureError(
            f"{args[0]} failed with exit {result.returncode}; check authentication, permission and selected scope"
        )
    return result.stdout.strip()


class Azure:
    def __init__(self, root=ROOT, runner=execute, env=None):
        self.root = Path(root)
        self.directory = self.root / ".local/azure"
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.env = dict(os.environ if env is None else env)
        self.env["PATH"] = str(self.root / ".local/bin") + os.pathsep + self.env.get("PATH", "")
        self.runner = runner
        self.kubeconfig = self.directory / "kubeconfig"

    def run(self, *args, timeout=30):
        return self.runner(list(args), timeout=timeout, env=self.env, cwd=self.root)

    def json(self, *args, timeout=30):
        try:
            value = json.loads(self.run(*args, timeout=timeout))
        except ValueError as exc:
            raise AzureError(f"{args[0]} returned malformed JSON") from exc
        if not isinstance(value, dict):
            raise AzureError(f"{args[0]} returned unexpected JSON shape")
        return value

    def config(self, partial=False):
        names = [
            "AZURE_SUBSCRIPTION_ID",
            "AZURE_ENV_NAME",
            "AZURE_LOCATION",
            "AZURE_KUBERNETES_VERSION",
            "AZURE_RESOURCE_GROUP",
            "AZURE_AKS_NAME",
            "AZURE_CONTAINER_REGISTRY_NAME",
            "AZURE_CONTAINER_REGISTRY_ENDPOINT",
        ]
        if partial:
            names = ["AZURE_SUBSCRIPTION_ID", "AZURE_ENV_NAME", "AZURE_RESOURCE_GROUP"]
        values = {k: self.env.get(k, "") for k in names}
        if not all(values.values()):
            raise AzureError(
                "Missing configuration: " + ", ".join(k for k, v in values.items() if not v)
            )
        if not re.fullmatch(r"[0-9a-fA-F-]{36}", values["AZURE_SUBSCRIPTION_ID"]):
            raise AzureError("Subscription must be an explicit UUID")
        if not re.fullmatch(r"[a-z][a-z0-9-]{2,23}", values["AZURE_ENV_NAME"]):
            raise AzureError("Environment must be a lowercase sandbox identifier (3-24 chars)")
        if values["AZURE_RESOURCE_GROUP"] != "bluecrest-" + values["AZURE_ENV_NAME"]:
            raise AzureError("Resource group does not match environment")
        if partial:
            return values
        for key in ["AZURE_LOCATION", "AZURE_AKS_NAME", "AZURE_CONTAINER_REGISTRY_NAME"]:
            if not re.fullmatch(r"[a-zA-Z0-9-]+", values[key]):
                raise AzureError("Invalid resource identifier: " + key)
        if (
            values["AZURE_CONTAINER_REGISTRY_ENDPOINT"]
            != values["AZURE_CONTAINER_REGISTRY_NAME"] + ".azurecr.io"
        ):
            raise AzureError("Registry endpoint does not match registry name")
        return values

    def doctor(self):
        measured = {}
        for tool, args in [
            ("az", ["version", "-o", "json"]),
            ("azd", ["version"]),
            ("bicep", ["--version"]),
            ("helm", ["version", "--short"]),
        ]:
            value = self.run(tool, *args)
            version = (
                self.json("az", "version", "-o", "json").get("azure-cli") if tool == "az" else value
            )
            matches = re.findall(r"(?<![\d.])\d+\.\d+\.\d+(?![\d.])", str(version))
            if VERSIONS[tool] not in matches:
                raise AzureError(f"Unsupported {tool}: require {VERSIONS[tool]}")
            measured[tool] = VERSIONS[tool]
        self.run("kubectl", "version", "--client", "-o", "json")
        return {"outcome": "passed", "tool_versions": measured, "authentication": "not tested"}

    def validate(self):
        import yaml
        from jsonschema import validate

        document = yaml.safe_load((self.root / "azure.yaml").read_text())
        validate(
            document, json.loads((self.root / "infra/azure/azure-yaml.schema.json").read_text())
        )
        if document.get("requiredVersions", {}).get("azd") != "=" + VERSIONS["azd"]:
            raise AzureError("azure.yaml azd version mismatch")
        if document.get("infra") != {"provider": "bicep", "path": "infra/azure", "module": "main"}:
            raise AzureError("azure.yaml infrastructure path/provider mismatch")
        parameters = json.loads((self.root / "infra/azure/main.parameters.json").read_text())
        if parameters["parameters"]["environmentName"]["value"] != "${AZURE_ENV_NAME}":
            raise AzureError("Environment parameter mapping mismatch")
        self.run(
            "bicep",
            "build",
            "infra/azure/main.bicep",
            "--outfile",
            str(self.directory / "compiled.json"),
        )
        compiled = json.loads((self.directory / "compiled.json").read_text())
        expected = {
            "AZURE_RESOURCE_GROUP",
            "AZURE_AKS_NAME",
            "AZURE_CONTAINER_REGISTRY_NAME",
            "AZURE_CONTAINER_REGISTRY_ENDPOINT",
        }
        if not expected <= set(compiled.get("outputs", {})) or any(
            compiled["outputs"][key].get("type") != "string" for key in expected
        ):
            raise AzureError("Bicep outputs do not match deployment configuration")
        self.run("helm", "lint", "infra/helm/market-explorer", "-f", "infra/azure/values.yaml")
        return {
            "outcome": "passed",
            "scope": "static Bicep/chart/configuration only; not Azure provisioning",
        }

    def az(self, *args):
        return self.json(
            "az", *args, "--subscription", self.config()["AZURE_SUBSCRIPTION_ID"], "-o", "json"
        )

    def auth_group(self, c, allow_absent=False):
        account = self.json("az", "account", "show", "-o", "json")
        if account.get("id") != c["AZURE_SUBSCRIPTION_ID"] or account.get("state") != "Enabled":
            raise AzureError("Wrong selected subscription or disabled authentication context")
        # Actually acquire a token, but discard it without storing/logging it.
        self.json(
            "az",
            "account",
            "get-access-token",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-o",
            "json",
        )
        if allow_absent:
            present = json.loads(
                self.run(
                    "az",
                    "group",
                    "exists",
                    "-n",
                    c["AZURE_RESOURCE_GROUP"],
                    "--subscription",
                    c["AZURE_SUBSCRIPTION_ID"],
                    "-o",
                    "json",
                )
            )
            if not isinstance(present, bool):
                raise AzureError("Malformed resource group existence response")
            if not present:
                return False
        group = self.json(
            "az",
            "group",
            "show",
            "-n",
            c["AZURE_RESOURCE_GROUP"],
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-o",
            "json",
        )
        if group.get("tags", {}) != {
            **group.get("tags", {}),
            "owner": "azd-bluecrest-demo",
            "environment": c["AZURE_ENV_NAME"],
            "application": "bluecrest-market-explorer",
        }:
            raise AzureError("Resource group ownership/environment tags mismatch")
        return True

    def check(self):
        c = self.config()
        self.auth_group(c)
        for kind, key in [("aks", "AZURE_AKS_NAME"), ("acr", "AZURE_CONTAINER_REGISTRY_NAME")]:
            resource = self.az(kind, "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c[key])
            resource_type = (
                "Microsoft.ContainerService/managedClusters"
                if kind == "aks"
                else "Microsoft.ContainerRegistry/registries"
            )
            expected = f"/subscriptions/{c['AZURE_SUBSCRIPTION_ID']}/resourceGroups/{c['AZURE_RESOURCE_GROUP']}/providers/{resource_type}/{c[key]}"
            if (
                str(resource.get("id", "")).lower() != expected.lower()
                or resource.get("name") != c[key]
            ):
                raise AzureError("Resource ID/name outside selected sandbox")
            if (
                kind == "acr"
                and resource.get("loginServer") != c["AZURE_CONTAINER_REGISTRY_ENDPOINT"]
            ):
                raise AzureError("Actual registry endpoint mismatch")
        return {
            "outcome": "passed",
            "scope": "authenticated read-only resource identity checks; deployment permissions unproven",
        }

    def mutation(self):
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud mutation disabled: explicit BLUECREST_ENABLE_AZURE=1 required")
        self.doctor()
        self.check()

    def credentials(self):
        c = self.config()
        self.run(
            "az",
            "aks",
            "get-credentials",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-g",
            c["AZURE_RESOURCE_GROUP"],
            "-n",
            c["AZURE_AKS_NAME"],
            "--admin",
            "--file",
            str(self.kubeconfig),
            "--context",
            "bluecrest-azure-review",
            "--overwrite-existing",
        )
        self.kubeconfig.chmod(0o600)

    def kube(self, *args):
        return self.run(
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            "bluecrest-azure-review",
            "-n",
            "bluecrest",
            *args,
            timeout=200,
        )

    def deploy(self):
        self.mutation()
        c = self.config()
        if self.run("git", "status", "--porcelain"):
            raise AzureError("Commit reviewed source before building an identified image")
        sha = self.run("git", "rev-parse", "HEAD")
        self.credentials()
        self.run(
            "az",
            "acr",
            "build",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-r",
            c["AZURE_CONTAINER_REGISTRY_NAME"],
            "-t",
            "market-explorer:" + sha,
            "--build-arg",
            "APP_COMMIT_SHA=" + sha,
            ".",
            timeout=900,
        )
        image = c["AZURE_CONTAINER_REGISTRY_ENDPOINT"] + "/market-explorer:" + sha
        self.run(
            "helm",
            "upgrade",
            "--install",
            "market-explorer",
            "infra/helm/market-explorer",
            "--kubeconfig",
            str(self.kubeconfig),
            "--kube-context",
            "bluecrest-azure-review",
            "-n",
            "bluecrest",
            "--create-namespace",
            "-f",
            "infra/azure/values.yaml",
            "--set-string",
            "image.repository=" + image.rsplit(":", 1)[0],
            "--set-string",
            "image.tag=" + sha,
            "--wait",
            "--atomic",
            "--timeout",
            "5m",
            timeout=330,
        )
        return self.verify(expected_image=image)

    def verify(self, expected_image=None):
        self.check()
        if not self.kubeconfig.exists():
            raise AzureError(
                "Dedicated kubeconfig absent; obtain credentials for the checked sandbox explicitly"
            )
        c = self.config()
        cluster = self.az("aks", "show", "-g", c["AZURE_RESOURCE_GROUP"], "-n", c["AZURE_AKS_NAME"])
        try:
            config = json.loads(
                self.run(
                    "kubectl",
                    "--kubeconfig",
                    str(self.kubeconfig),
                    "--context",
                    "bluecrest-azure-review",
                    "config",
                    "view",
                    "--minify",
                    "-o",
                    "json",
                )
            )
            server = urlparse(config["clusters"][0]["cluster"]["server"]).hostname
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise AzureError("Malformed dedicated kubeconfig observation") from exc
        if not server or server not in {cluster.get("fqdn"), cluster.get("privateFqdn")}:
            raise AzureError("Dedicated kubeconfig endpoint differs from selected AKS cluster")
        self.kube("rollout", "status", "deployment/market-explorer", "--timeout=180s")
        try:
            deployment = json.loads(self.kube("get", "deployment", "market-explorer", "-o", "json"))
            images = [x["image"] for x in deployment["spec"]["template"]["spec"]["containers"]]
            endpoint = self.config()["AZURE_CONTAINER_REGISTRY_ENDPOINT"] + "/market-explorer:"
            if (
                len(images) != 1
                or not images[0].startswith(endpoint)
                or (expected_image and images != [expected_image])
            ):
                raise AzureError("Installed image differs from intended build/registry")
            if (
                deployment["status"].get("updatedReplicas") != 1
                or deployment["status"].get("availableReplicas") != 1
            ):
                raise AzureError("Deployment is not updated and available")
        except (ValueError, KeyError, TypeError) as exc:
            raise AzureError("Malformed deployment observation") from exc
        with self.forward() as url:
            args = [
                "uv",
                "run",
                "python",
                "scripts/browser-smoke.py",
                "--url",
                url,
                "--expect-unavailable",
                "--screenshots",
                str(self.directory / "screenshots"),
            ]
            browser = self.env.get("DEMO_BROWSER_EXECUTABLE")
            chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            if not browser and sys.platform == "darwin" and Path(chrome).is_file():
                browser = chrome
            if browser:
                args += ["--browser-executable", browser]
            self.run(*args, timeout=180)
        return {
            "outcome": "passed",
            "image": images[0],
            "scope": "rollout, exact image and rendered application through API-server port-forward; ClusterIP dataplane not established",
        }

    @contextlib.contextmanager
    def forward(self):
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
        args = [
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            "bluecrest-azure-review",
            "-n",
            "bluecrest",
            "port-forward",
            "--address",
            "127.0.0.1",
            "service/market-explorer",
            f"{port}:8501",
        ]
        with subprocess.Popen(
            args, env=self.env, cwd=self.root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ) as child:
            try:
                url = f"http://127.0.0.1:{port}"
                for _ in range(30):
                    if child.poll() is not None:
                        raise AzureError("Azure port-forward exited before readiness")
                    try:
                        with urlopen(url + "/_stcore/health", timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(0.5)
                else:
                    raise AzureError("Azure port-forward readiness timeout")
                yield url
            finally:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)

    def down(self):
        if self.env.get("BLUECREST_ENABLE_AZURE") != "1":
            raise AzureError("Cloud mutation disabled")
        c = self.config(partial=True)
        if self.env.get("BLUECREST_AZURE_DELETE_ENV") != c["AZURE_ENV_NAME"]:
            raise AzureError(
                "Deletion requires exact BLUECREST_AZURE_DELETE_ENV environment confirmation"
            )
        if not self.auth_group(c, allow_absent=True):
            return {
                "outcome": "passed",
                "scope": "authenticated selected resource group already absent",
            }
        self.run(
            "az",
            "group",
            "delete",
            "--subscription",
            c["AZURE_SUBSCRIPTION_ID"],
            "-n",
            c["AZURE_RESOURCE_GROUP"],
            "--yes",
            timeout=900,
        )
        return {
            "outcome": "passed",
            "scope": "owned resource group deletion returned; verify managed node resources and billing separately",
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", choices=["doctor", "validate", "check", "deploy", "verify", "down"]
    )
    args = parser.parse_args()
    controller = Azure()
    try:
        result = getattr(controller, args.action)()
    except (ValueError, KeyError, TypeError, IndexError):
        result = {
            "outcome": "failed",
            "reason": "Malformed configuration or CLI output",
            "action": args.action,
        }
        code = 1
    except (AzureError, OSError) as exc:
        result = {"outcome": "blocked or failed", "reason": str(exc), "action": args.action}
        code = 1
    else:
        code = 0
    result["action"] = args.action
    (controller.directory / (args.action + ".json")).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
