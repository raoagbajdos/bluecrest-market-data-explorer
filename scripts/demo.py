"""Owned local reviewer environment. No default kubeconfig or cloud credentials.

The ``up`` path checks tools, creates kind, builds the image, installs Helm and
verifies the running profile. State and evidence live under ``.local/demo``.
Ownership requires a repository marker, exact Docker node IDs, API cluster UID and
matching ConfigMap token. A matching name alone never authorizes adoption/deletion.
This protects accidental operator mistakes, not a hostile local administrator.
"""

import argparse
import contextlib
import fcntl
import hashlib
import json
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CLUSTER = "bluecrest-demo"
CONTEXT = "kind-bluecrest-demo"
NODE_IMAGE = (
    "kindest/node:v1.35.0@sha256:452d707d4862f52530247495d180205e029056831160e22870e37e3f6c1ac31f"
)
CALICO_URL = "https://raw.githubusercontent.com/projectcalico/calico/v3.33.1/manifests/calico.yaml"
CALICO_SHA = "3368e62807b949438842e31f46c9b6df741731b4c755d0a622dd062b2cb20495"
ACCESS = {
    "app": ("bluecrest", "market-explorer", 18501, 8501),
    "gateway": ("bluecrest", "ops-gateway", 18080, 8080),
    "prometheus": ("monitoring", "bluecrest-monitoring-kube-prometheus", 19090, 9090),
    "grafana": ("monitoring", "bluecrest-monitoring-grafana", 13000, 80),
    "alertmanager": (
        "monitoring",
        "bluecrest-monitoring-kube-alertmanager",
        19093,
        9093,
    ),
}


class DemoError(RuntimeError):
    """Report a failed prerequisite, ownership check or lifecycle action."""

    pass


def now():
    return datetime.now(UTC).isoformat()


