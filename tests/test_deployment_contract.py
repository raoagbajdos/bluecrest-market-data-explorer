"""Production lifecycle decisions with controlled clients, not live rollout evidence."""

import json
import runpy
import sys
from pathlib import Path

import pytest

MODULE = runpy.run_path(str(Path("scripts/demo.py").resolve()))
Demo, DemoError = MODULE["Demo"], MODULE["DemoError"]


class Commands:
    def __init__(self, root, exists=False):
        self.root = root
        self.exists = exists
        self.calls = []
        self.container = "a" * 64
        self.token = None
        self.fail_create = False
        self.fail_owner_write = False
        self.foreign_node_label = False

    def __call__(self, args, **kwargs):
        self.calls.append(args)
        assert kwargs["env"]["KUBECONFIG"] == str(self.root / ".local/demo/kubeconfig")
        if args[:3] == ["kind", "get", "clusters"]:
            return "bluecrest-demo" if self.exists else ""
        if args[:3] == ["kind", "get", "nodes"]:
            return "bluecrest-demo-control-plane"
        if args[:2] == ["docker", "inspect"]:
            return json.dumps(
                [
                    {
                        "Id": self.container,
                        "Config": {"Labels": {"io.x-k8s.kind.cluster": "bluecrest-demo"}},
                    }
                ]
            )
        if args[:3] == ["kind", "create", "cluster"]:
            self.exists = True
            Path(kwargs["env"]["KUBECONFIG"]).touch()
            if self.fail_create:
                raise DemoError("kind bootstrap deadline")
            return ""
        if args[0] == "kubectl":
            assert args[1:5] == [
                "--kubeconfig",
                str(self.root / ".local/demo/kubeconfig"),
                "--context",
                "kind-bluecrest-demo",
            ]
            rest = args[5:]
            owner = json.loads((self.root / ".local/demo/owner.json").read_text())["owner"]
            if rest[:2] == ["get", "nodes"]:
                return json.dumps(
                    {
                        "items": [
                            {
                                "metadata": {
                                    "labels": {
                                        "bluecrest.demo/owner": (
                                            "foreign" if self.foreign_node_label else owner
                                        )
                                    }
                                }
                            }
                        ]
                    }
                )
            if rest[:3] == ["get", "namespace", "bluecrest"]:
                return json.dumps({"metadata": {"uid": "bluecrest-namespace-uid"}})
            if rest[:2] == ["config", "view"]:
                return "https://127.0.0.1:6443"
            if rest[:3] == ["get", "namespace", "kube-system"]:
                return "cluster-uid"
            if rest[:4] == ["-n", "kube-system", "get", "configmap"]:
                if self.token is None:
                    raise DemoError("ConfigMap not found")
                return self.token
            if rest[:2] == ["apply", "-f"]:
                body = json.loads(kwargs["input"])
                if self.fail_owner_write:
                    raise DemoError("write interrupted")
                self.token = body["data"]["owner"]
            return ""
        if args[:3] == ["git", "rev-parse", "HEAD"]:
            return "b" * 40
        return ""


def environment(tmp_path, exists=False):
    commands = Commands(tmp_path, exists)
    return Demo(tmp_path, commands), commands


def test_same_name_is_not_ownership(tmp_path):
    demo, commands = environment(tmp_path, exists=True)
    with pytest.raises(DemoError, match="No ownership record"):
        demo.create("app")
    with pytest.raises(DemoError, match="No ownership record"):
        demo.down()
    assert commands.calls == [["kind", "get", "clusters"], ["kind", "get", "clusters"]]


def test_create_and_reuse_require_exact_identity(tmp_path):
    demo, commands = environment(tmp_path)
    state = demo.create("app")
    assert state["cluster_uid"] == "cluster-uid"
    assert demo.create("app")["owner"] == state["owner"]
    assert len([c for c in commands.calls if c[:3] == ["kind", "create", "cluster"]]) == 1
    commands.container = "c" * 64
    with pytest.raises(DemoError, match="identity changed"):
        demo.down()
    assert not any(c[:3] == ["kind", "delete", "cluster"] for c in commands.calls)


