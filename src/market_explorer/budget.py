"""Application-owned shared limits. Child scopes share counters, never permissions."""

import asyncio
import json
import math
import threading
import time
import uuid
from dataclasses import dataclass


class BudgetExceeded(ValueError):
    pass


@dataclass(frozen=True)
class Limits:
    model_requests: int = 7
    tool_calls: int = 6
    retries: int = 0
    concurrency: int = 1
    deadline: float = 30
    call_timeout: float = 8
    context_bytes: int = 128000
    result_bytes: int = 128000
    output_bytes: int = 256000
    generated_tokens: int = 600

    def __post_init__(self):
        for key, value in vars(self).items():
            if key not in {"deadline", "call_timeout"} and type(value) is not int:
                raise ValueError("Count, size and token limits must be integers")
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or value < 0
                or (value == 0 and key not in {"retries", "model_requests", "tool_calls"})
            ):
                raise ValueError("Limits must be finite and nonnegative, deadlines/sizes positive")


class ExecutionBudget:
    def __init__(self, limits=None, scope=None, *, _parent=None):
        self.limits = limits or Limits()
        self.scope = scope or {}
        self.run_id = str(uuid.uuid4())
        self.parent_run_id = _parent.run_id if _parent else None
        if _parent is None:
            self._root = self
            self._counts = {"model": 0, "tool": 0, "retry": 0}
            self._lock = threading.Lock()
            self._active = 0
            self._expires = time.monotonic() + self.limits.deadline
        else:
            self._root = _parent._root

    def assert_scope(self, context):
        if not isinstance(context, dict):
            raise TypeError("Scope context must be an object")
        for key, allowed in self.scope.items():
            if key in context and type(context[key]) is not type(allowed):
                raise ValueError("Scope context type mismatch")
            if (
                key in context
                and context[key] != allowed
                and not (
                    isinstance(context[key], list)
                    and isinstance(allowed, list)
                    and set(context[key]) <= set(allowed)
                )
            ):
                raise ValueError("Context expands child scope")

    def child(self, scope):
        for key, value in scope.items():
            if key not in self.scope or (
                value != self.scope[key]
                and not (
                    isinstance(value, list)
                    and isinstance(self.scope[key], list)
                    and set(value) <= set(self.scope[key])
                )
            ):
                raise ValueError("Child scope expands parent permission")
        return ExecutionBudget(self.limits, {**self.scope, **scope}, _parent=self)

    def check_size(self, value, maximum):
        if (
            len(
                json.dumps(
                    value.model_dump(mode="json") if hasattr(value, "model_dump") else value,
                    allow_nan=False,
                ).encode()
            )
            > maximum
        ):
            raise BudgetExceeded("Content size budget exceeded")

    async def call(self, kind, factory, context=None):
        root = self._root
        if context is not None:
            self.assert_scope(
                context.get("context", context) if isinstance(context, dict) else context
            )
            self.check_size(context, self.limits.context_bytes)
        caps = {
            "model": self.limits.model_requests,
            "tool": self.limits.tool_calls,
            "retry": self.limits.retries,
        }
        with root._lock:
            if kind not in caps or root._counts[kind] >= caps[kind]:
                raise BudgetExceeded(f"{kind} budget exhausted")
            remaining = root._expires - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Overall deadline exhausted")
            if root._active >= self.limits.concurrency:
                raise BudgetExceeded("Concurrent activity budget exhausted")
            root._counts[kind] += 1
            root._active += 1
        try:
            result = await asyncio.wait_for(factory(), min(remaining, self.limits.call_timeout))
            self.check_size(result, self.limits.result_bytes)
            return result
        finally:
            with root._lock:
                root._active -= 1

    def remaining_seconds(self) -> float:
        """Orchestrators share the deadline without reserving a model/tool slot.

        For example, a trial with two real tool calls charges two calls, not
        three merely because an outer coroutine awaits the whole trial.
        """
        return max(0.0, self._root._expires - time.monotonic())

    def snapshot(self):
        with self._root._lock:
            return {
                **self._root._counts,
                "active": self._root._active,
                "retries_configured": self.limits.retries,
            }
