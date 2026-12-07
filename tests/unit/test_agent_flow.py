import pytest

from agent.service.flow import invoke_agent
from providers.dispatch import ask_llm_once, invoke_provider_measured
from utils.errors import AgentError


def test_one_provider_call() -> None:
    calls = []

    def ask(message: str) -> str:
        calls.append(message)
        return "answer"

    assert invoke_agent("hello", ask) == "answer"
    assert calls == ["hello"]


@pytest.mark.parametrize(
    ("message", "reason"),
    [
        (" ", "Message must not be empty."),
        ("x" * 8193, "Message exceeds 8192 UTF-16 code units."),
        ("\U0001f600" * 4097, "Message exceeds 8192 UTF-16 code units."),
    ],
    ids=["empty", "over-limit", "supplementary-over-limit"],
)
def test_invalid_message(message: str, reason: str) -> None:
    with pytest.raises(AgentError, match=reason):
        invoke_agent(message, lambda _: pytest.fail("provider called"))


def test_utf16_supplementary_character_boundary() -> None:
    assert invoke_agent("\U0001f600" * 4096, lambda _: "ok") == "ok"


def test_fake_and_unverified_isolation_fails_closed() -> None:
    assert ask_llm_once("hello", "Fake") == "hello"
    assert invoke_provider_measured("hello", "Fake")["usage"] is None
    with pytest.raises(AgentError, match="IsolationUnverified"):
        ask_llm_once("hello", "Copilot")


def test_fake_never_uses_network(monkeypatch: pytest.MonkeyPatch) -> None:
    import httpx

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("Fake provider tried to use HTTP")

    monkeypatch.setattr(httpx.AsyncClient, "post", forbidden)
    assert ask_llm_once("hello", "Fake") == "hello"
