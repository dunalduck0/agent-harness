"""Provider result contracts."""

from typing import Literal, TypedDict

Provider = Literal["Fake", "Copilot", "Groq"]


class MeasuredResponse(TypedDict):
    response: str
    usage: dict[str, object] | None
    model: str
    provider_version: str | None
