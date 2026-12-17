# Plan: Bootstrap a naive single-message agent

Owner: @meiyang_microsoft  
Last verified: 2026-12-04  
Status: active  
Created: 2026-12-04  
Spec: [naive agent](../../product-specs/naive-agent.md)

## Context for implementers

- Read [AGENTS.md](../../../AGENTS.md), [architecture](../../../ARCHITECTURE.md), [core beliefs](../../design-docs/core-beliefs.md), [security](../../SECURITY.md), and the spec. Follow `implement-plan`; log blockers rather than inventing guarantees.
- Planning branch: `meiyang-microsoft-install-planning-skill`. Keep these planning documents and subsequent work for this plan on branches; do not require a merge to `main` before implementation.
- Base branch: `plan/bootstrap-naive-agent`, created from the committed planning branch above, not from `main`. Use a separate task-specific branch or app-managed worktree with any name; before editing, verify it is isolated for the task and based on the current integration branch. Record the actual branch name in the claim; do not rename app-managed branches. Respect dependency `DONE` entries and merge reviewed tasks to the base branch. The base branch is the integration branch for this plan.
- An agent may merge the completed base branch into `main` only after explicit human approval of the specific reviewed changes and required repository checks and reviews pass. The human approves; the agent performs the approved merge subject to repository permissions and branch protection. Approval of this policy is not approval of any particular merge.
- Review: self-review plus an independent reviewer with the task card, diff, and core beliefs when available.
- Gate: `pwsh -NoProfile -File scripts/run.ps1 check`. Known-red: none measured; the command does not exist until T-01. Skip commands before their creating task.
- Developer tooling setup: `pwsh -NoProfile -File scripts/run.ps1 setup`. After T-07, the human saves the Groq key once by running `.\setup.ps1` in PowerShell 7 at the repository root; enter it only at the masked prompt, never in chat or command arguments. Offline fake-provider run: `pwsh -NoProfile -File scripts/run.ps1 dev -Message 'Hello' -Provider Fake`. Live providers require credentials and explicit account authorization; Groq is selected with `-Provider Groq`. The process is one-shot; `stop` only removes explicitly owned stale run directories, not arbitrary temp files or the saved key.
- After T-09, the human runs `.\compare.ps1` in PowerShell 7 at the repo root and confirms the displayed live-call warning. This is a separate benchmark, not an agent loop.
- Evidence: `docs/evidence/bootstrap-naive-agent/T-0X/`, committed only after removing prompt text, responses, secrets, and raw CLI event records. No existing product pattern files; follow the contracts below.
- Do not deploy, modify real data, create a pull request, or merge to `main` without explicit human authorization.

## Stack

| Concern | Choice and version | Configuration |
|---|---|---|
| Language / runtime | Python 3.12.10; PowerShell >=7.6.10,<7.7 as the user shell | `.python-version`; application, checks and tooling in Python; PowerShell scripts are thin launchers only |
| Package manager | uv 0.6.8 | `pyproject.toml` and committed `uv.lock`; `uv sync --locked --all-groups --no-python-downloads` creates the worktree-local `.venv` |
| Formatter / linter | Ruff 0.11.13 | `pyproject.toml`; check-only formatting and lint |
| Type checking / boundary parsing | mypy 1.15.0; Pydantic 2.11.7 | Strict mypy; explicit schemas at external JSON boundaries |
| Unit / integration | pytest 9.0.3; pytest-cov 6.1.1 | `tests/unit/`, `tests/integration/`; coverage reported, no numeric threshold until code exists |
| HTTPS / Windows credentials | httpx 0.28.1; pywin32 310 | Async HTTP with a total timeout; Windows DPAPI for the current user |
| External adapters | Copilot CLI 1.0.121; Groq HTTPS Chat Completions | `src/providers/`; exact CLI version checked before Copilot use |
| Models | Copilot: `mai-code-2-flash`; Groq: `openai/gpt-oss-20b`; both `low` reasoning | Fixed provider arguments; availability, quota, and price are account-dependent |
| Comparison | Python monotonic clock, provider-reported usage, exact-answer synthetic corpus | `scripts/benchmark/`, `tests/fixtures/benchmarks/` |
| Logging | Python `json` JSON Lines | Per-run data directory; metadata only |
| Architecture checks | Python AST import checks and pytest | `tests/architecture/` |
| CI | GitHub Actions, `windows-latest`, Python 3.12.10, uv 0.6.8, PowerShell 7.6.10 | `.github/workflows/check.yml`; locked dependency installation followed by offline checks |
| Deployment, UI | None | Not applicable |

`uv.lock` locks direct and transitive dependencies; `pyproject.toml` pins the direct dependencies above. Use `hatchling==1.27.0` as the build backend and configure it to package the four `src/` packages. T-01 verifies the exact Python, uv and dependency versions are obtainable, and commits the lockfile. Python 3.12.10 and uv 0.6.8 must already be installed before setup; setup may download locked packages but must not download or change a shared Python installation. Offline checks never resolve or install dependencies. If an exact version is unavailable, log a blocker rather than silently changing it.

The T-01 owner must update the existing `pyproject.toml` pytest pin and `uv.lock` to pytest 9.0.3, retaining pytest-cov 6.1.1, then verify locked setup, coverage-enabled tests and the applicable gate before the T-04 audit is treated as passing. Do not suppress or weaken the audit. PyPI metadata permits this combination on Python 3.12; runtime compatibility must be established by those checks.

## Command targets

The PowerShell `scripts/run.ps1` is a thin launcher: `setup` runs `uv sync --locked --all-groups --no-python-downloads`; other targets invoke `uv run --locked --no-sync --offline python scripts/run.py` with the selected target and translated arguments. Python implements the dispatcher and targets. `check` runs every `*.py` in `scripts/gates/` in name order and fails on any nonzero result. A missing uv, Python, environment, or target is an explicit error; no target silently installs packages. Paths are relative to the repository root.

| Target | Behavior |
|---|---|
| `setup` | Install the locked Python project and development dependencies into `.venv` using uv; never write credentials or modify shared installations. |
| `dev` | Accept `-Message` and `-Provider Fake`, `Copilot`, or `Groq`; default to `Copilot`; invoke the one-shot entry point. |
| `stop` | Remove only directories with the application's ownership marker under this worktree's `.runtime/runs/`; refuse links and unmarked paths. No deletion of a running process's directory. |
| `health` | Check Python and PowerShell versions and selected provider's local prerequisites without sending a prompt. For Groq, check that the selected key source is present and decryptable, not whether the key is valid or the quota permits a request. |
| `build` | Compile Python application modules without writing bytecode into the source tree. |
| `format` | Run `ruff format --check`; do not rewrite. |
| `lint` | Run `ruff check` and custom taste rules. |
| `typecheck` | Run strict `mypy` against the application and tooling. |
| `test` | Run pytest unit and architecture tests with coverage report. |
| `test:integration` | Run fake-process integration tests; no credentials or network. |
| `seed` | Copy committed harmless test fixtures to this worktree's `.runtime/fixtures/`. |
| `logs` | Read metadata-only JSONL; filters `-Since`, `-Level`, `-RequestId`, `-Text`. |
| `docs` | Generate `docs/generated/api.md` from public command signatures. |
| `check` | Run gates for format, lint, typecheck, architecture, docs, unit and fake integration. |

No persistent service, port, UI, deployment, or broad production-quality evaluation exists. `dev` is the isolated run, and its temporary state is unique per invocation. Timing is a timeout, not a performance budget; no metrics backend or workload runner is required. `health`, `logs`, `seed`, and `stop` are local helper commands and must not make model requests.