@pytest.mark.parametrize("failure", ["bootstrap", "configmap"])
def test_partial_creation_with_proven_label_can_be_torn_down(tmp_path, failure):
    demo, commands = environment(tmp_path)
    commands.fail_create = failure == "bootstrap"
    commands.fail_owner_write = failure == "configmap"
    with pytest.raises(DemoError):
        demo.create("app")
    assert demo.state()["node_ids"]
    demo.down()
    deletion = next(c for c in commands.calls if c[:3] == ["kind", "delete", "cluster"])
    assert deletion[3:] == ["--name", "bluecrest-demo", "--kubeconfig", str(demo.kubeconfig)]
    assert not demo.marker.exists()


def test_unproven_partial_creation_is_never_deleted_by_name(tmp_path):
    demo, commands = environment(tmp_path)
    commands.fail_create = True
    commands.foreign_node_label = True
    with pytest.raises(DemoError):
        demo.create("app")
    with pytest.raises(DemoError, match="identity changed"):
        demo.down()
    assert not any(c[:3] == ["kind", "delete", "cluster"] for c in commands.calls)


def test_interrupted_owner_write_can_resume(tmp_path):
    demo, commands = environment(tmp_path)
    commands.fail_owner_write = True
    with pytest.raises(DemoError):
        demo.create("app")
    commands.fail_owner_write = False
    assert demo.create("app")["status"] == "created"
    assert demo.owned()["owner"] == commands.token


def test_partial_full_upgrade_cannot_claim_app_pass(tmp_path, monkeypatch):
    demo, commands = environment(tmp_path)
    state = demo.create("app")
    state["status"] = "installed"
    demo.save("owner.json", state)
    monkeypatch.setattr(demo, "doctor", lambda _: True)
    monkeypatch.setattr(
        demo, "install_cni", lambda: (_ for _ in ()).throw(DemoError("CNI unavailable"))
    )
    with pytest.raises(DemoError):
        demo.up("full")
    assert demo.state()["status"] == "installing"
    assert demo.state()["desired_profile"] == "full"
    with pytest.raises(DemoError, match="incomplete"):
        demo.verify("app")
    with pytest.raises(DemoError, match="incomplete"):
        demo.access("app", False)


def test_build_load_and_install_use_same_image_and_context(tmp_path, monkeypatch):
    demo, commands = environment(tmp_path)
    monkeypatch.setattr(demo, "doctor", lambda _: True)
    monkeypatch.setattr(demo, "install_cni", lambda: None)
    monkeypatch.setattr(demo, "verify", lambda _: None)
    monkeypatch.setattr(demo, "access", lambda *args: None)
    verified_images = []
    # This lifecycle test isolates command construction; the actual image-check
    # method has positive and mismatch tests below with controlled Docker output.
    monkeypatch.setattr(
        demo, "verify_image_release", lambda image, sha: verified_images.append((image, sha))
    )
    demo.up("app")
    built = next(c for c in commands.calls if c[:2] == ["docker", "build"])
    image = built[built.index("-t") + 1]
    loaded = next(c for c in commands.calls if c[:3] == ["kind", "load", "docker-image"])
    assert loaded[3] == image
    assert verified_images == [(image, "b" * 40)]
    helm = next(c for c in commands.calls if c[0] == "helm")
    assert "image.tag=" + image.split(":")[1] in helm
    assert helm[helm.index("--kube-context") + 1] == "kind-bluecrest-demo"
    assert helm[helm.index("--kubeconfig") + 1] == str(demo.kubeconfig)


def test_real_child_failure_never_becomes_success(tmp_path):
    with pytest.raises(DemoError, match="exit 7"):
        MODULE["execute"]([sys.executable, "-c", "raise SystemExit(7)"], env={}, cwd=tmp_path)


def test_overlapping_lifecycle_mutations_are_rejected(tmp_path):
    lock = MODULE["lifecycle_lock"]
    with lock(tmp_path):
        with pytest.raises(DemoError, match="lifecycle lock"):
            with lock(tmp_path):
                pytest.fail("Concurrent mutation entered")
    with lock(tmp_path):
        pass  # Released locks permit an ordinary retry.


