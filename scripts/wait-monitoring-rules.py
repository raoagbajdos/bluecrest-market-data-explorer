"""Bound discovery/first-evaluation waits without treating missing rules as healthy."""

import time
from datetime import UTC, datetime
from typing import Callable

EXPECTED = frozenset(
    {
        "ApplicationScrapeUnavailable",
        "DeploymentRolloutStalled",
        "ContainerRepeatedlyRestarting",
        "DeploymentReadinessSustained",
        "GatewayElevatedErrors",
    }
)


def inspect_rules(payload: object, *, now: datetime) -> tuple[list[dict], dict]:
    """Return only fixed reason codes/counts, never source expressions/errors.

    Example: five discovered rules with health=unknown are not a pass. Once each
    has a real recent evaluation, an allowed alert state and health=ok, all five
    become eligible together. A duplicate cannot replace a missing expected rule.
    """
    if not isinstance(payload, dict) or payload.get("status") != "success":
        return [], {"reason": "invalid_payload", "rule_count": 0}
    data = payload.get("data")
    groups = data.get("groups") if isinstance(data, dict) else None
    if not isinstance(groups, list):
        return [], {"reason": "invalid_payload", "rule_count": 0}
    selected = []
    for group in groups:
        if not isinstance(group, dict):
            return [], {"reason": "invalid_payload", "rule_count": 0}
        if group.get("name") == "bluecrest-demo":
            if not isinstance(group.get("rules"), list) or any(
                not isinstance(r, dict) for r in group["rules"]
            ):
                return [], {"reason": "invalid_payload", "rule_count": 0}
            selected.extend(group["rules"])
    names = [r.get("name") for r in selected]
    safe = {
        "rule_count": len(selected),
        "expected_rule_count": len(EXPECTED),
        "missing_rule_count": len(EXPECTED - {n for n in names if isinstance(n, str)}),
        "unexpected_rule_count": sum(not isinstance(n, str) or n not in EXPECTED for n in names),
    }
    if len(selected) != len(EXPECTED) or set(n for n in names if isinstance(n, str)) != EXPECTED:
        return selected, {**safe, "reason": "rule_set_incomplete"}
    if any(
        not isinstance(r.get("health"), str)
        or (r.get("lastError") is not None and not isinstance(r["lastError"], str))
        for r in selected
    ):
        return selected, {**safe, "reason": "invalid_payload"}
    bad_health = sum(r.get("health") != "ok" or bool(r.get("lastError")) for r in selected)
    safe["unhealthy_rule_count"] = bad_health
    safe["unknown_health_count"] = sum(
        r.get("health") is None or r.get("health") == "unknown" for r in selected
    )
    safe["reported_error_count"] = sum(bool(r.get("lastError")) for r in selected)
    if bad_health:
        return selected, {**safe, "reason": "evaluation_unhealthy"}
    if any(r.get("state") not in {"inactive", "pending", "firing"} for r in selected):
        return selected, {**safe, "reason": "evaluation_state_unavailable"}
    try:
        stamps = [
            datetime.fromisoformat(r["lastEvaluation"].replace("Z", "+00:00")) for r in selected
        ]
        if any(t.tzinfo is None or not 0 <= (now - t).total_seconds() <= 120 for t in stamps):
            raise ValueError("Not a current evaluation")
    except (KeyError, TypeError, ValueError, AttributeError):
        return selected, {**safe, "reason": "evaluation_timestamp_unavailable"}
    return selected, {**safe, "reason": "healthy"}


def wait_rules(
    fetch: Callable,
    observe: Callable,
    *,
    timeout: float = 90,
    interval: float = 2,
    clock: Callable = time.monotonic,
    sleep: Callable = time.sleep,
    now: Callable = lambda: datetime.now(UTC),
) -> list[dict]:
    deadline = clock() + timeout
    attempt = 0
    while True:
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("Required rule discovery/evaluation deadline exceeded")
        attempt += 1
        try:
            rows, state = inspect_rules(fetch(min(5, remaining)), now=now())
        except Exception:
            rows, state = [], {"reason": "request_unavailable", "rule_count": 0}
        # Even a healthy response arriving after the shared wait deadline cannot
        # turn an expired acceptance check into success.
        remaining = deadline - clock()
        if remaining <= 0:
            observe({**state, "reason": "deadline_exceeded", "attempt": attempt})
            raise TimeoutError("Required rule discovery/evaluation deadline exceeded")
        observe({**state, "attempt": attempt})
        if state["reason"] == "healthy":
            return rows
        if state["reason"] == "invalid_payload":
            raise ValueError("Invalid rule discovery response")
        sleep(min(interval, remaining))


def inspect_targets(payload: object) -> tuple[list[dict], dict]:
    """Require both application services and every selected target to be healthy.

    A gateway counter increment proves that gateway's scrape only. The independent
    application endpoint may still be starting; its absence/down state cannot be
    substituted with that counter or an empty-list all() result.
    """
    if not isinstance(payload, dict) or payload.get("status") != "success":
        return [], {"reason": "invalid_payload", "target_count": 0}
    data = payload.get("data")
    targets = data.get("activeTargets") if isinstance(data, dict) else None
    if not isinstance(targets, list) or any(not isinstance(t, dict) for t in targets):
        return [], {"reason": "invalid_payload", "target_count": 0}
    if any(not isinstance(t.get("labels"), dict) for t in targets):
        return [], {"reason": "invalid_payload", "target_count": 0}
    selected = [t for t in targets if t["labels"].get("namespace") == "bluecrest"]
    expected = {"market-explorer", "ops-gateway"}
    services = {
        t["labels"].get("service") for t in selected if isinstance(t["labels"].get("service"), str)
    }
    state = {
        "target_count": len(selected),
        "expected_service_count": len(expected),
        "missing_service_count": len(expected - services),
        "extra_service_count": len(services - expected),
    }
    if any(
        not isinstance(t.get("health"), str)
        or (t.get("lastError") is not None and not isinstance(t["lastError"], str))
        for t in selected
    ):
        return selected, {**state, "reason": "invalid_payload"}
    state.update(
        unhealthy_target_count=sum(t.get("health") != "up" for t in selected),
        unknown_health_count=sum(t.get("health") == "unknown" for t in selected),
        reported_error_count=sum(bool(t.get("lastError")) for t in selected),
    )
    if state["missing_service_count"]:
        return selected, {**state, "reason": "target_set_incomplete"}
    if state["unhealthy_target_count"] or state["reported_error_count"]:
        return selected, {**state, "reason": "target_unhealthy"}
    return selected, {**state, "reason": "healthy"}


def wait_targets(
    fetch: Callable,
    observe: Callable,
    *,
    timeout: float = 60,
    interval: float = 2,
    clock: Callable = time.monotonic,
    sleep: Callable = time.sleep,
) -> list[dict]:
    deadline = clock() + timeout
    attempt = 0
    while True:
        remaining = deadline - clock()
        if remaining <= 0:
            raise TimeoutError("Required target discovery/health deadline exceeded")
        attempt += 1
        try:
            rows, state = inspect_targets(fetch(min(5, remaining)))
        except Exception:
            rows, state = [], {"reason": "request_unavailable", "target_count": 0}
        remaining = deadline - clock()
        if remaining <= 0:
            observe({**state, "reason": "deadline_exceeded", "attempt": attempt})
            raise TimeoutError("Required target discovery/health deadline exceeded")
        observe({**state, "attempt": attempt})
        if state["reason"] == "healthy":
            return rows
        if state["reason"] == "invalid_payload":
            raise ValueError("Invalid target discovery response")
        sleep(min(interval, remaining))