The comparison is a small, explicitly opted-in evaluation, not a deployment or production-quality benchmark. The root command `.\compare.ps1` is implemented by T-09 and is not part of offline `check`.

## Design

### Contracts

Public Python contracts:

```python
from typing import Callable, Literal, TypedDict

Provider = Literal["Fake", "Copilot", "Groq"]

class MeasuredResponse(TypedDict):
    response: str
    usage: dict[str, object] | None
    model: str
    provider_version: str | None

def invoke_agent(message: str, ask: Callable[[str], str]) -> str: ...
def ask_llm_once(message: str, provider: Provider, timeout_seconds: int = 120) -> str: ...
def invoke_provider_measured(
    message: str, provider: Provider, timeout_seconds: int = 120
) -> MeasuredResponse: ...
```

`invoke_agent` validates the message, invokes the injected callable exactly once with the unmodified message, and returns one string or raises a typed error. The production entry point binds the selected provider to `ask_llm_once`. For Copilot, use `subprocess.Popen` with a list of arguments and `shell=False`, capture stdout and stderr independently, and await process completion; do not place secrets in arguments. A single CLI process or HTTP request is not proof of a single provider-side inference.

`invoke_provider_measured` makes exactly one provider invocation. `ask_llm_once` delegates to it once and returns only `response`; the benchmark uses it directly. Usage is an optional side channel and must not trigger a second request or alter the existing string-return contract.

Errors: `Agent.InvalidMessage` -> exit 2 with the exact spec message; `Agent.ProviderUnavailable`, `Agent.ProviderFailed`, `Agent.RateLimited`, `Agent.Timeout`, `Agent.InvalidResponse`, and `Agent.IsolationUnverified` -> exit 1 with a safe category and no raw provider output. Full response alone goes to stdout; diagnostics go to stderr. Do not retry or fall back.

Boundary parsing: Python validates non-null strings before provider invocation; measure length as UTF-16 code units, not Python code points (`len(message.encode("utf-16-le", errors="surrogatepass")) // 2`). Parse structured CLI and HTTP JSON with Pydantic schemas; require documented fields and reject malformed or ambiguous output. No database or migrations.

### Adapter configuration and feasibility

Observed with the installed Copilot CLI 1.0.121: `--available-tools=` accepted, `mai-code-2-flash --reasoning-effort low` returned a response, and `none` and `minimal` were rejected. A single canary-file probe produced no tool calls and did not reveal the canary. This is a useful probe, not proof of all tools being disabled. `copilot skill list --json` from an isolated home still listed built-in skills; `COPILOT_PLUGIN_DIR_ONLY=true` alone does not disable them.

T-05 completes an offline diagnosis only; it does not authorize or verify a live provider. T-07 must keep Copilot live mode fail-closed. For offline discovery, start from a newly created empty work directory and `COPILOT_HOME` and `COPILOT_CACHE_HOME`; clear inherited `COPILOT_SKILLS_DIRS`, provider overrides and authentication environment variables; set `COPILOT_PLUGIN_DIR_ONLY=true`, `COPILOT_ALLOW_PROCESS_SPAWN=0`, `COPILOT_ALLOW_ALL=false`, and `USE_TGREP=false`. No model prompt, credential use or account action is permitted for T-05. Any future separately approved live verification must be planned with an independently verified OS boundary and account, quota and charge confirmation before attempting it. Its proposed prompt configuration includes `--available-tools=`, `--disable-builtin-mcps`, `--no-custom-instructions`, `--no-ask-user`, `--no-auto-update`, `--no-eager-powershell-resolution`, `--sync-session=off`, `--model mai-code-2-flash`, and `--reasoning-effort low`; these flags are not evidence of isolation.

Discover and disable every built-in skill by name in the isolated offline configuration, then verify the reported disabled state and document discovered MCP servers and sources. Offline discovery is not evidence of the model-visible tool set or live session behavior. Fail closed if policy, an unknown source, discovery failure, unsupported flag, version drift, or an unexpected enabled capability prevents verification. Do not assume disabling dynamic skill retrieval disables skills; do not trust prompt instructions to enforce isolation. There is no documented guarantee here that these controls prevent all local filesystem/network access by the CLI itself or managed hooks.

An application-level call limit can be tested using an injected provider spy. A backend-request count must be established with a documented, complete per-request instrumentation mechanism. JSONL assistant messages, a single turn, premium-request totals, and one outgoing HTTP request do not establish this count. If no such mechanism is found, record AC-9 as blocked and do not claim exact single-inference semantics. If the required no-filesystem/no-search guarantee means OS-level isolation rather than model-tool unavailability, record AC-6 as blocked until an independently enforced environment is specified. Do not replace these requirements with a guess.

### Groq adapter

The user has obtained a Groq key; it has not been shared with the agent. Select this adapter explicitly with `-Provider Groq` through the PowerShell launcher. Never ask the user to paste a key into the conversation.

#### One-time credential setup

After implementation and tooling setup, the user runs `.\setup.ps1` in an interactive PowerShell 7 terminal at the repository root. This is a thin launcher for the Python credential setup; the human enters the key at Python's non-echoing `getpass` prompt. The agent must not prompt for, receive, or type the key. Do not put the key in command arguments, output, logs, or transcript. Python encrypts the UTF-16LE key with Windows DPAPI current-user protection through pywin32 and writes the hexadecimal encrypted blob to `%LOCALAPPDATA%\Groq\api-key.txt`, outside all worktrees. It never writes plaintext to disk or makes a network request. The format is compatible with the prior PowerShell `ConvertFrom-SecureString` suggestion; verify interoperability with synthetic keys in both directions. The encrypted representation remains usable only on the same machine and Windows account.

Do not overwrite an existing file without the explicit `-Replace` switch: report `A Groq key is already configured. Run .\setup.ps1 -Replace to replace it.` and leave it unchanged. With `-Replace`, prompt again; empty input, encryption failure, cancellation, or write failure leaves the existing file intact. Persist a newly encrypted value through a uniquely named encrypted temporary file in the same directory and an atomic replacement or atomic new-file creation; clean up only that temporary file. Refuse reparse-point credential paths and report access errors without revealing the key. A noninteractive invocation fails before reading input with `Setup requires an interactive terminal.` Document the command, `-Replace`, Windows account/machine scope, and recovery after moving accounts or machines in `README.md`.

For each Groq request, first check whether the process environment defines `GROQ_API_KEY`. A nonempty value overrides the saved key; a defined but empty value fails with `Agent.ProviderUnavailable` and does not fall back. If the variable is absent, decode the hex and use pywin32 DPAPI unprotect with the current Windows identity; decode the resulting bytes as UTF-16LE. A missing, corrupt, inaccessible, or undecryptable file fails before any network call with `Agent.ProviderUnavailable: Run .\setup.ps1 in an interactive PowerShell terminal.` No prompting occurs during an agent run. Decrypt only in process memory, never log or print the value, and do not cache it across runs. Python cannot guarantee complete zeroization of immutable strings and byte buffers; keep their lifetime short. A later process can load the file only when it runs as the same Windows account on the same machine; other processes under that account may also decrypt it. `stop` must never delete the key.

Send exactly one `POST` to `https://api.groq.com/openai/v1/chat/completions` using Python `httpx.AsyncClient` with automatic redirects disabled, no retry transport, and an `asyncio.wait_for` total deadline of 120 seconds covering the request and response. Close the client on cancellation. Set `Authorization: Bearer <key>` and `Content-Type: application/json` in memory only. Do not log request/response bodies, authorization headers, exception details, or the key. Send this object as UTF-8 JSON, replacing only the message content with the exact user string:

