"""Validate a message before a single provider invocation."""

from collections.abc import Callable

from utils.errors import AgentError


def invoke_agent(message: str, ask: Callable[[str], str]) -> str:
    if not isinstance(message, str) or not message.strip():
        raise AgentError("InvalidMessage", "Message must not be empty.")
    if len(message.encode("utf-16-le", errors="surrogatepass")) // 2 > 8192:
        raise AgentError("InvalidMessage", "Message exceeds 8192 UTF-16 code units.")
    result = ask(message)
    if not isinstance(result, str):
        raise AgentError("InvalidResponse")
    return result
