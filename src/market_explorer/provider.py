"""Supported OpenAI SDK adapter. No hosted trace exporter is configured."""

import json
import os

from pydantic import BaseModel, ConfigDict, StrictBool


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tool: str
    arguments: dict


class Final(BaseModel):
    model_config = ConfigDict(extra="forbid")
    final: StrictBool


class SDKProvider:
    def __init__(self, instructions, client=None):
        from openai import AsyncOpenAI

        self.client = (
            client.with_options(timeout=8, max_retries=0)
            if client is not None
            else AsyncOpenAI(timeout=8, max_retries=0)
        )
        self.instructions = instructions
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")
        self.usage = {
            "state": "unavailable",
            "input_tokens": None,
            "output_tokens": None,
            "cost": None,
        }
        self.max_output_tokens = 600
        self._reported = 0
        self._calls = 0

    async def propose(self, question, context, evidence):
        self._calls += 1
        if self._reported:
            self.usage["state"] = "partial"
        response = await self.client.chat.completions.create(
            model=self.model,
            max_completion_tokens=self.max_output_tokens,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": self.instructions},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "question": question,
                            "approved_context": context,
                            "tool_results": evidence,
                        }
                    ),
                },
            ],
        )
        if response.usage is not None:
            self._reported += 1
            self.usage = {
                "state": "complete" if self._reported == self._calls else "partial",
                "input_tokens": (self.usage["input_tokens"] or 0) + response.usage.prompt_tokens,
                "output_tokens": (self.usage["output_tokens"] or 0)
                + response.usage.completion_tokens,
                "cost": None,
            }
        elif self._reported:
            self.usage["state"] = "partial"
        content = response.choices[0].message.content or ""
        if len(content.encode()) > 8000:
            raise ValueError("Provider output too large")
        raw = json.loads(content)
        if raw == {"final": True}:
            return Final.model_validate(raw).model_dump()
        return Proposal.model_validate(raw).model_dump()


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