```json
{
  "model": "openai/gpt-oss-20b",
  "messages": [{ "role": "user", "content": "<user message>" }],
  "reasoning_effort": "low",
  "max_completion_tokens": 1024,
  "n": 1,
  "stream": false
}
```

Omit `tools`, `tool_choice`, `compound_custom`, `documents`, and `search_settings`; Groq documents `tool_choice` as `none` when no tools are supplied. The chosen model supports hosted browser and code tools when requested; do not enable them, MCP connections, or another provider. Parse a successful JSON response and require `object` = `chat.completion`, exactly one choice with `index` 0, `message.role` = `assistant`, a nonempty string `message.content`, no nonempty `tool_calls` or `executed_tools`, and `finish_reason` = `stop`. Any other shape, tool call, refusal, or truncation fails with `Agent.InvalidResponse`. Treat HTTP 429 as `Agent.RateLimited`, other non-success statuses as `Agent.ProviderFailed`, and timeout as `Agent.Timeout`, without exposing raw error bodies.

The client sends no tool definitions and implements no application tools; this does not prove a provider-internal filesystem or network boundary. A mocked transport must verify exactly one outbound request with no redirect or retry. Live checks use a harmless synthetic message only after the user registers and confirms account limits; free-plan availability and billing are not yet verified. See [Groq API reference](../../references/groq-api.md).

### Provider comparison

The human runs `.\compare.ps1` in PowerShell 7 at the repository root. Before making any live request, show the corpus name, models, number of requests, that prompts go to both external providers, that quotas or charges can apply, and a yes/no confirmation defaulting to no. Declining or a noninteractive invocation sends no requests. The command accepts optional `-Repeats` from 1 to 3, default 1; each repeat contains all 12 cases for both providers, so the default makes at most 24 independent requests and the maximum makes 72. No silent retries, provider fallback, or fake results in a live report. Perform the same safety and credential preflight used by each provider before the first live request; if Copilot's isolation is unverified, report the blocker and send nothing.

Create `tests/fixtures/benchmarks/coding-basics.json` with these original, non-sensitive cases. Each of the following ten exact-answer prompts starts with `Reply with only the answer, without explanation. ` followed by the text in the table. Send the identical user message string to each provider with a fresh session per case; provider-added context may differ. Match the response after trimming surrounding whitespace, using ordinal case-insensitive comparison; all extra explanation is incorrect. A valid but wrong or malformed answer counts as incorrect. A provider/transport failure counts as failed, not wrong; never execute generated code.

| ID | Prompt suffix | Exact answer |
|---|---|---|
| C01 | `In Python, what is sum(range(4))?` | `6` |
| C02 | `In Python, what is len(set([1,1,2]))?` | `2` |
| C03 | `In JavaScript, what is Math.floor(7/2)?` | `3` |
| C04 | `In PowerShell, what is @(2,4,6).Count?` | `3` |
| C05 | `In Python, what is 'ab' * 3?` | `ababab` |
| C06 | `In Python, what is 3 in [1,2,3]?` | `True` |
| C07 | `In JavaScript, what is [1,2,3].slice(0,2).length?` | `2` |
| C08 | `In C#, what is the integer value of 7 / 2?` | `3` |
| C09 | `In Python, how many integers are in range(2,5)?` | `3` |
| C10 | `In PowerShell, what is $null -eq $null?` | `True` |

Add two original code-generation cases with the exact prompts and human rubrics below. After both providers complete a case, display their responses only in the terminal as blind labels A and B; keep the label-to-provider mapping in memory until both ratings have been entered. The human rates each `correct`, `incorrect`, or `skip` against the stated rubric. `skip` becomes `unscored`, not a pass. Reveal the provider mapping after both ratings; do not run the generated code or store the responses. Tests inject ratings rather than prompting. Terminal display is separate from the metadata-only report; users should not run this interactive review with terminal transcription enabled.

| ID | Prompt | Human rubric for `correct` |
|---|---|---|
| G01 | `Write a PowerShell function Get-EvenSum with parameter [int[]]$Values that returns the sum of all even integers, or 0 for an empty list. Output only the function.` | Code handles empty input, zero, negative and positive integers; emits only the sum. |
| G02 | `Write a Python function first_duplicate(items) that returns the first integer whose second occurrence appears earliest, or None if no value repeats. Output only the function.` | Code returns 1 for `[2,1,1,2]`, 1 for `[1,1,1]`, and None for `[]` and `[1,2]`. |

Process one request at a time; alternate provider order for consecutive case IDs and reverse it on alternating repeats. Use `time.perf_counter_ns()` from immediately before `invoke_provider_measured` until its response and provider cleanup are complete. This end-to-end wall time includes Copilot process startup and Groq request setup, not only model inference. No warmup calls or hidden extra calls. Each result records provider, model, case ID, repeat, status, correctness and elapsed milliseconds; response text remains only in memory until scored.

For Copilot pass `--usage-output-file` a unique previously nonexistent path inside the owned per-run directory, even with `--silent`. Parse `modelMetrics` usage for each reported model, and `totalNanoAiu`, `aiCreditsStatus`, `totalPremiumRequestCost`, and `totalApiDurationMs` when valid. Sum per-model token counts only when each reported model supplies valid numeric fields; do not add `agentMetrics` or `tokenDetails` again. Report model breakdown and mark any unknown or incomplete field as unavailable, not zero. Delete the temporary usage file with the run directory. The observed 1.0.121 fields are documented in [Copilot CLI usage](../../references/copilot-usage.md), not assumed guaranteed.

For Groq read the same response's `usage.prompt_tokens`, `usage.completion_tokens` and `usage.total_tokens`, with optional cache/reasoning details only when explicitly present and valid. For both providers record `{inputTokens, outputTokens, cachedInputTokens, reasoningTokens}` as nonnegative integers or null, each with its source; cached input and reasoning are subsets where reported, not extra tokens to add to totals. Record Copilot credits and premium requests separately from Groq token usage; never equate them to dollars or claim both providers are free. Tokenizers, hidden system prompts, caching, network paths, output limits, and billing rules differ, so identical prompts do not mean identical model input or strictly comparable token units. Groq's planned cap is 1,024 completion tokens; Copilot has no equivalent cap specified. Both providers use `low` reasoning, but the implementations and effect are not equivalent.

On provider failure or timeout, record a sanitized failed case, stop scheduling further requests for both providers, mark remaining cases `not_attempted`, and exit nonzero after writing the partial report. If the first response to a generation case succeeded but the second failed, mark the first `unscored` and discard its text without starting blind review. Missing usage alone does not invalidate a valid answer: show null and coverage. Do not retry or hide failures. If writing the report fails, report the error and exit nonzero.

