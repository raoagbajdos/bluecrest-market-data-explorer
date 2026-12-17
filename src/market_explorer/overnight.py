"""Single-process scheduled-run guard; no queue, notification or repair authority."""

import asyncio
import fcntl
import json
import time
from pathlib import Path
from typing import Awaitable, Callable

from market_explorer.sre import incident_key


async def run_scheduled(
    run: Callable[[], Awaitable[dict]],
    *,
    directory: Path,
    target_ref: str,
    workload_id: str,
    window: str,
    cooldown_seconds: int = 900,
    timeout_seconds: int = 40,
    retention: int = 24,
) -> dict:
    """Claim before collection; a crash cannot immediately trigger a repair loop.

    Example: target T/workload W/window H maps to one SHA256 key. A second tick
    within cooldown returns suppressed, even if the first collection failed.
    Directory comes from trusted deployment configuration, never a model tool.
    """
    if not 1 <= retention <= 100 or not 1 <= timeout_seconds <= 120 or cooldown_seconds < 60:
        raise ValueError("Invalid scheduling budget")
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    key = incident_key(target_ref, workload_id, window)
    with (directory / "run.lock").open("a+") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return {"status": "suppressed", "reason": "already_running", "notification": "not_sent"}
        ledger = directory / "cooldown.json"
        if ledger.exists() and ledger.stat().st_size > 128000:
            raise ValueError("Cooldown ledger exceeds byte budget")
        rows = json.loads(ledger.read_text()) if ledger.exists() else {}
        if not isinstance(rows, dict) or len(rows) > 128:
            raise ValueError("Invalid cooldown ledger")
        now = time.time()
        rows = {
            k: v
            for k, v in rows.items()
            if isinstance(v, (int, float)) and 0 <= now - v < cooldown_seconds
        }
        if key in rows:
            return {"status": "suppressed", "reason": "cooldown", "notification": "not_sent"}
        if len(rows) >= 128:
            raise ValueError("Cooldown ledger exceeds incident budget")
        rows[key] = now
        ledger.write_text(json.dumps(rows, sort_keys=True))
        ledger.chmod(0o600)
        # The injected callback must be the existing bounded operations loop.
        # Cancellation propagates: it cannot become a successful report.
        report = await asyncio.wait_for(run(), timeout_seconds)
        raw = json.dumps(report, allow_nan=False)
        if len(raw.encode()) > 128000:
            raise ValueError("Scheduled report exceeds byte budget")
        output = directory / f"report-{time.time_ns()}.json"
        output.write_text(raw + "\n")
        output.chmod(0o600)
        for old in sorted(directory.glob("report-*.json"))[:-retention]:
            old.unlink()
        return {
            "status": "recorded",
            "report": output.name,
            "notification": "not_sent",
            "recovery_executed": False,
        }
