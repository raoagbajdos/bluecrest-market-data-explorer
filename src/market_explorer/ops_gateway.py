"""Authenticated internal read-only operations gateway."""

import hmac
import json
import os
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from market_explorer.ops_service import Operations, envelope


@asynccontextmanager
async def lifespan(app):
    from market_explorer.metrics import ensure_server

    ensure_server(int(os.environ.get("OPS_METRICS_PORT", "9100")))
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/healthz")
def health():
    return {"status": "ok", "configured": bool(os.environ.get("OPS_GATEWAY_TOKEN"))}


@app.post("/v1/{operation}")
async def operation_call(operation: str, request: Request):
    token = os.environ.get("OPS_GATEWAY_TOKEN", "")
    if not token or not hmac.compare_digest(
        request.headers.get("authorization", ""), "Bearer " + token
    ):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    raw = bytearray()
    async for chunk in request.stream():
        raw.extend(chunk)
        if len(raw) > 8192:
            return JSONResponse({"error": "Request too large"}, status_code=413)
    started = time.monotonic()
    status = "success"
    try:
        arguments = json.loads(raw or b"{}")
        if not isinstance(arguments, dict):
            raise TypeError("Arguments must be an object")
        # Blocking API calls run off the ASGI event loop.
        from starlette.concurrency import run_in_threadpool

        def execute():
            with Operations() as service:
                return service.call(operation, arguments)

        result = await run_in_threadpool(execute)
    except (ValueError, TypeError):
        status = "rejected"
        return JSONResponse(
            envelope(state="unavailable", error="Invalid or out-of-scope operation arguments"),
            status_code=400,
        )
    except Exception:  # noqa: BLE001 - isolate bounded source/provider failures
        status = "unavailable"
        return JSONResponse(
            envelope(state="unavailable", error="Live operations source unavailable"),
            status_code=503,
        )
    finally:
        from market_explorer.metrics import record_gateway

        record_gateway(operation, status, time.monotonic() - started)
    return result