Store one metadata-only JSON report under `.runtime/benchmarks/<run-id>/report.json` and print a concise two-provider table plus the report path. The report has `schemaVersion: 1`, `runId`, UTC `startedAt`, `status: complete|partial`, `repeats`, corpus ID and version, CLI version, model names, `samples`, and `summaries`. Status is `complete` only when every requested case is scored; failures, unattempted cases or skipped human ratings make it `partial`. Each sample has `provider`, `model`, `caseId`, `repeat`, `scoreSource: exact|human`, `status: correct|incorrect|unscored|failed|not_attempted`, `elapsedMs` (null if unattempted), token fields and sources (nullable), optional Copilot billing fields and their completeness status, and a safe `errorCategory` (null on success); never store prompts, responses, raw usage, keys or provider error text. Summaries per provider separately report exact-answer and human-review counts `correct`, `incorrect`, `unscored`, `failed`, `notAttempted`, `requested`; `accuracyScored` = correct / (correct + incorrect), null when denominator is zero; and `correctFractionRequested` = correct / requested. Successful samples include `correct`, `incorrect`, and `unscored`. Percentiles use successful elapsed samples sorted ascending, with p50 and p95 at index `ceil(p*n)-1`, null when there are no successes. Effective output tokens per second is summed available output tokens divided by the summed elapsed seconds of those same successful samples; null when none are available or elapsed is zero. Report token sum and field coverage as `observedSamples/eligibleSamples` for each metric; show a partial sum as partial, never as the complete total. Include a plain-language limitation that the corpus is tiny, generation scores are human judgments, and token and speed comparisons reflect different providers, wrappers and tokenizers.

## Harness and waves

| Wave | Tasks | Dependency |
|---|---|---|
| 0a | T-01 scaffold and pinned tools | none |
| 0b | T-02 checks; T-03 isolated runtime helpers; T-04 CI and references | T-01 |
| 0c | T-05 offline feasibility diagnosis; T-06 doc lint | T-02, T-03, T-04 |
| 1 | T-07 contracts, agent and adapter | T-05, T-06 |
| 2 | T-09 head-to-head comparison | T-07 |
| 3 | T-08 integration and verification | T-09 |

Each wave starts after the preceding wave's tasks are merged to the base branch. No parallel task owns the same file. All gates present after a task must pass; T-01 provides initial gates that validate the scaffold, then later tasks add gates as capabilities exist.

## Tasks

### T-01: Scaffold Python tooling
- **Type:** harness. **Wave:** 0a. **Depends on:** none.
- **Goal:** Create the project scaffold, pinned tooling, and command dispatcher.
- **Owns:** `setup.ps1`, `compare.ps1`, `scripts/run.ps1`, `scripts/run.py`, `scripts/targets/`, `scripts/gates/`, `pyproject.toml`, `uv.lock`, `.python-version`, `.editorconfig`, `.gitignore`, `README.md`, `src/` directory skeleton, `tests/scaffold/`.
- **Contracts:** command targets above; unavailable commands return a nonzero diagnostic rather than a success-shaped placeholder.
- **Dispatch:** T-01 implements `setup`, `build`, `format`, `lint`, `typecheck`, `test`, `test:integration`, and `check` for the scaffold. The PowerShell launcher translates `-Message` and `-Provider` to Python `--message` and `--provider`, invokes uv with an argument array, and propagates the exit code. The other targets delegate to `scripts/helpers/<target>.py` and fail clearly if absent; `docs` delegates to `scripts/checks/docs_generate.py` owned by T-04. The `dev` helper delegates to the planned Python application entry point. The root `setup.ps1` translates `-Replace` to `--replace` and launches `python -m providers.configure_groq` through `uv run --locked --no-sync --offline`; root `compare.ps1` translates `-Repeats` to `--repeats` and launches `scripts/benchmark/compare.py` in the same way. The uv-installed project uses the `src/` layout with `agent`, `providers`, `utils`, and `app` packages. Each launcher fails clearly until its entry point exists; the launchers need no later edits.
- **Covers:** harness app skeleton, package manager, formatter, linter, type checker, runner, command targets, repo hygiene.
- **Acceptance checks:** `pwsh -NoProfile -File scripts/run.ps1 setup` runs `uv sync --locked --all-groups --no-python-downloads` and installs the locked dependencies; `pwsh -NoProfile -File scripts/run.ps1 check` passes on the scaffold; unknown target returns nonzero. Add pytest tests for dispatch, argument translation, and failure propagation under `tests/scaffold/`. Verify setup succeeds from a fresh clone with uv 0.6.8 and Python 3.12.10; do not silently update the lock during CI or checks.
- **Done when:** every target is declared, unavailable targets fail clearly, baseline gates run, and the task is merged with a `DONE` log entry.
- **Notes:** `README.md` points to `AGENTS.md` and describes the future human-run `.\setup.ps1` and `.\compare.ps1` commands, marking them unavailable until T-07 and T-09 respectively. Do not treat a missing product test as a passing product test.

### T-02: Enforce architecture and taste rules
- **Type:** harness. **Wave:** 0b. **Depends on:** T-01.
- **Goal:** Mechanically enforce rules that are statically checkable.
- **Owns:** `tests/architecture/`, `scripts/checks/architecture.py`, `scripts/checks/taste.py`, `scripts/gates/architecture.py`, `scripts/gates/taste.py`.
- **Contracts:** import edges follow architecture; prohibit literal secrets and `TODO` without `TD-###`; warnings fail; check failures state rule, fix, and documentation path. Rules that cannot be checked reliably are reviewed explicitly, not represented as automated guarantees.
- **Covers:** architecture lint, taste lint, check messages, core beliefs.
- **Acceptance checks:** pytest fixtures under `tests/architecture/fixtures/` contain an illegal edge and untracked TODO; each makes its check fail with the rule, fix, and doc. A valid fixture passes; `pwsh -NoProfile -File scripts/run.ps1 check` passes.
- **Done when:** fixture failures and clean gates are demonstrated and merged with `DONE`.
- **Notes:** follow the dependency direction in architecture; no reformatting unrelated files.

### T-03: Provide local run helpers
- **Type:** harness. **Wave:** 0b. **Depends on:** T-01.
- **Goal:** Provide safe, metadata-only run directories, fixtures, logs and cleanup.
- **Owns:** `scripts/helpers/`, `tests/helpers/`, `tests/fixtures/`.
- **Contracts:** unique `.runtime/runs/<guid>/`; ownership marker; cleanup refuses reparse points, foreign directories, and active runs. JSONL fields: `requestId`, `timestamp`, `level`, `stage`, `outcome`, `durationMs`; never prompt, response, credentials, or reasoning.
- **Covers:** isolated run, seed, logs, agent tooling, AC-7, AC-8.
- **Acceptance checks:** `run_directories_are_unique`, `cleanup_refuses_unmarked_or_linked`, `log_omits_sensitive_content`, and `log_filters` pytest tests pass; the gate passes.
- **Done when:** two parallel fixture runs do not affect each other and cleanup tests pass; merge with `DONE`.
- **Notes:** helpers contain no provider-specific executable logic.

### T-04: Add CI, references and maintenance
- **Type:** harness. **Wave:** 0b. **Depends on:** T-01.
- **Goal:** Make offline verification and dependency references reproducible.
- **Owns:** `.github/workflows/`, `docs/references/`, `scripts/checks/dependency_audit.py`, `scripts/gates/dependency_audit.py`, `scripts/checks/docs_generate.py`, `docs/generated/`.
- **Contracts:** push and pull-request workflow installs uv 0.6.8 and Python 3.12.10, runs `uv sync --locked --all-groups --no-python-downloads`, then runs `check` without network access; audit checks all locked Python package versions against an audited, versioned advisory snapshot in `docs/references/` and fails when the snapshot is missing or malformed. A weekly scheduled workflow refreshes the snapshot and reports refresh failures; the normal gate is offline. Scheduled weekly check fails if quality verification is older than seven days. Documentation generator emits `docs/generated/api.md`; reference files capture Python, uv, exact CLI flags and PowerShell commands needed offline; retain the Groq API and Copilot usage references.
- **Covers:** CI, dependency audit, generated docs, dependency references, maintenance trigger; deployment not applicable.
- **Acceptance checks:** pytest tests in `tests/ci/`, owned by this task, check workflow trigger and stale-date behavior; `docs` generation is deterministic; a fixture with an outdated date fails; gate passes.
- **Done when:** workflows and references exist, reproducible offline checks pass, and merged with `DONE`.
- **Notes:** never put auth tokens in workflow or references. CI uses fake-provider tests; live Copilot is not a CI prerequisite.

