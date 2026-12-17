"""Authenticated read-only gateway with killable, wall-clock bounded workers."""

import asyncio
import hmac
import inspect
import json
import multiprocessing
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from market_explorer.metrics import record_gateway
from market_explorer.ops_service import OPERATIONS, Operations, envelope
from market_explorer.targets import load_target, request_target_matches

WORKER_SECONDS = 8
SLOTS = asyncio.Semaphore(1)


@asynccontextmanager
async def lifespan(app):
    from market_explorer.metrics import ensure_server

    ensure_server(int(os.environ.get("OPS_METRICS_PORT", "9100")))
    yield


app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def instrument_operation(request: Request, call_next):
    """Count each actual operation response, including rejected authentication/body."""
    if not request.url.path.startswith("/v1/"):
        return await call_next(request)
    started = time.monotonic()
    status = "error"
    try:
        response = await call_next(request)
        status = (
            "success"
            if response.status_code < 300
            else (
                "unauthorized"
                if response.status_code == 401
                else "rejected" if response.status_code < 500 else "unavailable"
            )
        )
        return response
    finally:
        record_gateway(request.url.path.split("/")[-1], status, time.monotonic() - started)


def service_worker(connection, operation, arguments):
    """Only this fixed callable runs in the child; no submitted code or shell."""
    try:
        with Operations() as service:
            result = service.call(operation, arguments)
        payload = {"code": 200, "body": result}
    except (ValueError, TypeError):
        payload = {
            "code": 400,
            "body": envelope(
                state="unavailable", error="Invalid or out-of-scope operation arguments"
            ),
        }
    except Exception:  # noqa: BLE001 - sources fail closed without returning credentials
        payload = {
            "code": 503,
            "body": envelope(state="unavailable", error="Live operations source unavailable"),
        }
    try:
        raw = json.dumps(payload, allow_nan=False).encode()
        if len(raw) > 256000:
            raise ValueError("Response budget exceeded")
        connection.send_bytes(raw)
    finally:
        connection.close()


def isolated_call(operation, arguments, target=None):
    context = multiprocessing.get_context("spawn")
    receive, send = context.Pipe(duplex=False)
    worker = context.Process(
        target=target or service_worker, args=(send, operation, arguments), daemon=True
    )
    worker.start()
    send.close()
    try:
        if not receive.poll(WORKER_SECONDS):
            return {
                "code": 503,
                "body": envelope(
                    state="unavailable",
                    error="Operations source exceeded eight-second wall-clock deadline",
                ),
            }
        return json.loads(receive.recv_bytes(256000))
    except (EOFError, OSError, ValueError):
        return {
            "code": 503,
            "body": envelope(state="unavailable", error="Operations worker failed"),
        }
    finally:
        receive.close()
        if worker.is_alive():
            worker.terminate()
        worker.join(timeout=0.3)
        if worker.is_alive():
            worker.kill()
            worker.join(timeout=0.3)
        worker.close()


@app.get("/healthz")
def health():
    configured = bool(os.environ.get("OPS_GATEWAY_TOKEN"))
    return JSONResponse(
        {"status": "ok" if configured else "unconfigured", "configured": configured},
        status_code=200 if configured else 503,
    )


@app.post("/v1/{operation}")
async def operation_call(operation: str, request: Request):
    token = os.environ.get("OPS_GATEWAY_TOKEN", "")
    if not token or not hmac.compare_digest(
        request.headers.get("authorization", "").encode(), b"Bearer " + token.encode()
    ):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    try:
        selected = load_target()
        if not request_target_matches(request.headers, selected):
            return JSONResponse({"error": "Target identity mismatch"}, status_code=409)
    except ValueError:
        return JSONResponse({"error": "Trusted target unavailable"}, status_code=503)
    raw = bytearray()
    try:
        async with asyncio.timeout(2):
            async for chunk in request.stream():
                raw.extend(chunk)
                if len(raw) > 8192:
                    return JSONResponse({"error": "Request too large"}, status_code=413)
    except TimeoutError:
        return JSONResponse({"error": "Request body deadline exceeded"}, status_code=408)
    acquired = False
    try:
        arguments = json.loads(raw or b"{}")
        if operation not in OPERATIONS or not isinstance(arguments, dict):
            raise ValueError("Unsupported operation")
        inspect.signature(getattr(Operations, operation)).bind(None, **arguments)
        await asyncio.wait_for(SLOTS.acquire(), timeout=0.1)
        acquired = True
        from starlette.concurrency import run_in_threadpool

        result = await run_in_threadpool(isolated_call, operation, arguments)
        return JSONResponse(result["body"], status_code=result["code"])
    except (ValueError, TypeError):
        return JSONResponse(
            envelope(state="unavailable", error="Invalid operation arguments"), status_code=400
        )
    except TimeoutError:
        return JSONResponse(
            envelope(state="unavailable", error="Operations gateway busy; retry manually"),
            status_code=503,
        )
    finally:
        if acquired:
            SLOTS.release()
