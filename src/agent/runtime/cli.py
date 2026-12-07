"""One-shot command line entry point."""

import argparse
import sys
import time
from collections.abc import Sequence

from agent.service.flow import invoke_agent
from providers.dispatch import ask_llm_once
from providers.types import Provider
from utils.errors import AgentError
from utils.run_state import Run, write_log


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--message", default="")
    parser.add_argument(
        "--provider", choices=("Fake", "Copilot", "Groq"), default="Copilot"
    )
    args = parser.parse_args(argv)
    provider: Provider = args.provider
    try:
        with Run() as directory:
            started = time.monotonic()
            write_log(directory, "info", "run", "started", 0)
            try:
                response = invoke_agent(
                    args.message, lambda message: ask_llm_once(message, provider)
                )
            except AgentError:
                write_log(
                    directory,
                    "error",
                    "run",
                    "failed",
                    (time.monotonic() - started) * 1000,
                )
                raise
            write_log(
                directory,
                "info",
                "run",
                "succeeded",
                (time.monotonic() - started) * 1000,
            )
    except AgentError as error:
        if error.category == "InvalidMessage":
            print(error.message, file=sys.stderr)
            return 2
        print(str(error), file=sys.stderr)
        return 1
    except (OSError, ValueError):
        print("Agent.ProviderFailed", file=sys.stderr)
        return 1
    print(response)
    return 0