### T-05: Establish whether the CLI satisfies the isolation and call-count requirements
- **Type:** diagnosis. **Wave:** 0c. **Depends on:** T-02, T-03, T-04.
- **Goal:** Complete an offline diagnosis of the evidence and gaps for AC-6 and AC-9.
- **Owns:** `tests/feasibility/`, `docs/evidence/bootstrap-naive-agent/T-05/`.
- **Contracts:** run offline skill and MCP discovery using isolated config, disable each discovered built-in skill, and verify and record the reported state and sources. Record the absence of live model-visible inventory and file-read, write, shell, web, skill and MCP canary results; do not run them. Assess documented request-count instrumentation and its completeness; do not equate messages, turns, client-only traces or billing with backend inference counts. Record evidence without secrets or raw event records.
- **Covers:** AC-6, AC-9; no-tools, no-skills, no-MCP, no-online-search requirements.
- **Acceptance checks:** `.venv\Scripts\python.exe -m pytest -q tests\feasibility\test_inventory.py` passes and `pwsh -NoProfile -File scripts/run.ps1 check` passes. The offline fixture `test_unexpected_or_unverified_capability_fails_closed` rejects simulated unexpected enabled skill, MCP or tool; `test_disabled_known_inventory_and_empty_model_tools_fixture` tests a synthetic accepted state only. The fixture is not a production verifier or a live canary. Record exact CLI version, account-independent discovery method, observed state and limits.
- **Done when:** the offline evidence, fixtures and `ROOT CAUSE:` entry are reviewed and integrated; the named checks and gate pass; and a `DONE` entry records the offline diagnosis only. AC-6 and AC-9 remain explicitly blocked and T-07 must keep Copilot live mode fail-closed. No live model call, credential or account action is part of T-05.
- **Notes:** managed hooks and OS-level network/filesystem restrictions remain outside CLI permission flags. No unsupported claim of a security boundary.

### T-06: Add documentation integrity gate
- **Type:** harness. **Wave:** 0c. **Depends on:** T-02, T-03, T-04.
- **Goal:** Ensure the knowledge base stays navigable and current.
- **Owns:** `scripts/checks/docs.py`, `scripts/gates/docs.py`, `tests/docs/`.
- **Contracts:** check relative Markdown links, index completeness, required plan sections, generated docs freshness, `AGENTS.md` at most 120 lines, owner and verification dates in root docs and architecture, and architecture/quality domain consistency. Date older than 90 days fails; future planned paths are recognized as such until their task is complete.
- **Covers:** doc lint and check messages; last Phase 0 implementation task.
- **Acceptance checks:** fixtures for a broken link, missing index entry, stale date and changed generated file each fail with rule, fix and doc; valid fixture and `check` pass.
- **Done when:** gate passes and merged with `DONE`.
- **Notes:** exclude `.github/skills/` source references from the knowledge-base index check.

### T-07: Implement single-message flow
- **Type:** feature. **Wave:** 1. **Depends on:** T-05, T-06.
- **Goal:** Implement contracts and both explicitly selected one-shot providers without an application loop.
- **Owns:** `src/agent/`, `src/providers/`, `src/utils/`, `src/app/`, `tests/unit/`, `tests/integration/`.
- **Contracts:** `invoke_agent`, `ask_llm_once`, and `invoke_provider_measured` as above; Copilot fails closed when T-05's guarantees are unproven. Fake mode never invokes the network. Copilot launches once and cleans up its own run directory; Groq follows the exact request, response, timeout, and authentication contract above. Both collect provider usage from the same invocation, with absent fields null, and neither provider falls back to another.
- **Covers:** AC-1 through AC-8 and AC-10 through AC-17, NF-1 and NF-2; AC-9 only with documented evidence for the selected provider.
- **Acceptance checks:** tests `one_provider_call`, `empty_message`, `message_too_long`, `utf16_supplementary_character_boundary`, `unsupported_model`, `provider_failure`, `malformed_response`, `timeout_kills_child`, `concurrent_runs_isolated`, `metacharacters_are_data`, `no_sensitive_logs`, and `unverified_isolation_fails_closed` pass. Add `groq_one_post_no_tools`, `groq_missing_key_no_post`, `groq_http_401`, `groq_http_429_no_retry`, `groq_redirect_not_followed`, `groq_timeout_no_retry`, `groq_malformed_or_tool_response`, `groq_no_secret_in_errors`, and `groq_no_copilot_process`. Add `configure_key_is_encrypted`, `saved_key_works_in_new_process`, `powershell_python_dpapi_interoperability`, `configure_no_overwrite`, `configure_explicit_replace`, `configure_failed_replace_preserves_key`, `configure_rejects_empty_and_noninteractive`, `configure_rejects_reparse_path`, `unreadable_key_no_post`, `environment_key_precedence`, `empty_environment_key_no_fallback`, and `stop_preserves_saved_key`. Use PowerShell interoperability checks only with a synthetic key and an injected temporary credential path; never read, overwrite, or delete the user's actual stored key in tests. Add `copilot_usage_from_single_invocation`, `groq_usage_from_same_response`, `usage_missing_is_null`, `usage_file_is_unique_and_cleaned`, and `usage_not_double_counted`. Use an injected fake HTTP transport and fake process, not live services. Run `test`, `test:integration`, and `check`.
- **Done when:** fake tests cover all deterministic cases, Groq is selectable, and Copilot is enabled only with verified T-05 evidence; gate passes and task merged with `DONE`.
- **Notes:** completion of T-05's offline diagnosis does not satisfy AC-6 or AC-9. Implement Groq and fake modes while keeping Copilot live mode fail-closed. Record AC-9 as blocked per provider if backend inference count cannot be verified. Enabling live Copilot requires a separately approved plan and verification, not T-05's `DONE` entry.

### T-09: Compare the two providers
- **Type:** feature. **Wave:** 2. **Depends on:** T-07.
- **Goal:** Provide a human-confirmed, reproducible comparison of usage, end-to-end speed, and code-comprehension correctness.
- **Owns:** `scripts/benchmark/`, `tests/benchmark/`, `tests/fixtures/benchmarks/`.
- **Contracts:** implement `.\compare.ps1` via the root wrapper and the Python corpus runner, ordering, opt-in, measurement, scoring, privacy and report schema in Provider comparison above. Use `invoke_provider_measured`, not a second model call. No model-generated code is executed; synthetic corpus text never contains repository code or credentials.
- **Covers:** AC-18 through AC-22; a narrow 12-case evaluation with exact-answer and blinded human-review scoring, not an unrestricted coding benchmark.
- **Acceptance checks:** using mocked providers and an injected clock, tests `compare_requires_confirmation`, `compare_same_cases_alternate_order`, `compare_repeat_limit`, `compare_one_call_per_case`, `compare_corpus_expected_answers`, `compare_correct_incorrect_and_failures`, `compare_blind_human_ratings_and_skip`, `compare_partial_stops_without_retry`, `compare_percentile_nearest_rank`, `compare_missing_usage_coverage`, `compare_no_token_double_count`, `compare_throughput_matching_samples`, and `compare_report_has_no_content_or_secrets` pass. Each exact-match fixture has a known wrong answer that scores incorrect. `check` runs only these offline tests; it must never start live requests.
- **Done when:** one synthetic fake-provider run produces the specified complete report, interrupted and missing-usage cases produce correctly labeled partial data, all gates pass, and the task is merged with `DONE`.
- **Notes:** live user comparison is separately confirmed and may consume quotas or incur charges; do not run it as part of implementation or CI.

