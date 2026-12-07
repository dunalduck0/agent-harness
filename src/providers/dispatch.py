"""Explicit provider selection; no retry or fallback."""

import asyncio

from providers.credentials import load_key
from providers.groq import invoke_groq
from providers.types import MeasuredResponse, Provider
from utils.errors import AgentError


def invoke_provider_measured(
    message: str, provider: Provider, timeout_seconds: int = 120
) -> MeasuredResponse:
    if provider == "Fake":
        return {
            "response": message,
            "usage": None,
            "model": "Fake",
            "provider_version": None,
        }
    if provider == "Copilot":
        raise AgentError("IsolationUnverified")
    if provider == "Groq":
        return asyncio.run(invoke_groq(message, load_key(), timeout_seconds))
    raise AgentError("ProviderUnavailable")


def ask_llm_once(message: str, provider: Provider, timeout_seconds: int = 120) -> str:
    return invoke_provider_measured(message, provider, timeout_seconds)["response"]
