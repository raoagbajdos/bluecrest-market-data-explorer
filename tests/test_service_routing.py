"""Execute the fixed routing program with controlled HTTP; not live dataplane proof."""

import contextlib
import io
import json
import runpy
import urllib.request
from pathlib import Path

import pytest

M = runpy.run_path(str(Path("scripts/verify-service-routing.py").resolve()))


class Demo:
    def __init__(self, root, profile="app"):
        self.root = root
        self.profile = profile
        self.image = "bluecrest-market-explorer:verified-build"
        self.calls = []
        self.raw = None

    def owned(self):
        return {
            "status": "installed",
            "profile": self.profile,
            "image": self.image,
            "commit": "a" * 40,
            "owner": "owner-fixture",
        }

    def kube(self, *args, **kwargs):
        self.calls.append(args)
        if "wait" in args:
            assert kwargs["timeout"] == 50
            return ""
        if "job" in args:
            if "get" in args:
                if "--ignore-not-found" in args:
                    return ""
                return json.dumps(
                    {
                        "metadata": {"labels": {"bluecrest.demo/owner": "owner-fixture"}},
                        "status": {"succeeded": 1},
                    }
                )
            return ""
        if "create" in args:
            job = json.loads(kwargs["input"])
            pod = job["spec"]["template"]["spec"]
            assert not pod["automountServiceAccountToken"]
            assert job["spec"]["activeDeadlineSeconds"] == 30
            assert job["spec"]["backoffLimit"] == 0
            assert job["spec"]["template"]["metadata"]["labels"].get("app") != "market-explorer"
            exec(compile(pod["containers"][0]["command"][-1], "<proof-job>", "exec"), {})
            return ""
        if "get" in args:
            return json.dumps(
                {"spec": {"template": {"spec": {"containers": [{"image": self.image}]}}}}
            )
        assert args[:7] == (
            "-n",
            "bluecrest",
            "exec",
            "deployment/market-explorer",
            "-c",
            "app",
            "--",
        )
        assert kwargs["timeout"] == 35
        if self.raw is not None:
            return self.raw
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            exec(compile(args[-1], "<fixed-probe>", "exec"), {})
        return output.getvalue()


class Response:
    def __init__(self, body):
        self.body = body
        self.status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, limit):
        return self.body[:limit]


@pytest.mark.parametrize("profile", ["app", "full"])
def test_real_probe_program_validates_http_and_connected_gateway(tmp_path, monkeypatch, profile):
    urls = []
    monkeypatch.setenv("OPS_GATEWAY_URL", "http://ops-gateway:8080")
    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "fixture-only-token")

    def open_url(request, timeout):
        url = request.full_url if isinstance(request, urllib.request.Request) else request
        urls.append(url)
        if "ops-gateway" in url:
            assert request.get_header("Authorization") == "Bearer fixture-only-token"
            assert request.data == b"{}"
            return Response(b'{"state":"connected","data":[{"name":"market-explorer","ready":1}]}')
        return Response(b"ok")

    monkeypatch.setattr(urllib.request, "urlopen", open_url)
    demo = Demo(tmp_path, profile)
    result = M["verify"](demo, profile)
    assert result["passed"]
    assert len(urls) == (2 if profile == "full" else 1)
    assert "fixture-only-token" not in json.dumps(result)
    assert "fixture-only-token" not in str(demo.calls)


def test_gateway_unavailable_cannot_be_a_pass(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_GATEWAY_URL", "http://ops-gateway:8080")
    monkeypatch.setenv("OPS_GATEWAY_TOKEN", "fixture")
    monkeypatch.setattr(
        urllib.request,
        "urlopen",
        lambda *a, **k: (
            Response(b"ok")
            if isinstance(a[0], str)
            else Response(b'{"state":"unavailable","data":[]}')
        ),
    )
    with pytest.raises(ValueError, match="proof failed"):
        M["verify"](Demo(tmp_path, "full"), "full")
    report = json.loads((tmp_path / ".local/evidence/service-routing.json").read_text())
    assert report["checks"]["application_service_http"]
    assert not report["checks"]["application_to_gateway_service"]


@pytest.mark.parametrize(
    "raw",
    [
        "not-json",
        '{"application_service_http":1}',
        '{"application_service_http":true,"unexpected":true}',
    ],
)
def test_malformed_exec_result_fails_without_exporting_raw_payload(tmp_path, raw, monkeypatch):
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Response(b"ok"))
    demo = Demo(tmp_path, "full")
    demo.raw = raw
    with pytest.raises(ValueError):
        M["verify"](demo, "full")
    report = (tmp_path / ".local/evidence/service-routing.json").read_text()
    assert not json.loads(report)["passed"]
    assert raw not in report


def test_failed_ownership_clears_previous_success_before_any_exec(tmp_path, monkeypatch):
    demo = Demo(tmp_path)
    output = tmp_path / "proof.json"
    output.write_text('{"passed":true}')
    monkeypatch.setattr(demo, "owned", lambda: (_ for _ in ()).throw(ValueError("foreign")))
    with pytest.raises(ValueError):
        M["verify"](demo, "app", output)
    assert not json.loads(output.read_text())["passed"]
    assert not demo.calls


def test_foreign_named_job_is_never_deleted(tmp_path, monkeypatch):
    demo = Demo(tmp_path)

    def foreign(*args, **kwargs):
        assert "delete" not in args and "create" not in args
        return '{"metadata":{"labels":{"bluecrest.demo/owner":"foreign"}}}'

    monkeypatch.setattr(demo, "kube", foreign)
    with pytest.raises(ValueError, match="foreign"):
        M["application_job"](demo, demo.owned())


def test_failed_bounded_job_cannot_produce_routing_pass(tmp_path, monkeypatch):
    demo = Demo(tmp_path)
    original = demo.kube
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: Response(b"ok"))

    def failed(*args, **kwargs):
        if "wait" in args:
            assert kwargs["timeout"] == 50
            raise RuntimeError("deadline exceeded")
        return original(*args, **kwargs)

    monkeypatch.setattr(demo, "kube", failed)
    with pytest.raises(ValueError, match="proof failed"):
        M["verify"](demo, "app")
    assert not json.loads((tmp_path / ".local/evidence/service-routing.json").read_text())["passed"]


def test_shared_deadline_covers_multiple_cli_calls():
    ticks = iter([0, 100, 160, 166])
    timeouts = []

    def runner(args, **kwargs):
        timeouts.append(kwargs["timeout"])

    bounded = M["bounded_runner"](runner, clock=lambda: next(ticks))
    bounded(["kubectl"], timeout=50)
    bounded(["kubectl"], timeout=50)
    with pytest.raises(TimeoutError):
        bounded(["kubectl"], timeout=50)
    assert timeouts == [50, 5]