### T-08: Integrate and verify
- **Type:** integration. **Wave:** 3. **Depends on:** T-09.
- **Goal:** Verify the whole plan and record the actual outcome.
- **Owns:** `docs/QUALITY_SCORE.md`, `docs/generated/`, this plan and its final location, the spec's plan link and product-spec index row, `docs/evidence/bootstrap-naive-agent/T-08/`.
- **Contracts:** preserve all open blockers; no unapproved publication, pull request, or merge to `main`.
- **Covers:** all ACs and NFs, including explicit blocked states.
- **Acceptance checks:** fresh clone `setup` then `check`; exercise each deterministic AC using fake process and HTTP transport; run two concurrent isolated fake sessions; verify every planned command using mocks for live comparison. Live Groq checks run only after the user confirms account availability and billing and with a harmless synthetic message; live Copilot checks additionally require T-05. Do not run `.\compare.ps1` live without the human's confirmation. Record unsupported guarantees as blocked, not passed.
- **Done when:** all unblocked checks and documentation are complete, results and unresolved blockers are recorded, and the plan is moved to completed only when all acceptance criteria are satisfied. Merge to the base branch with `DONE`.
- **Notes:** a successful fake run is not evidence of live isolation or one backend request.

## Traceability

| Requirement | Tasks | Verification |
|---|---|---|
| AC-1 to AC-5, NF-1, NF-2 | T-07, T-08 | Named unit and fake integration cases |
| AC-6 and AC-9 | T-05, T-07, T-08 | Isolation inventory, canaries, and documented backend-request counter; otherwise blocked |
| AC-7 and AC-8 | T-03, T-07, T-08 | Parallel run and metadata log tests |
| AC-10, AC-11, AC-12 | T-07, T-08 | Fake HTTP handler checks request count, no tools, failures, timeout, redirects and secret handling |
| AC-13, AC-14, AC-15, AC-16, AC-17 | T-07, T-08 | Encrypted setup, new-process retrieval, replacement, failure and precedence tests |
| AC-18, AC-19, AC-20, AC-21, AC-22 | T-07, T-09, T-08 | Fake provider usage and comparison tests; live report requires human confirmation |
| Harness rows | T-01 to T-06, T-09 | Each task's checks; UI and deployment are not applicable; T-09 provides the narrow evaluation harness |

## Human approvals and human-only steps

The planning documents are committed on the planning branch and remain there while implementation proceeds. The implementer creates `plan/bootstrap-naive-agent` from that branch; no merge to `main` is a prerequisite. Task branches merge to the plan's base branch after review. For any eventual merge to `main`, the human must review and explicitly approve the specific changes first; only then may the agent perform that merge. If the reviewed changes materially change, obtain fresh approval. Follow repository permissions and branch protection; report a blocker instead of bypassing them. Do not create a pull request without a separate user request.

| Step | When | Action | Check first | Rollback |
|---|---|---|---|---|
| Configure Groq and check the free plan | After T-07, before a live Groq check | Confirm model access, quota and billing, then run `.\setup.ps1` in an interactive PowerShell terminal at the repo root and enter the key at its masked prompt | Free tier terms and no paid upgrade | Revoke the key and manually remove the specific encrypted credential file |
| Run the live comparison | After T-09 and provider preflight | Run `.\compare.ps1` and confirm the request count and potential charges | Both providers usable, no sensitive prompts, quotas understood | Stop the run; retain or remove only its metadata report |
| Approve final merge to `main` | After all criteria pass | Human reviews and explicitly approves the specific base-branch changes; agent merges them if checks, reviews, and repository permissions allow | Evidence and open blockers; required checks and reviews | Revert merge |

## Risks & rollback

| Risk | Mitigation | Rollback |
|---|---|---|
| CLI loads built-in or policy-managed capabilities | T-05 inventory and fail-closed verification; no sandbox claim | Disable live provider |
| CLI makes multiple backend requests | Instrument and verify, or leave AC-9 blocked | Use fake provider until a direct endpoint exists |
| Model or options change | Pin CLI version; no fallback | Disable live provider and re-plan |
| Groq model not available on the free tier or free quota exhausted | Confirm account limits before live use; report 429 without retry | Disable Groq and use fake mode |
| Comparison appears more definitive than the data | Show sample counts, usage coverage, distinct billing units and corpus limitations | Discard the report |
| Token or prompt exposure | DPAPI-protected key or environment override, metadata-only logs; same-user processes can decrypt | Stop use, rotate exposed credential, and manually remove the encrypted key file |

## Decision log

