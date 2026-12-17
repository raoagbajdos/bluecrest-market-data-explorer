"""Supported OpenAI SDK adapter. No hosted trace exporter is configured."""

import inspect
import json
import os
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict, StrictBool


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: str
    arguments: dict


class Final(BaseModel):
    model_config = ConfigDict(extra="forbid")
    final: StrictBool


class UsageSink(Protocol):
    """Shared accounting needs counters, not inheritance from an agent adapter."""

    _reported: int
    _calls: int
    _incomplete_usage: bool
    usage: dict[str, Any]


def record_usage(sink: UsageSink, usage: Any, *, completed: bool = True) -> None:
    valid = usage is not None and all(
        isinstance(value, int) and not isinstance(value, bool) and value >= 0
        for value in (
            getattr(usage, "prompt_tokens", None),
            getattr(usage, "completion_tokens", None),
        )
    )
    if not valid or not completed:
        sink._incomplete_usage = True
    if valid:
        sink._reported += 1
        sink.usage = {
            "state": (
                "complete"
                if not sink._incomplete_usage and sink._reported == sink._calls
                else "partial"
            ),
            "input_tokens": (sink.usage["input_tokens"] or 0) + usage.prompt_tokens,
            "output_tokens": (sink.usage["output_tokens"] or 0) + usage.completion_tokens,
            "cost": None,
        }
    elif sink._reported:
        sink.usage["state"] = "partial"


class SDKProvider:
    def __init__(
        self, instructions, client=None, *, stream=False, progress=None, role="operations"
    ):
        self.role = role
        self.resolved_model = None
        from openai import AsyncOpenAI

        self.model = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
        if not self.model.strip() or len(self.model) > 200:
            raise ValueError("OPENAI_MODEL must be a nonempty identifier up to 200 characters")
        self.client = (
            client.with_options(timeout=8, max_retries=0)
            if client is not None
            else AsyncOpenAI(timeout=8, max_retries=0)
        )
        self.stream = stream
        self.progress = progress
        self.instructions = instructions
        self.usage: dict[str, Any] = {
            "state": "unavailable",
            "input_tokens": None,
            "output_tokens": None,
            "cost": None,
        }
        self.max_output_tokens = 600
        self._reported = 0
        self._calls = 0
        self._incomplete_usage = False

    async def propose(self, question, context, evidence):
        from market_explorer.data_release import release_model_input

        # No observed prose is put into an SDK message before this local policy.
        # A policy rejection occurs before dispatch and never echoes the input.
        release = getattr(self, "release", None)
        if release is not None:
            release.validate_provider(self)
        released = release_model_input(question, context, evidence, role=self.role)
        self._calls += 1
        if self._reported:
            self.usage["state"] = "partial"
        arguments = {
            "model": self.model,
            "max_completion_tokens": self.max_output_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": self.instructions},
                {
                    "role": "user",
                    "content": json.dumps(released),
                },
            ],
        }
        await self._progress("model_started")
        if self.stream:
            response = await self.client.chat.completions.create(
                **arguments, stream=True, stream_options={"include_usage": True}
            )
            content = ""
            usage = None
            completed = False
            try:
                async for chunk in response:
                    if chunk.usage is not None:
                        usage = chunk.usage
                    if chunk.choices:
                        content += chunk.choices[0].delta.content or ""
                    if len(content.encode()) > 8000:
                        raise ValueError("Provider output too large")
                completed = True
            finally:
                # Usage already received remains evidence even if later chunks fail.
                try:
                    self._record_usage(usage, completed=completed)
                finally:
                    await response.close()
        else:
            response = await self.client.chat.completions.create(**arguments)
            self._record_usage(response.usage)
            # A provider can resolve a dated model in the approved family. An
            # unrelated/opaque identifier remains unavailable in public traces.
            from market_explorer.agent_release import safe_resolved_model

            self.resolved_model = safe_resolved_model(self.model, getattr(response, "model", None))
            content = response.choices[0].message.content or ""
        await self._progress("model_response_completed")
        if len(content.encode()) > 8000:
            raise ValueError("Provider output too large")
        raw = json.loads(content)
        if raw == {"final": True}:
            return Final.model_validate(raw).model_dump()
        return Proposal.model_validate(raw).model_dump()

    def _record_usage(self, usage, *, completed=True):
        record_usage(self, usage, completed=completed)

    async def _progress(self, event):
        # No raw token chunks, prompt, evidence, question or provider payload escape.
        if self.progress is not None:
            result = self.progress({"event": event, "model_request": self._calls})
            if inspect.isawaitable(result):
                await result


class ScriptedSteps:
    """Normalized test provider consumed by the production loop, not a second runner."""

    mode = "Scripted test — no LLM used."

    def __init__(self, steps):
        self.steps = list(steps)
        self.index = 0

    async def propose(self, question, context, evidence):
        if self.index >= len(self.steps):
            raise AssertionError("Unexpected extra model request")
        step = self.steps[self.index]
        self.index += 1
        return step

    def assert_consumed(self):
        assert self.index == len(self.steps), "Unconsumed scripted model steps"
