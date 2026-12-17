import asyncio
import subprocess
from pathlib import Path

import httpx
import pytest

from providers.dispatch import invoke_provider_measured
from providers.groq import invoke_groq
from utils.errors import AgentError


def response(**overrides: object) -> dict[str, object]:
    value: dict[str, object] = {
        "object": "chat.completion",
        "choices": [
            {
                "index": 0,
                "message": {"role": "assistant", "content": "answer"},
                "finish_reason": "stop",
            }
        ],
    }
    value.update(overrides)
    return value


def test_groq_one_post_no_tools() -> None:
    requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return httpx.Response(200, json=response())

    result = asyncio.run(
        invoke_groq("hello", "synthetic-key", 1, httpx.MockTransport(handler))
    )
    assert result["response"] == "answer"
    assert len(requests) == 1
    assert requests[0].method == "POST"
    assert b'"content":"hello"' in requests[0].content
    assert b'"tools"' not in requests[0].content


@pytest.mark.parametrize(
    ("status", "category"),
    [
        (401, "ProviderFailed"),
        (404, "ProviderFailed"),
        (429, "RateLimited"),
        (302, "ProviderFailed"),
    ],
)
def test_groq_errors_do_not_retry(status: int, category: str) -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            status,
            text="synthetic-key",
            headers={"Location": "https://example.invalid"},
        )

    with pytest.raises(AgentError, match=category) as caught:
        asyncio.run(
            invoke_groq("hello", "synthetic-key", 1, httpx.MockTransport(handler))
        )
    assert "synthetic-key" not in str(caught.value)
    assert len(calls) == 1


def test_groq_malformed_or_tool_response() -> None:
    bad = response(
        choices=[
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "x",
                    "tool_calls": [{"id": "x"}],
                },
                "finish_reason": "stop",
            }
        ]
    )
    with pytest.raises(AgentError, match="InvalidResponse"):
        asyncio.run(
            invoke_groq(
                "hello",
                "synthetic-key",
                1,
                httpx.MockTransport(lambda _: httpx.Response(200, json=bad)),
            )
        )


def test_groq_usage_from_same_response() -> None:
    body = response(
        usage={"prompt_tokens": 2, "completion_tokens": 3, "total_tokens": 5}
    )
    result = asyncio.run(
        invoke_groq(
            "hello",
            "synthetic-key",
            1,
            httpx.MockTransport(lambda _: httpx.Response(200, json=body)),
        )
    )
    assert result["usage"] is not None
    assert result["usage"]["inputTokens"] == 2
    assert result["usage"]["cachedInputTokens"] is None
    assert result["usage"]["inputTokensSource"] == "groq.usage"
    assert result["usage"]["cachedInputTokensSource"] is None


def test_groq_timeout_no_retry() -> None:
    calls = []
    cancelled = []

    async def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        try:
            await asyncio.sleep(10)
        finally:
            cancelled.append(True)
        return httpx.Response(200, json=response())

    with pytest.raises(AgentError, match="Timeout"):
        asyncio.run(
            invoke_groq("hello", "synthetic-key", 1, httpx.MockTransport(handler))
        )
    assert len(calls) == 1
    assert cancelled == [True]


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"object": "chat.completion", "choices": []},
        response(
            choices=[
                {
                    "index": 1,
                    "message": {"role": "assistant", "content": "x"},
                    "finish_reason": "stop",
                }
            ]
        ),
        response(
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "x"},
                    "finish_reason": "length",
                }
            ]
        ),
        response(
            choices=[
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": ""},
                    "finish_reason": "stop",
                }
            ]
        ),
    ],
    ids=["empty", "no-choice", "wrong-index", "truncated", "empty-content"],
)
def test_groq_invalid_response(body: dict[str, object]) -> None:
    with pytest.raises(AgentError, match="InvalidResponse"):
        asyncio.run(
            invoke_groq(
                "hello",
                "synthetic-key",
                1,
                httpx.MockTransport(lambda _: httpx.Response(200, json=body)),
            )
        )


def test_groq_missing_key_no_post(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("HTTP invoked without a key")

    monkeypatch.setattr(httpx.AsyncClient, "post", forbidden)
    with pytest.raises(AgentError, match="ProviderUnavailable"):
        invoke_provider_measured("hello", "Groq")


def test_groq_usage_incomplete_fields_are_null() -> None:
    body = response(usage={"prompt_tokens": True, "completion_tokens": -1})
    result = asyncio.run(
        invoke_groq(
            "hello",
            "synthetic-key",
            1,
            httpx.MockTransport(lambda _: httpx.Response(200, json=body)),
        )
    )
    assert result["usage"] is not None
    assert result["usage"]["inputTokens"] is None
    assert result["usage"]["outputTokens"] is None


def test_groq_usage_not_double_counted() -> None:
    body = response(
        usage={
            "prompt_tokens": 10,
            "completion_tokens": 7,
            "total_tokens": 17,
            "prompt_tokens_details": {"cached_tokens": 4},
            "completion_tokens_details": {"reasoning_tokens": 3},
        }
    )
    result = asyncio.run(
        invoke_groq(
            "hello",
            "synthetic-key",
            1,
            httpx.MockTransport(lambda _: httpx.Response(200, json=body)),
        )
    )
    usage = result["usage"]
    assert usage is not None
    assert usage["totalTokens"] == 17
    assert usage["inputTokens"] == 10
    assert usage["outputTokens"] == 7
    assert usage["cachedInputTokens"] == 4
    assert usage["reasoningTokens"] == 3


def test_groq_network_error_is_sanitized_and_not_retried() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        raise httpx.ConnectError("synthetic-key and message", request=request)

    with pytest.raises(AgentError) as caught:
        asyncio.run(
            invoke_groq("message", "synthetic-key", 1, httpx.MockTransport(handler))
        )
    assert str(caught.value) == "Agent.ProviderFailed"
    assert len(calls) == 1


def test_groq_no_copilot_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-key")

    async def fake_groq(message: str, key: str, timeout: int) -> dict[str, object]:
        assert message == "hello"
        assert key == "synthetic-key"
        return {
            "response": "ok",
            "usage": None,
            "model": "fake",
            "provider_version": None,
        }

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("Copilot process started")

    monkeypatch.setattr("providers.dispatch.invoke_groq", fake_groq)
    monkeypatch.setattr(subprocess, "Popen", forbidden)
    assert invoke_provider_measured("hello", "Groq")["response"] == "ok"