| Date | Decision | Alternatives | Reason |
|---|---|---|---|
| 2026-12-04 | Python 3.12.10 one-shot CLI, invoked from PowerShell 7.6.10 | PowerShell application | The user clarified PowerShell is the shell and Python is the implementation language. |
| 2026-12-16 | Support PowerShell >=7.6.10,<7.7; keep CI pinned to 7.6.10 | Require exactly 7.6.10 | The user accepts 7.6.10 and later 7.6.x patch versions, including 7.6.11. |
| 2026-12-04 | Manage the Python environment with uv 0.6.8 and a committed lockfile | PowerShell modules or pip-managed environment | The user prefers uv for Python packages. |
| 2026-12-04 | `mai-code-2-flash`, `low` | `gpt-5-mini`, `none`, `minimal` | Local probe: selected pair succeeded; unavailable model and unsupported efforts failed. Cost and account eligibility remain unverified. |
| 2026-12-04 | Feasibility gate before live use | Treat tool-deny flags as a sandbox | CLI controls do not establish OS isolation or a single backend request. |
| 2026-12-07 | Complete T-05 as an offline diagnosis and defer all live Copilot testing | Require live canaries before T-05 completes | The user approved continuing without live testing; AC-6 and AC-9 remain blocked and live Copilot stays fail-closed. |
| 2026-12-04 | Fake-provider tests in CI | Live calls on every CI run | Avoids credentials, network and model charges in normal checks. |
| 2026-12-04 | Add an explicitly selected Groq HTTP adapter, `openai/gpt-oss-20b` at `low` | Replacing Copilot or automatically falling back | The user requested an alternative; this model is documented as fast and low is its lowest supported reasoning effort. Free-tier access is unverified. |
| 2026-12-04 | Add human-run `.\setup.ps1` with Windows DPAPI-encrypted per-user storage | Requiring manual environment setup each session | The user wants a simple command to enter the key once and reuse it across later runs. |
| 2026-12-04 | Add an explicitly confirmed paired benchmark of provider tokens, wall time and exact-answer correctness | Rely on anecdotal speed or compare billed amounts | The user wants a head-to-head comparison; the small synthetic corpus is transparent and safe to score offline. |
| 2026-12-04 | Allow an agent to merge to `main` after explicit human approval | Require the human to perform the merge | The user distinguishes human review and approval from executing the merge. |
| 2026-12-05 | Keep planning and implementation off `main` until the work is ready for an approved final merge | Require planning documents to be merged to `main` before creating the plan base branch | The user wants the planning branch to remain the implementation starting point; explicit human approval is still required before any eventual merge to `main`. |
| 2026-12-05 | Upgrade pytest from 8.3.5 to 9.0.3; retain pytest-cov 6.1.1 | Suppress the advisory or disable dependency auditing | [GHSA-6w46-j5rx-g56g](https://github.com/advisories/GHSA-6w46-j5rx-g56g) affects pytest below 9.0.3 on Unix. PyPI metadata permits Python 3.12 and pytest-cov 6.1.1 with pytest 9.0.3; the owner must verify runtime compatibility. |

## Progress log (append-only)

- 2026-12-04 PLANNER: Local probe with an empty tool allowlist did not expose a canary file. Built-in skills were still listed in isolated skill discovery. No backend-request counting mechanism was verified.
- 2026-12-05 PLANNER: Updated branch flow: create the plan base branch from `meiyang-microsoft-install-planning-skill`; planning and implementation do not need to be merged to `main` first. The agent may merge to `main` only after explicit human approval of the specific changes and required checks and reviews.
- 2026-12-05 T-01 STARTED — meiyang-microsoft-t-01-scaffold-python-tooling
- 2026-12-05 T-01 DONE — gate: pass — tests: 13 scaffold tests; setup, build, format, lint, typecheck, and test targets — evidence: `docs/evidence/bootstrap-naive-agent/T-01/` — notes: integration tests remain unavailable until their helper is implemented.
- 2026-12-05 T-03 STARTED — meiyang-microsoft-local-run-helpers
- 2026-12-05 T-02 STARTED — meiyang-microsoft-sturdy-enigma
- 2026-12-05 T-04 STARTED — meiyang-microsoft-ci-and-references
- 2026-12-05 T-04 DECISION: harness suggestion — enforce offline checks for the entire verification process tree, not just selected executables; enforce via CI.
- 2026-12-05 T-04 DECISION: harness suggestion — audit only registry identities supported by the advisory source; enforce via test.
- 2026-12-05 T-04 BLOCKER: `pwsh -NoProfile -File scripts/run.ps1 setup` → package CDN TLS handshake failure; exact versions were installed from the configured mirror for verification, but normal locked setup remains unverified.
- 2026-12-05 T-04 DECISION: Treat the explicitly approved package feed as a PyPI mirror for name/version advisory checks; this assumes release identity and is not an artifact-provenance guarantee.
- 2026-12-05 T-04 RESOLVED: The approved feed and pytest 9.0.3 lock, shared mypy fix, and feed-configured setup allow the offline gate to pass.
- 2026-12-05 T-04 DONE — gate: pass — tests: 9 CI, 23 architecture, 28 scaffold/helper — evidence: `docs/evidence/bootstrap-naive-agent/T-04/` — notes: no app run command available until T-07; audit uses PyPI identity for the approved feed, and weekly snapshot artifacts require review and commit.
- 2026-12-05 PLANNER: The T-04 audit identified GHSA-6w46-j5rx-g56g in the existing pytest pin; updated the plan to 9.0.3 and retained pytest-cov 6.1.1. T-01 owner must update and verify the manifest and lock. An isolated compatibility probe could not download packages because of a TLS handshake failure; package metadata is not runtime verification.
- 2026-12-05 T-03 BLOCKER: harness gap — no fast feedback: locked tools are absent from this worktree and the uv cache; setup fails fetching wheels with TLS HandshakeFailure. A complete offline wheel cache or working package connection is needed to run the gate.
- 2026-12-05 T-03 BLOCKER: `scripts/run.ps1` needs to accept and translate the planned `-Since`, `-Level`, `-RequestId`, and `-Text` filters and allow provider selection for health; it is outside T-03 ownership.
- 2026-12-05 T-03 BLOCKER: `scripts/gates/test.py` needs to include `tests/helpers/` so the named helper acceptance tests run in the gate; it is outside T-03 ownership.
- 2026-12-05 T-03 BLOCKER: Provider prerequisite checks for default Copilot and Groq health require provider-owned interfaces; those implementations are outside T-03 ownership and unavailable before T-07.
- 2026-12-05 T-03 DECISION: harness suggestion — include each task's owned acceptance tests in the gate; enforce via gate configuration and a dispatch test.
- 2026-12-05 T-01 FOLLOW-UP: Added explicit mypy package bases and the helper import path; mapped `health -Provider` and `logs` filters through the PowerShell launcher; included `tests/helpers/` in the test gate. The full gate and direct helper targets pass.
- 2026-12-05 T-01 DECISION: harness suggestion — keep PowerShell launcher flags and helper CLI contracts covered by dispatch tests, and include each task's helper acceptance tests in the gate.
- 2026-12-05 T-01 BLOCKER: pytest 9.0.3 manifest/lock update remains unverified. The configured HTTPS index passed default certificate validation anonymously, and its advertised pytest hash matched public PyPI metadata; the artifact URL contained a query or returned a redirect, so its bytes were not fetched or checked. Public PyPI artifact TLS and the default offline cache remain unavailable; no credentials or tokens were sent.
- 2026-12-05 T-02 BLOCKER: `scripts/gates/typecheck.py` needs `--explicit-package-bases` for the T-02 checker and gate modules with matching names; the T-01 owner is handling this outside T-02 ownership. The full gate fails until that fix lands.
- 2026-12-05 T-02 DECISION: static checks cannot reliably identify computed or unrecognized credentials, dynamic imports, or non-Python violations; review these explicitly. Harness suggestion — cover common secret names and exact debt-ID syntax with tests.
- 2026-12-05 T-02 DONE — gate: pass — tests: 23 architecture fixtures; direct lint and all repository gates — evidence: `docs/evidence/bootstrap-naive-agent/T-02/checks.md` — notes: static-analysis limitations documented; no app run command applies.
- 2026-12-05 T-04 BLOCKER: integration requires the T-01 pytest 9.0.3 lock update and shared mypy gate fix; the existing lock triggers GHSA-6w46-j5rx-g56g and the existing mypy command rejects duplicate check/gate module names. Normal locked setup also fails on a package CDN TLS handshake; exact locked versions from the configured mirror allowed focused pytest verification.
- 2026-12-05 T-03 DECISION: The helper acceptance tests and existing gate pass separately; their inclusion in the gate was overstated as a T-03 acceptance blocker. The T-01 owner is coordinating launcher and gate updates. Default provider health is later T-07 work, not a named T-03 acceptance check.
- 2026-12-05 T-03 DECISION: Installed the current exact locked versions from the configured package feed to verify the gate; normal locked setup's CDN TLS failure remains unresolved. Merged the current base into the already-published task branch rather than rewriting its history.
- 2026-12-05 T-03 DONE — gate: pass — tests: run_directories_are_unique, cleanup_refuses_unmarked_or_linked, log_omits_sensitive_content, log_filters, five additional helper cases — evidence: `docs/evidence/bootstrap-naive-agent/T-03/` — notes: no app run command available until T-07; launcher filters and provider health remain broader command-contract gaps.

- 2026-12-05 T-01 FOLLOW-UP: Integrated the taste checker into `lint` with a clear missing-checker error and removed the duplicate standalone taste invocation from `check`; direct lint and the full gate pass, including 23 architecture tests, 28 scaffold/helper tests, and mypy over 20 source files.
- 2026-12-05 T-01 BLOCKER: The pytest 9.0.3 lock update remains blocked. The user-provided GitHub wheel is not the failing endpoint and its hash matches PyPI, but public-index resolution failed fetching Ruff 0.11.13 wheel metadata from `files.pythonhosted.org` with TLS `HandshakeFailure`. Offline restoration of the committed pytest 8.3.5 environment also failed because that wheel is absent from cache. Kept `pyproject.toml` and `uv.lock` at the committed 8.3.5 state; no mirror-derived URLs or TLS bypass were retained. An approved source/cache for the remaining locked packages is needed.
- 2026-12-05 T-01 FOLLOW-UP: Updated pytest to 9.0.3; retained pytest-cov 6.1.1 and added Pygments 2.21.0 as the only transitive package change. A no-cache reinstall of all 27 locked packages via the approved feed with normal TLS succeeded; `uv lock --check`, direct lint, and the full gate pass (23 architecture tests, 28 scaffold/helper tests, mypy over 20 files).
- 2026-12-05 T-01 DECISION: The user approved the Microsoft-protected package feed as the permanent registry source in `uv.lock` for all contributors and CI. No credentials are included.
- 2026-12-05 T-01 FOLLOW-UP: The setup target now passes uv's `--default-index` for the approved feed so both locked packages and isolated Hatchling use it without a public fallback; a dispatch test covers the argument. A no-cache reinstall of all 27 packages with normal TLS passed, followed by `scripts/run.ps1 setup`, `uv lock --check`, direct lint, and the full gate (23 architecture tests, 29 scaffold/helper tests, mypy over 20 files). No global configuration or credentials are changed.
- 2026-12-05 T-05 STARTED — meiyang-microsoft-provider-isolation-feasibility
- 2026-12-05 T-06 STARTED — meiyang-microsoft-documentation-integrity
- 2026-12-05 T-05 ROOT CAUSE: CLI 1.0.121 isolated discovery still exposed three built-in skills until individually disabled; disabled configuration and client-side tracing cannot prove OS isolation or complete backend inference counts. Offline discovery found those skills disabled and `computer-use` disabled after configuration; no model-visible inventory or live canary was observed.
- 2026-12-05 T-05 BLOCKER: AC-6 and AC-9 remain unverified. Live canaries require separate account, quota and charge confirmation; OS isolation and a complete backend inference counter need independent evidence. T-07 must keep the live Copilot adapter fail-closed. T-05 has no DONE entry.
- 2026-12-05 T-05 BLOCKER: `scripts/gates/test.py` excludes `tests/feasibility/`; the negative fixtures pass when run directly but are not exercised by `check`. The gate is outside T-05 ownership.
- 2026-12-05 T-06 DECISION: Treat root documentation as `docs/*.md` plus `ARCHITECTURE.md` for ownership and freshness; `AGENTS.md` has its separate size rule. Nested knowledge-base indexes must be linked by their nearest parent index.
- 2026-12-05 T-06 DECISION: harness suggestion — exercise reference links, nested index coverage, and escaped or balanced destinations; enforce via documentation checker fixtures.
- 2026-12-05 T-06 DONE — gate: pass — tests: 20 documentation fixtures and full offline gate — evidence: `docs/evidence/bootstrap-naive-agent/T-06/verification.md` — notes: independent review findings resolved; no app run applies.
- 2026-12-07 PLANNER RESOLVED (T-05, 2026-12-05): User approved offline-only diagnosis; live canaries are deferred and AC-6/AC-9 remain blocked, not resolved. T-07 continues with Copilot fail-closed; redo: none.
- 2026-12-07 T-05 DECISION: Use passing simulated negative fixtures and explicitly report their limits rather than an expected-failure live repro; no model call is authorized. The T-01 owner will include the fixtures in the gate after integration.
- 2026-12-07 T-05 DONE — gate: pass — tests: 7 offline inventory fixtures run directly; full repository gate — evidence: `docs/evidence/bootstrap-naive-agent/T-05/findings.md` — notes: offline diagnosis only; AC-6 and AC-9 remain blocked, live Copilot stays fail-closed, and inclusion of the fixtures in the gate remains a T-01 follow-up.
- 2026-12-07 T-01 FOLLOW-UP: Included the seven offline feasibility inventory fixtures in the test gate. They are simulations, not evidence that AC-6 or AC-9 is satisfied; live Copilot remains fail-closed.
- 2026-12-07 T-07 STARTED — meiyang-microsoft-single-message-agent-flow
- 2026-12-07 T-03 FOLLOW-UP: Added the `test:integration` dispatcher for `tests/integration/`. It fails explicitly when the directory is absent or pytest collects no tests, and propagates pytest's exit status. Four synthetic dispatcher tests and the locked full gate passed; no model request or credential access was made. Independent review completed. T-07 is creating the offline provider health and installed run-state interfaces needed by subsequent helper changes.
- 2026-12-07 T-07 BLOCKER: `check` requires regenerated `docs/generated/api.md` and the T-01 scaffold tests to stop assuming the `dev` entry point is absent; these files are outside T-07 ownership and have been referred to their owners.
- 2026-12-07 T-07 BLOCKER: AC-6 and AC-9 remain unverified; Copilot is fail-closed and no claim is made about Groq backend inference counts. Live validation and credentials are not authorized.
- 2026-12-07 T-07 BLOCKER: Pushing the claim to `plan/bootstrap-naive-agent` as `meiyang_microsoft` returned HTTP 403; integration requires an authorized actor.
- 2026-12-07 T-01 FOLLOW-UP: Isolated the missing-entry-point scaffold tests from the real worktree so they continue to check explicit failure after T-07 adds the `dev` entry point.
- 2026-12-16 T-03 BLOCKER: The full `check` gate stops on stale `docs/generated/api.md` after T-07 added public application signatures; this file is outside T-03 ownership. This host runs PowerShell 7.6.11 rather than the specified 7.6.10, so a real CLI health preflight cannot pass here.
- 2026-12-16 T-03 FOLLOW-UP: Following the user-approved PowerShell >=7.6.10,<7.7 range, health accepts stable 7.6.x patch releases from 10 onward. Six boundary tests passed and the Groq CLI preflight succeeded with a synthetic environment key on PowerShell 7.6.11; no real credentials or network were used.
- 2026-12-16 T-01 FOLLOW-UP: Added T-07 unit tests to the test gate, added a full-check fake integration gate through the T-03 helper (missing or empty test collections remain failures), and documented interactive Groq setup, `-Replace`, DPAPI same-account/machine scope, and recovery in README.
- 2026-12-16 T-07 RESOLVED: T-04 regenerated public API documentation; T-01 integrated scaffold, helper, feasibility, unit and fake integration tests into `check`. The branch-only push succeeded using the user-authorized `@dunalduck0` account; no history was rewritten.
- 2026-12-16 T-03 FOLLOW-UP: Groq health now uses the provider's offline credential preflight, and local helpers share the installed run-state implementation. The stale API documentation and PowerShell version blockers above are resolved by the T-04 documentation refresh and user-approved plan revision. Full `check`, synthetic Groq CLI health, and independent review passed without live requests or real credential access.
- 2026-12-16 T-07 DONE — gate: pass — tests: `test_one_provider_call`, `test_groq_one_post_no_tools`, `test_unverified_isolation_fails_closed`, 98-test unit gate, 3 fake integration tests — evidence: `docs/evidence/bootstrap-naive-agent/T-07/verification.md` — notes: AC-6 and AC-9 remain blocked; Copilot stays fail-closed; Fake CLI returned `Hello`; no live provider call or real credential access.

## Outcome

Not implemented.
