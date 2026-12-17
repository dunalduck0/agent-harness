# Architecture

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

## Overview

The planned Python CLI, invoked from PowerShell, accepts one message and calls `ask_llm_once` once. Thin PowerShell wrappers provide the existing user-facing commands; application and tooling logic live in Python. The service delegates either to a Copilot CLI child process or a Groq HTTPS adapter; no automatic fallback occurs. A one-time interactive setup stores the Groq key encrypted for the current Windows user outside the repository. There is no server, database, conversation history, or agent loop in this repository. Neither provider is an OS sandbox, and one client invocation does not prove a single provider-side inference.

## Planned directory tree

```text
src/
  app/                 # CLI wiring
  agent/
    types/             # validated message and errors
    config/            # bounds and timeout
    repo/              # reserved; no persistence in this plan
    service/           # one invocation
    runtime/           # CLI entry
    ui/                # reserved; no UI
  providers/           # Copilot process or direct Groq HTTPS, with configuration
  utils/               # pure shared helpers
```

## Domains and layers

| Domain | Path | Responsibility | Public interface |
|---|---|---|---|
| Agent | `src/agent/` | Validate and process a single message | `invoke_agent` |

Within the domain, imports follow `types -> config -> repo -> service -> runtime -> ui`; only imports to the left are permitted. `providers` imports only `utils`; only `service`, `runtime`, and `ui` import `providers`. `utils` imports no domain. Cross-domain imports are restricted to `types` and `service`. `app` may import runtime, UI and providers; nothing imports app. Architecture checks are created by T-02.

## Data flow

Message argument -> runtime validation -> `invoke_agent` -> `ask_llm_once` -> selected Copilot subprocess or Groq HTTPS request -> response or explicit error -> stdout or stderr. The Copilot provider owns subprocess cleanup; neither provider persists conversations. A separate opt-in comparison invokes the same providers independently on a synthetic corpus and reports usage, elapsed time, and exact-answer correctness without retaining responses.

## Dependencies

| Dependency | Version | Purpose | Reference |
|---|---|---|---|
| Python | 3.12.10 | Application and tooling runtime | `docs/references/python.md` (T-04) |
| PowerShell | >=7.6.10,<7.7 | Interactive shell and thin command wrappers | `docs/references/powershell-llms.txt` (T-04) |
| Copilot CLI | 1.0.121 | Experimental model adapter | `docs/references/copilot-cli-llms.txt` (T-04) |
| Groq Chat Completions | HTTPS API | Optional direct model adapter | [Groq API reference](docs/references/groq-api.md) |
| pytest / Ruff / mypy | Pinned in plan | Tests, formatting, lint and type checking | `docs/references/python.md` (T-04) |
| httpx / Pydantic / pywin32 | Pinned in plan | HTTPS, boundary validation and Windows DPAPI | `docs/references/python.md` (T-04) |