def test_dirty_build_is_rejected_before_creating_cluster(tmp_path, monkeypatch):
    demo, commands = environment(tmp_path)
    monkeypatch.setattr(demo, "doctor", lambda _: True)
    original = demo.run

    def dirty(args, **kwargs):
        if args == ["git", "status", "--porcelain"]:
            return " M src/market_explorer/data.py"
        return original(args, **kwargs)

    demo.run = dirty
    with pytest.raises(DemoError, match="Commit reviewed changes"):
        demo.up("app")
    assert not demo.marker.exists()
    assert not commands.calls


def test_changed_cluster_owner_token_blocks_teardown(tmp_path):
    demo, commands = environment(tmp_path)
    demo.create("app")
    commands.token = "foreign"
    with pytest.raises(DemoError, match="token differs"):
        demo.down()
    assert not any(c[:3] == ["kind", "delete", "cluster"] for c in commands.calls)


def test_doctor_uses_only_actual_runtime_dependencies(tmp_path, monkeypatch):
    demo, commands = environment(tmp_path)
    demo.env["DEMO_BROWSER_EXECUTABLE"] = sys.executable
    monkeypatch.setitem(Demo.doctor.__globals__, "port_free", lambda _: True)

    def versions(args, **kwargs):
        if args[0] == "rg":
            pytest.fail("ripgrep is a development search tool, not a deployment prerequisite")
        if args[:2] == ["docker", "info"]:
            return json.dumps(
                {
                    "ServerVersion": "29.4.2",
                    "CgroupVersion": "2",
                    "NCPU": 2,
                    "MemTotal": 8 * 1024**3,
                }
            )
        if args[0] == "sysctl":
            return str(16 * 1024**3)
        return {
            "kind": "kind v0.31.0",
            "kubectl": "v1.35.0",
            "helm": "v3.19.0",
            "uv": "uv 0.13.13",
        }.get(args[0], "installed")

    demo.run = versions
    assert demo.doctor("app")
    report = json.loads((demo.directory / "doctor.json").read_text())
    assert report["ok"] and report["runtime"]["CgroupVersion"] == "2"


def test_healthy_wrong_image_does_not_pass_verification(tmp_path, monkeypatch):
    demo, commands = environment(tmp_path)
    state = demo.create("app")
    state.update(status="installed", image="bluecrest-market-explorer:intended")
    demo.save("owner.json", state)
    original = demo.run

    def healthy_wrong(args, **kwargs):
        if args[0] == "kubectl" and "deployment" in args and "json" in args:
            return json.dumps(
                {
                    "spec": {
                        "replicas": 1,
                        "template": {"spec": {"containers": [{"image": "foreign:healthy"}]}},
                    },
                    "status": {"updatedReplicas": 1, "availableReplicas": 1},
                }
            )
        return original(args, **kwargs)

    demo.run = healthy_wrong
    monkeypatch.setattr(
        demo, "forward", lambda _: pytest.fail("Do not contact a substituted image")
    )
    with pytest.raises(DemoError, match="differs from the recorded"):
        demo.verify("app")
    assert not json.loads((demo.directory / "verification.json").read_text())["passed"]


def test_cni_diagnostics_survive_absent_application_namespace(tmp_path):
    demo, commands = environment(tmp_path)
    demo.create("app")
    original = demo.run

    def states(args, **kwargs):
        if args[0] == "kubectl" and "pods" in args:
            if "bluecrest" in args:
                raise DemoError("namespace does not exist yet")
            return json.dumps(
                {
                    "items": [
                        {
                            "metadata": {"name": "calico-node"},
                            "status": {
                                "phase": "Pending",
                                "containerStatuses": [
                                    {
                                        "state": {
                                            "waiting": {
                                                "reason": "ImagePullBackOff",
                                                "message": "private-text",
                                            }
                                        },
                                        "env": "secret-value",
                                    }
                                ],
                            },
                        }
                    ]
                }
            )
        return original(args, **kwargs)

    demo.run = states
    demo.diagnostics()
    text = (demo.directory / "diagnostics.json").read_text()
    report = json.loads(text)
    assert report["ownership"] == "verified"
    assert (
        report["namespaces"]["kube-system"]["pods"][0]["container_states"][0]["waiting_reason"]
        == "ImagePullBackOff"
    )
    assert report["namespaces"]["bluecrest"]["state"] == "collection unavailable"
    assert "private-text" not in text and "secret-value" not in text