def execute(args, *, env, cwd, timeout=30, input=None):
    """Bound every external command; never invoke a shell or print secret input."""
    try:
        result = subprocess.run(
            args, env=env, cwd=cwd, input=input, capture_output=True, text=True, timeout=timeout
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DemoError(f"{args[0]} unavailable or exceeded {timeout}s") from exc
    if result.returncode:
        raise DemoError(
            f"{args[0]} failed with exit {result.returncode}; inspect local tool/runtime health"
        )
    return result.stdout.strip()


def port_free(port):
    with socket.socket() as listener:
        try:
            listener.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


@contextlib.contextmanager
def lifecycle_lock(directory):
    """Serialize mutating lifecycle commands; kernel releases the lock on exit."""
    with (directory / "lifecycle.lock").open("a") as file:
        try:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise DemoError("Another demo-up/down owns the lifecycle lock") from exc
        try:
            yield
        finally:
            fcntl.flock(file, fcntl.LOCK_UN)


class Demo:
    """Manage one repository-owned kind cluster with an isolated kubeconfig.

    The injected command runner makes lifecycle decisions testable without a
    Docker daemon. Such tests do not establish that a live deployment works.
    """

    def __init__(self, root=ROOT, runner=execute):
        self.root = Path(root).resolve()
        self.directory = self.root / ".local/demo"
        self.directory.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.kubeconfig = self.directory / "kubeconfig"
        self.marker = self.directory / "owner.json"
        self.run = runner
        self.env = {
            **os.environ,
            "KUBECONFIG": str(self.kubeconfig),
            "KIND_EXPERIMENTAL_PROVIDER": "docker",
            "HELM_CONFIG_HOME": str(self.directory / "helm/config"),
            "HELM_CACHE_HOME": str(self.directory / "helm/cache"),
            "HELM_DATA_HOME": str(self.directory / "helm/data"),
            "PATH": str(self.root / ".local/bin") + os.pathsep + os.environ.get("PATH", ""),
        }

        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        if sys.platform == "darwin" and Path(chrome).is_file():
            self.env.setdefault("DEMO_BROWSER_EXECUTABLE", chrome)

    def command(self, *args, timeout=30, input=None):
        return self.run(list(args), env=self.env, cwd=self.root, timeout=timeout, input=input)

    def kube(self, *args, **kwargs):
        return self.command(
            "kubectl", "--kubeconfig", str(self.kubeconfig), "--context", CONTEXT, *args, **kwargs
        )

    def save(self, name, data):
        path = self.directory / name
        # Replace atomically; interrupted writes cannot become ownership evidence.
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2) + "\n")
        temporary.chmod(0o600)
        temporary.replace(path)

    def state(self):
        if not self.marker.exists():
            raise DemoError("No ownership record; refusing to adopt/delete a same-named cluster")
        try:
            state = json.loads(self.marker.read_text())
        except (OSError, ValueError) as exc:
            raise DemoError("Invalid ownership record; refusing cluster access") from exc
        if state.get("repository") != str(self.root) or state.get("cluster") != CLUSTER:
            raise DemoError("Ownership record belongs to another repository or cluster")
        return state

    def clusters(self):
        return self.command("kind", "get", "clusters").splitlines()

    def node_ids(self):
        names = self.command("kind", "get", "nodes", "--name", CLUSTER).splitlines()
        if not names:
            raise DemoError("No demo nodes found")
        ids = {}
        for name in names:
            node = json.loads(self.command("docker", "inspect", name))[0]
            if node["Config"]["Labels"].get("io.x-k8s.kind.cluster") != CLUSTER:
                raise DemoError("Node container is not part of the named demo")
            ids[name] = node["Id"]
        return ids

    def capture_creation(self, state):
        """Checkpoint only nodes carrying our generated kubelet label, never name alone."""
        nodes = json.loads(self.kube("get", "nodes", "-o", "json"))["items"]
        if not nodes or any(
            n["metadata"].get("labels", {}).get("bluecrest.demo/owner") != state["owner"]
            for n in nodes
        ):
            raise DemoError("Creation ownership label missing; manual inspection required")
        state["node_ids"] = self.node_ids()
        state["cluster_uid"] = self.kube(
            "get", "namespace", "kube-system", "-o", "jsonpath={.metadata.uid}"
        )
        self.save("owner.json", state)

    def write_owner(self, state):
        owner = {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {"name": "bluecrest-demo-owner", "namespace": "kube-system"},
            "data": {"owner": state["owner"]},
        }
        self.kube("apply", "-f", "-", input=json.dumps(owner))
        state["status"] = "created"
        self.save("owner.json", state)

    def owned(self):
        """Return state only after matching local, container and API identities."""
        state = self.state()
        if not state.get("node_ids") or self.node_ids() != state["node_ids"]:
            raise DemoError("Demo container identity changed; refusing adoption/deletion")
        uid = self.kube("get", "namespace", "kube-system", "-o", "jsonpath={.metadata.uid}")
        if uid != state.get("cluster_uid"):
            raise DemoError("Cluster UID differs; refusing mutation")
        try:
            token = self.kube(
                "-n",
                "kube-system",
                "get",
                "configmap",
                "bluecrest-demo-owner",
                "-o",
                "jsonpath={.data.owner}",
            )
        except DemoError:
            if state.get("status") != "creating":
                raise
            # A ConfigMap-write interruption can be resumed or torn down using
            # the already checkpointed API UID, node IDs and creation label.
            self.capture_creation(state)
            return state
        if token != state.get("owner"):
            raise DemoError("Ownership token differs; refusing mutation")
        return state

    def doctor(self, profile="app"):
        """Check prerequisites and save observations without creating a cluster.

        Return False when tools, Docker, browser or ports are unsuitable. Capacity
        is measured here; deployment success is established only by ``verify``.
        """
        report = {
            "at": now(),
            "profile": profile,
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "host_cpu_count": os.cpu_count(),
            "host_disk_free_bytes": shutil.disk_usage(self.root).free,
            "tools": {},
            "ports": {},
            "problems": [],
        }
        if sys.platform == "darwin":
            report["host_memory_bytes"] = int(self.command("sysctl", "-n", "hw.memsize"))
        else:
            report["host_memory_bytes"] = os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
        report["python_version"] = platform.python_version()
        if sys.version_info[:2] != (3, 12):
            report["problems"].append("Use Python3.12 via uv sync --locked")
        chrome = self.env.get("DEMO_BROWSER_EXECUTABLE")
        if chrome:
            browser_ready = Path(chrome).is_file()
        else:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as browser:
                chrome = browser.chromium.executable_path
                browser_ready = Path(chrome).is_file()
        report["browser_available"] = browser_ready
        if not browser_ready:
            report["problems"].append(
                "Install browser: uv run python -m playwright install chromium (Linux also needs --with-deps)"
            )
        tools = {
            "docker": (["--version"], None),
            "git": (["--version"], None),
            "kind": (["version"], r"v0\.31\.0\b"),
            "kubectl": (["version", "--client", "-o", "json"], r"v1\.35\."),
            "helm": (["version", "--short"], r"v3\.19\."),
            "uv": (["--version"], r"0\.13\.13\b"),
        }
        for tool, (args, supported) in tools.items():
            try:
                value = self.command(tool, *args, timeout=10)
                report["tools"][tool] = value[:1000]
                if supported and not re.search(supported, value):
                    report["problems"].append(
                        f"Unsupported {tool} version; see docs/REVIEWER_ENVIRONMENT.md"
                    )
            except DemoError:
                report["tools"][tool] = "unavailable"
                report["problems"].append(f"Install supported {tool} on PATH or .local/bin")
        try:
            info = json.loads(self.command("docker", "info", "--format", "{{json .}}", timeout=15))
            if (
                "podman" in json.dumps(info).lower()
                or int(info["ServerVersion"].split(".")[0]) < 24
            ):
                raise DemoError("Supported Docker Engine 24+ required")
            report["runtime"] = {
                key: info.get(key)
                for key in [
                    "ServerVersion",
                    "NCPU",
                    "MemTotal",
                    "Architecture",
                    "OperatingSystem",
                    "CgroupVersion",
                ]
            }
            if info.get("CgroupVersion") != "2":
                report["problems"].append("Kubernetes1.35 requires a cgroupv2 Docker host")
        except (DemoError, KeyError, ValueError):
            report["runtime"] = "unavailable or unsupported"
            report["problems"].append(
                "Start a Docker Engine 24+ daemon; a Podman CLI shim is not the supported reviewer runtime"
            )
        services = ACCESS if profile == "full" else {"app": ACCESS["app"]}
        for service, (_, _, port, _) in services.items():
            report["ports"][str(port)] = "free" if port_free(port) else "occupied"
            if report["ports"][str(port)] == "occupied":
                report["problems"].append(
                    f"Loopback port {port} for {service} is occupied; stop its owner before access/verification"
                )
        report["other_observed_ports"] = {
            str(p): "free" if port_free(p) else "occupied" for p in [8501, 8080, 9090, 3000]
        }
        report["successful_verification_baseline"] = (
            "Not measured by doctor; only an actual deployment can establish this"
        )
        report["ok"] = not report["problems"]
        self.save("doctor.json", report)
        print(json.dumps(report, indent=2))
        return report["ok"]

    def create(self, profile):
        """Create or resume the owned cluster; reject ambiguous existing state.

        Ownership is checkpointed before installation so a partial creation can
        be inspected or resumed without adopting another same-named cluster.
        """
        if CLUSTER in self.clusters():
            state = self.owned()
            if state.get("status") == "creating":
                self.write_owner(state)
            return state
        if self.marker.exists():
            raise DemoError(
                "Stale ownership record; inspect retained state rather than automatically replacing it"
            )
        token = secrets.token_hex(24)
        state = {
            "repository": str(self.root),
            "cluster": CLUSTER,
            "owner": token,
            "created_at": now(),
            "profile": profile,
            "status": "creating",
        }
        self.save("owner.json", state)
        config = {
            "kind": "Cluster",
            "apiVersion": "kind.x-k8s.io/v1alpha4",
            "networking": {
                "disableDefaultCNI": True,
                "podSubnet": "192.168.0.0/16",
                "apiServerAddress": "127.0.0.1",
            },
            "nodes": [{"role": "control-plane", "labels": {"bluecrest.demo/owner": token}}],
        }
        self.save("kind.json", config)
        # API bootstrap succeeds before CNI readiness; waiting for Ready here would
        # deadlock because Calico is installed next. Overall subprocess is bounded.
        try:
            self.command(
                "kind",
                "create",
                "cluster",
                "--name",
                CLUSTER,
                "--image",
                NODE_IMAGE,
                "--config",
                str(self.directory / "kind.json"),
                "--kubeconfig",
                str(self.kubeconfig),
                timeout=240,
            )
        except DemoError:
            # A dead API cannot prove ownership. Keep the marker and refuse
            # destructive cleanup rather than adopting a node by name.
            with contextlib.suppress(DemoError, ValueError, KeyError):
                self.capture_creation(state)
            raise
        self.capture_creation(state)
        self.write_owner(state)
        self.kubeconfig.chmod(0o600)
        return self.owned()

    def install_cni(self):
        """Install checksum-pinned Calico, then wait for nodes and DNS to be ready."""
        with urllib.request.urlopen(CALICO_URL, timeout=30) as response:
            raw = response.read(5_000_001)
        if hashlib.sha256(raw).hexdigest() != CALICO_SHA:
            raise DemoError("Calico manifest digest mismatch")
        manifest = self.directory / "calico.yaml"
        manifest.write_bytes(raw)
        self.kube("apply", "--server-side", "-f", str(manifest), timeout=180)
        self.kube(
            "-n",
            "kube-system",
            "rollout",
            "status",
            "daemonset/calico-node",
            "--timeout=180s",
            timeout=190,
        )
        self.kube("wait", "--for=condition=Ready", "nodes", "--all", "--timeout=180s", timeout=190)
        self.kube(
            "-n",
            "kube-system",
            "rollout",
            "status",
            "deployment/coredns",
            "--timeout=120s",
            timeout=130,
        )

    def helm(self, *args, timeout=300):
        return self.command(
            "helm",
            *args,
            "--kube-context",
            CONTEXT,
            "--kubeconfig",
            str(self.kubeconfig),
            timeout=timeout,
        )

    def full(self):
        """Install local credentials and monitoring before Helm uses its CRDs.

        Credentials stay in ignored local files and reach kubectl through stdin.
        Successful installation alone does not establish working metric scrapes.
        """
        for path, size in [
            (self.root / ".local/ops-token", 32),
            (self.root / ".local/grafana-password", 24),
        ]:
            if not path.exists():
                path.write_text(secrets.token_hex(size))
                path.chmod(0o600)
        for namespace in ["bluecrest", "monitoring"]:
            raw = json.dumps(
                {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": namespace}}
            )
            self.kube("apply", "-f", "-", input=raw)
        for namespace, name, values in [
            (
                "bluecrest",
                "ops-gateway-auth",
                {"token": (self.root / ".local/ops-token").read_text().strip()},
            ),
            (
                "monitoring",
                "grafana-admin",
                {
                    "admin-user": "admin",
                    "admin-password": (self.root / ".local/grafana-password").read_text().strip(),
                },
            ),
        ]:
            secret = {
                "apiVersion": "v1",
                "kind": "Secret",
                "metadata": {"namespace": namespace, "name": name},
                "stringData": values,
            }
            self.kube("apply", "-f", "-", input=json.dumps(secret))
        self.command(
            "helm",
            "repo",
            "add",
            "prometheus-community",
            "https://prometheus-community.github.io/helm-charts",
            "--force-update",
        )
        self.helm(
            "upgrade",
            "--install",
            "bluecrest-monitoring",
            "prometheus-community/kube-prometheus-stack",
            "--version",
            (self.root / "infra/monitoring/chart-version").read_text().strip(),
            "-n",
            "monitoring",
            "-f",
            "infra/monitoring/values.yaml",
            "--wait",
            "--timeout",
            "600s",
            timeout=630,
        )
        self.kube(
            "wait",
            "--for=condition=Established",
            "crd/servicemonitors.monitoring.coreos.com",
            "--timeout=90s",
            timeout=100,
        )

    def verify_image_release(self, image, sha):
        """Exercise installed resources with no network, root rights or Git tree.

        The host and image resolve the same reviewed manifest assets independently.
        A successful build alone does not prove those assets survived packaging.
        """
        from market_explorer.agent_release import build_record

        report = {"passed": False, "image": image, "commit": sha}
        self.save("image-release.json", report)
        expected = build_record(sha)
        program = (
            "import os,runpy,sys; assert os.getuid()==10001; "
            "sys.argv=['agent_release','build-record']; "
            "runpy.run_module('market_explorer.agent_release',run_name='__main__')"
        )
        raw = self.command(
            "docker",
            "run",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            "--security-opt",
            "no-new-privileges",
            "--user",
            "10001:10001",
            "--tmpfs",
            "/tmp:rw,size=32m",
            "--entrypoint",
            "python",
            image,
            "-c",
            program,
            timeout=60,
        )
        if len(raw.encode()) > 128000 or json.loads(raw) != expected:
            raise DemoError("Installed image release/source binding differs from reviewed host")
        details = json.loads(self.command("docker", "image", "inspect", image, timeout=15))
        if len(details) != 1 or details[0].get("Config", {}).get("User") != "10001:10001":
            raise DemoError("Image default user is not the expected non-root identity")
        image_id = details[0].get("Id")
        if not isinstance(image_id, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
            raise DemoError("Local image content identity is unavailable")
        # Docker's local image ID identifies its configuration, not a pushed
        # registry manifest; keep the unobserved registry digest explicitly null.
        report.update(
            passed=True,
            releases=expected["releases"],
            image_id=image_id,
            registry_digest=None,
            installed_package=True,
            nonroot=True,
        )
        self.save("image-release.json", report)
        return report

    def register_target(self, state):
        """Record observed identity only inside the already verified owned cluster.

        No namespace is adopted from another cluster: create/up have checked the
        repository ownership token, Docker node IDs and kube-system UID first.
        A later namespace recreation changes this registry and invalidates clients.
        """
        namespace = self.kube("get", "namespace", "bluecrest", "--ignore-not-found", "-o", "json")
        if not namespace:
            self.kube("create", "namespace", "bluecrest")
            namespace = self.kube("get", "namespace", "bluecrest", "-o", "json")
        uid = json.loads(namespace)["metadata"]["uid"]
        server = self.kube(
            "config", "view", "--minify", "-o", "jsonpath={.clusters[0].cluster.server}"
        )
        # Validate observed bytes before publishing them to any client or chart.
        from market_explorer.targets import Target

        target = Target.model_validate(
            {
                "environment": CONTEXT,
                "platform": "kind",
                "context": CONTEXT,
                "namespace": "bluecrest",
                "workloads": ["market-explorer", "incident-demo"],
                "cluster_resource_id": "kind://bluecrest-demo",
                "cluster_uid": state["cluster_uid"],
                "namespace_uid": uid,
                "api_server": server,
            }
        )
        if not target.configured:
            raise DemoError("Observed namespace/API identity is incomplete")
        self.save(
            "target-registry.json",
            {
                "schema_version": "1",
                "targets": {
                    CONTEXT: {
                        "environment": CONTEXT,
                        "platform": "kind",
                        "context": CONTEXT,
                        "namespace": "bluecrest",
                        "workloads": ["market-explorer", "incident-demo"],
                        "cluster_resource_id": "kind://bluecrest-demo",
                        "cluster_uid": state["cluster_uid"],
                        "namespace_uid": uid,
                        "api_server": server,
                    }
                },
            },
        )
        return self.directory / "target-registry.json"

    def up(self, profile):
        """Build, install and verify the requested app or full local profile.

        Require a clean source tree and passing prerequisites before mutation.
        Persist installation progress so failures remain diagnosable; print an
        access command only after the live profile checks pass.
        """
        if not self.doctor(profile):
            raise DemoError(
                "Prerequisites failed; no cluster mutation attempted. See .local/demo/doctor.json"
            )
        if self.command("git", "status", "--porcelain"):
            raise DemoError(
                "Commit reviewed changes before building a commit-identified demo image"
            )
        state = self.create(profile)
        if state.get("profile") == "full" and profile == "app":
            raise DemoError(
                "Refusing implicit full-to-app downgrade; demo-down then demo-up PROFILE=app"
            )
        state.update(status="installing", desired_profile=profile)
        self.save("owner.json", state)
        self.install_cni()
        registry = self.register_target(state)
        sha = self.command("git", "rev-parse", "HEAD")
        image = "bluecrest-market-explorer:demo-" + sha[:12]
        self.command(
            "docker", "build", "--build-arg", f"APP_COMMIT_SHA={sha}", "-t", image, ".", timeout=600
        )
        self.verify_image_release(image, sha)
        self.command("kind", "load", "docker-image", image, "--name", CLUSTER, timeout=180)
        args = [
            "upgrade",
            "--install",
            "market-explorer",
            "infra/helm/market-explorer",
            "-n",
            "bluecrest",
            "--create-namespace",
            "--set",
            f"image.tag={image.split(':')[1]}",
            "--set",
            "replicas=1",
            "--set-file",
            "target.registryJson=" + str(registry),
            "--wait",
            "--timeout",
            "180s",
        ]
        if profile == "full":
            self.full()
            args += [
                "--set",
                "gateway.enabled=true",
                "--set",
                "monitoring.enabled=true",
                "--set",
                "networkPolicy.enabled=true",
                "-f",
                "infra/helm/market-explorer/values-desks.yaml",
            ]
        self.helm(*args)
        self.kube(
            "-n",
            "bluecrest",
            "rollout",
            "status",
            "deployment/market-explorer",
            "--timeout=120s",
            timeout=130,
        )
        if profile == "full":
            for path in ["infra/monitoring/dashboards", "infra/monitoring/rules.yaml"]:
                self.kube("apply", "-f", path)
        state.update(
            profile=profile, image=image, commit=sha, status="installed", installed_at=now()
        )
        self.save("owner.json", state)
        self.verify(profile)
        self.access("app", False)

    @contextlib.contextmanager
    def forward(self, service):
        """Yield a loopback URL after app health succeeds, then stop our forward.

        Verification uses the app service: its health response proves more than
        an open local socket. A timeout or caller failure still triggers cleanup.
        """
        namespace, name, port, target = ACCESS[service]
        if not port_free(port):
            raise DemoError(f"Verification requires free loopback port {port}")
        args = [
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            CONTEXT,
            "-n",
            namespace,
            "port-forward",
            "--address",
            "127.0.0.1",
            f"service/{name}",
            f"{port}:{target}",
        ]
        with subprocess.Popen(
            args, cwd=self.root, env=self.env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        ) as child:
            try:
                deadline = time.monotonic() + 30
                while time.monotonic() < deadline:
                    if child.poll() is not None:
                        raise DemoError("Port-forward exited before becoming ready")
                    try:
                        # A listening kubectl socket alone does not establish that
                        # its stream to the ready backend has opened successfully.
                        with urllib.request.urlopen(
                            f"http://127.0.0.1:{port}/_stcore/health", timeout=0.5
                        ) as response:
                            if response.status == 200 and response.read(3) == b"ok":
                                break
                    except OSError:
                        pass
                    time.sleep(0.5)
                else:
                    raise DemoError("Application health through port-forward unavailable within30s")
                yield f"http://127.0.0.1:{port}"
            finally:
                # Stop only the subprocess created here, never another listener
                # that happens to share the requested port or command name.
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)

    def verify(self, profile):
        """Check the installed image, Service traffic, browser and profile extras.

        Full mode also exercises monitoring and desk isolation. Save progress
        before each check so a failed or interrupted run cannot look successful.
        """
        state = self.owned()
        if state.get("status") != "installed":
            raise DemoError(
                "Installation incomplete; inspect diagnostics and resume demo-up or demo-down"
            )
        if profile != state.get("profile"):
            raise DemoError("Requested profile differs from installed profile")
        report = {
            "at": now(),
            "profile": profile,
            "commit": state.get("commit"),
            "image": state.get("image"),
            "checks": {},
            "passed": False,
        }
        # Replace old success before contacting the workload; only the final
        # checkpoint marks this particular verification attempt as passed.
        self.save("verification.json", report)
        self.kube(
            "-n",
            "bluecrest",
            "rollout",
            "status",
            "deployment/market-explorer",
            "--timeout=120s",
            timeout=130,
        )
        deployment = json.loads(
            self.kube("-n", "bluecrest", "get", "deployment", "market-explorer", "-o", "json")
        )
        images = [
            container["image"] for container in deployment["spec"]["template"]["spec"]["containers"]
        ]
        if not state.get("image") or images != [state["image"]]:
            raise DemoError("Installed application image differs from the recorded demo build")
        if (
            deployment["spec"]["replicas"] != 1
            or deployment["status"].get("updatedReplicas") != 1
            or deployment["status"].get("availableReplicas") != 1
        ):
            raise DemoError("Single-replica application is not updated and available")
        report["checks"]["rollout"] = "passed"
        report["active_check"] = "service_routing"
        self.save("verification.json", report)
        self.command(
            "uv",
            "run",
            "python",
            "scripts/verify-service-routing.py",
            "--profile",
            profile,
            timeout=180,
        )
        report["checks"]["service_routing"] = "passed"
        report["active_check"] = "browser"
        self.save("verification.json", report)
        # A live rendered chart test checks the application, not only its HTML shell.
        with self.forward("app") as url:
            args = [
                "uv",
                "run",
                "python",
                "scripts/browser-smoke.py",
                "--url",
                url,
                "--screenshots",
                ".local/demo/screenshots",
            ]
            browser = os.environ.get("DEMO_BROWSER_EXECUTABLE")
            if not browser and sys.platform == "darwin":
                candidate = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
                browser = candidate if Path(candidate).is_file() else None
            if browser:
                args += ["--browser-executable", browser]
            if profile == "app":
                args += ["--expect-unavailable"]
            self.command(*args, timeout=180)
        report["checks"]["browser_and_actual_mcp"] = "passed"
        report["active_check"] = "monitoring" if profile == "full" else "complete"
        self.save("verification.json", report)
        if profile == "full":
            self.command("bash", "scripts/verify-observability.sh", timeout=360)
            report["checks"]["monitoring"] = "passed"
            report["active_check"] = "desks"
            self.save("verification.json", report)
            self.command("bash", "scripts/verify-desks.sh", timeout=360)
            report["checks"].update(monitoring="passed", desk_rbac_and_actual_network="passed")
        else:
            report["checks"].update(
                monitoring="not applicable to app profile", desks="not applicable to app profile"
            )
        report["active_check"] = "complete"
        report["passed"] = True
        report["finished_at"] = now()
        self.save("verification.json", report)
        print(json.dumps(report, indent=2))

    def access(self, service, start):
        """Print a scoped access command, or run it in the foreground on request.

        Only installed profiles are eligible; monitoring services require full.
        Printing the command does not start a tunnel or prove browser access.
        """
        state = self.owned()
        if state.get("status") != "installed":
            raise DemoError("Installation incomplete; access cannot establish a successful profile")
        if service != "app" and state.get("profile") != "full":
            raise DemoError("Dashboard/gateway access requires the full profile")
        namespace, name, port, target = ACCESS[service]
        args = [
            "kubectl",
            "--kubeconfig",
            str(self.kubeconfig),
            "--context",
            CONTEXT,
            "-n",
            namespace,
            "port-forward",
            "--address",
            "127.0.0.1",
            f"service/{name}",
            f"{port}:{target}",
        ]
        import shlex

        print(f"http://127.0.0.1:{port}\n" + shlex.join(args))
        if start:
            if not port_free(port):
                raise DemoError(f"Loopback port {port} is occupied")
            # The user explicitly requests a foreground, interruptible forward.
            raise SystemExit(subprocess.call(args, env=self.env, cwd=self.root))

    def down(self):
        """Delete only the verified owned cluster, retaining local evidence.

        Images, credentials and kubeconfig remain available for inspection.
        Ambiguous ownership fails before the destructive kind command runs.
        """
        if CLUSTER not in self.clusters():
            if self.marker.exists():
                self.state()
                self.marker.unlink()
            print("Demo cluster absent; retained reports, kubeconfig, images and local files")
            return
        self.owned()
        self.command(
            "kind",
            "delete",
            "cluster",
            "--name",
            CLUSTER,
            "--kubeconfig",
            str(self.kubeconfig),
            timeout=180,
        )
        self.marker.unlink()
        print(
            "Deleted owned demo cluster only; reports, images, credentials and kubeconfig retained locally"
        )

    def diagnostics(self):
        """Save selected Pod status, including failures before app installation.

        Do not collect raw logs or Secret contents. If ownership cannot be
        established, record that limit instead of inspecting another cluster.
        """
        try:
            self.owned()
        except (DemoError, ValueError, KeyError):
            self.save(
                "diagnostics.json",
                {"at": now(), "state": "unavailable; ownership/API not verified"},
            )
            return
        result = {
            "at": now(),
            "ownership": "verified",
            "lifecycle_status": self.state().get("status"),
            "namespaces": {},
        }
        for namespace in ["kube-system", "bluecrest"]:
            try:
                body = json.loads(self.kube("-n", namespace, "get", "pods", "-o", "json"))
                rows = [
                    {
                        "name": p["metadata"]["name"],
                        "phase": p.get("status", {}).get("phase"),
                        "container_states": [
                            {
                                "ready": c.get("ready"),
                                "restarts": c.get("restartCount"),
                                "waiting_reason": c.get("state", {})
                                .get("waiting", {})
                                .get("reason"),
                                "terminated_reason": c.get("state", {})
                                .get("terminated", {})
                                .get("reason"),
                            }
                            for c in p.get("status", {}).get("containerStatuses", [])
                        ],
                        "conditions": [
                            {"type": c["type"], "status": c["status"]}
                            for c in p.get("status", {}).get("conditions", [])
                        ],
                    }
                    for p in body["items"]
                ]
                result["namespaces"][namespace] = {"pods": rows}
            except (DemoError, ValueError, KeyError, TypeError):
                result["namespaces"][namespace] = {"state": "collection unavailable"}
        self.save("diagnostics.json", result)


def main():
    """Dispatch one lifecycle action and retain bounded diagnostics on failure."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=["doctor", "up", "verify", "access", "down", "assert-owned"]
    )
    parser.add_argument("--profile", choices=["auto", "app", "full"], default="auto")
    parser.add_argument("--service", choices=list(ACCESS), default="app")
    parser.add_argument("--start", action="store_true")
    args = parser.parse_args()
    demo = Demo()
    profile = args.profile
    try:
        if profile == "auto":
            profile = (
                demo.state().get("desired_profile", demo.state().get("profile", "app"))
                if demo.marker.exists()
                else "app"
            )
        if args.command == "doctor":
            return 0 if demo.doctor(profile) else 1
        if args.command == "assert-owned":
            demo.owned()
        elif args.command == "up":
            with lifecycle_lock(demo.directory):
                demo.up(profile)
        elif args.command == "verify":
            demo.verify(profile)
        elif args.command == "access":
            demo.access(args.service, args.start)
        elif args.command == "down":
            with lifecycle_lock(demo.directory):
                demo.down()
    except (DemoError, OSError, ValueError, KeyError) as exc:
        demo.diagnostics()
        print(
            f"Demo failed: {exc}. Evidence: .local/demo; see docs/REVIEWER_ENVIRONMENT.md",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
