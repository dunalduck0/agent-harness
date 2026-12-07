"""Sanitized errors shared by the agent and its providers."""


class AgentError(Exception):
    def __init__(self, category: str, message: str = "") -> None:
        self.category = category
        self.message = message
        super().__init__(f"Agent.{category}" + (f": {message}" if message else ""))