def test_port_forward_waits_for_application_health_and_cleans_up(tmp_path, monkeypatch):
    from urllib.error import URLError

    demo, commands = environment(tmp_path)
    exited = []

    class Process:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def poll(self):
            return None

        def terminate(self):
            exited.append("terminated")

        def wait(self, timeout):
            exited.append("reaped")

    class Health:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self, size):
            return b"ok"

    attempts = []

    def urlopen(url, timeout):
        attempts.append(url)
        if len(attempts) < 3:
            raise URLError("backend not ready")
        return Health()

    monkeypatch.setattr(MODULE["subprocess"], "Popen", lambda *a, **k: Process())
    monkeypatch.setattr(MODULE["urllib"].request, "urlopen", urlopen)
    monkeypatch.setattr(MODULE["time"], "sleep", lambda _: None)
    monkeypatch.setitem(Demo.forward.__wrapped__.__globals__, "port_free", lambda _: True)
    with demo.forward("app") as url:
        assert len(attempts) == 3 and url == "http://127.0.0.1:18501"
    assert exited == ["terminated", "reaped"]


def test_failed_service_routing_stops_browser_and_preserves_failed_gate(tmp_path, monkeypatch):
    demo, _ = environment(tmp_path)
    state = {"status": "installed", "profile": "app", "image": "demo:verified"}
    monkeypatch.setattr(demo, "owned", lambda: state)
    deployment = {
        "spec": {"replicas": 1, "template": {"spec": {"containers": [{"image": state["image"]}]}}},
        "status": {"updatedReplicas": 1, "availableReplicas": 1},
    }
    monkeypatch.setattr(demo, "kube", lambda *a, **k: json.dumps(deployment))

    def command(*args, **kwargs):
        assert "scripts/verify-service-routing.py" in args
        assert kwargs["timeout"] == 180
        raise DemoError("Service routing failed")

    monkeypatch.setattr(demo, "command", command)
    monkeypatch.setattr(demo, "forward", lambda _: pytest.fail("Routing failure must stop browser"))
    with pytest.raises(DemoError, match="Service routing failed"):
        demo.verify("app")
    report = json.loads((demo.directory / "verification.json").read_text())
    assert not report["passed"]
    assert report["active_check"] == "service_routing"
    assert report["checks"] == {"rollout": "passed"}


def test_image_installed_release_requires_exact_source_and_nonroot(tmp_path, monkeypatch):
    from market_explorer import agent_release

    demo, _ = environment(tmp_path)
    expected = {
        "schema_version": "1",
        "source_commit": "a" * 40,
        "image_digest": None,
        "releases": {"operations": {"digest": "approved"}},
    }
    monkeypatch.setattr(agent_release, "build_record", lambda sha: expected)
    calls = []

    def command(*args, **kwargs):
        calls.append(args)
        if args[:2] == ("docker", "run"):
            assert "none" in args and "--read-only" in args
            assert "10001:10001" in args and "ALL" in args
            assert kwargs["timeout"] == 60
            return json.dumps(expected)
        return json.dumps([{"Id": "sha256:" + "b" * 64, "Config": {"User": "10001:10001"}}])

    monkeypatch.setattr(demo, "command", command)
    report = demo.verify_image_release("demo:tag", "a" * 40)
    assert report["passed"] and report["registry_digest"] is None
    assert report["image_id"] == "sha256:" + "b" * 64
    assert len(calls) == 2


def test_image_release_mismatch_cannot_leave_a_passing_record(tmp_path, monkeypatch):
    from market_explorer import agent_release

    demo, _ = environment(tmp_path)
    monkeypatch.setattr(agent_release, "build_record", lambda sha: {"source_commit": sha})
    monkeypatch.setattr(demo, "command", lambda *a, **k: '{"source_commit":"wrong"}')
    with pytest.raises(DemoError, match="differs"):
        demo.verify_image_release("demo:tag", "a" * 40)
    assert not json.loads((demo.directory / "image-release.json").read_text())["passed"]
