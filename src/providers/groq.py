"""One non-streaming Groq request and strict response validation."""

import asyncio
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from providers.types import MeasuredResponse
from utils.errors import AgentError

URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-20b"


class Message(BaseModel):
    model_config = ConfigDict(strict=True)
    role: Literal["assistant"]
    content: str
    tool_calls: list[object] | None = None
    executed_tools: list[object] | None = None
    refusal: str | None = None


class Choice(BaseModel):
    model_config = ConfigDict(strict=True)
    index: Literal[0]
    message: Message
    finish_reason: Literal["stop"]
    tool_calls: list[object] | None = None
    executed_tools: list[object] | None = None


class Completion(BaseModel):
    model_config = ConfigDict(strict=True)
    kind: Literal["chat.completion"] = Field(alias="object")
    choices: list[Choice]
    usage: dict[str, object] | None = None
    tool_calls: list[object] | None = None
    executed_tools: list[object] | None = None


def _count(value: object) -> int | None:
    return value if type(value) is int and value >= 0 else None


def _usage(raw: dict[str, object] | None) -> dict[str, object] | None:
    if raw is None:
        return None
    prompt_detail = raw.get("prompt_tokens_details")
    output_detail = raw.get("completion_tokens_details")
    counts = {
        "inputTokens": _count(raw.get("prompt_tokens")),
        "outputTokens": _count(raw.get("completion_tokens")),
        "totalTokens": _count(raw.get("total_tokens")),
        "cachedInputTokens": _count(prompt_detail.get("cached_tokens"))
        if isinstance(prompt_detail, dict)
        else None,
        "reasoningTokens": _count(output_detail.get("reasoning_tokens"))
        if isinstance(output_detail, dict)
        else None,
    }
    return {
        **counts,
        **{
            f"{name}Source": "groq.usage" if value is not None else None
            for name, value in counts.items()
        },
    }


async def _request(
    message: str, key: str, transport: httpx.AsyncBaseTransport | None
) -> httpx.Response:
    async with httpx.AsyncClient(
        transport=transport, follow_redirects=False, timeout=None, trust_env=False
    ) as client:
        return await client.post(
            URL,
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL,
                "messages": [{"role": "user", "content": message}],
                "reasoning_effort": "low",
                "max_completion_tokens": 1024,
                "n": 1,
                "stream": False,
            },
        )


async def invoke_groq(
    message: str,
    key: str,
    timeout_seconds: int,
    transport: httpx.AsyncBaseTransport | None = None,
) -> MeasuredResponse:
    try:
        response = await asyncio.wait_for(
            _request(message, key, transport), timeout=timeout_seconds
        )
    except (TimeoutError, httpx.TimeoutException):
        raise AgentError("Timeout") from None
    except httpx.RequestError:
        raise AgentError("ProviderFailed") from None
    if response.status_code == 429:
        raise AgentError("RateLimited")
    if not 200 <= response.status_code < 300:
        raise AgentError("ProviderFailed")
    try:
        completion = Completion.model_validate_json(response.content)
        if len(completion.choices) != 1:
            raise ValueError("Invalid choice count")
        choice = completion.choices[0]
        answer = choice.message
        if (
            not answer.content.strip()
            or answer.tool_calls
            or answer.executed_tools
            or answer.refusal
            or choice.tool_calls
            or choice.executed_tools
            or completion.tool_calls
            or completion.executed_tools
        ):
            raise ValueError("Invalid message")
    except (ValidationError, ValueError):
        raise AgentError("InvalidResponse") from None
    return {
        "response": answer.content,
        "usage": _usage(completion.usage),
        "model": MODEL,
        "provider_version": None,
    }
