# Naive single-message agent

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

Status: accepted  
Plan: [Bootstrap naive agent](../exec-plans/active/2026-12-04-bootstrap-naive-agent.md)

## Problem

Developers need a small baseline for studying an agent. Support the Copilot CLI as a temporary adapter and a directly selected Groq API alternative, without granting model-visible tools or allowing discovery of skills and MCPs.

## Users

The developer runs the Python application locally on Windows from PowerShell >=7.6.10,<7.7.

## Behaviour

Accept one message, invoke `ask_llm_once` once, return the text, and exit. The caller selects `Copilot` or `Groq` explicitly; `Copilot` remains the default. A one-time interactive setup command saves a Groq key encrypted outside the repository, so later runs by the same Windows account on the same machine can use it without re-entry. Do not retain application-level conversation history or initiate tool calls. No conversation storage, deployment, or automatic fallback is included.

The CLI subprocess necessarily needs network access to the Copilot model service and local access to its executable, authentication, and temporary state. Disabling model tools and discovery is not an OS-level filesystem or network sandbox. A CLI prompt invocation is not evidence that the CLI made exactly one underlying LLM request. Strict isolation and strict single-request semantics must be proven by T-05 before claiming that they are achieved; otherwise report the blocker instead of silently weakening the requirement.

The Groq adapter sends one direct non-streaming HTTPS chat-completion request with one user message and no tools. The application does not load Copilot skills, MCP servers, plugins, or shell tools for this provider. This prevents application-provided tool access, not Groq's internal operations; a single HTTP request is not proof of exactly one server-side inference.

After implementation, the developer can run an explicitly confirmed head-to-head comparison of the two providers with identical, non-sensitive synthetic coding questions. Each benchmark case is an independent single-message request, not a multi-turn agent loop. Report provider-reported token usage, end-to-end speed, and correctness on the corpus; do not treat these figures as directly equivalent model-only measurements or a broad software-development ranking.

## Acceptance criteria

- AC-1: Given one valid message and a successful provider, when the CLI runs, then it prints the response and invokes `ask_llm_once` exactly once.
- AC-2: Given an empty or whitespace-only message, when the CLI runs, then it exits 2 with `Message must not be empty.` and makes no provider call.
- AC-3: Given a message longer than 8,192 UTF-16 code units, when the CLI runs, then it exits 2 with `Message exceeds 8192 UTF-16 code units.` and makes no provider call.
- AC-4: Given missing authentication, an unsupported model or option, an invalid CLI response, or a provider failure, when the CLI runs, then it exits 1 with a non-secret diagnostic and never retries or silently substitutes a model.
- AC-5: Given a hung provider, when 120 seconds elapse, then the adapter cancels the HTTP request or terminates the child process as applicable, cleans up its owned temporary directory, and returns a timeout error.
- AC-6: Given an adversarial prompt requesting a file, command, web search, skill or MCP tool, when the verified restricted CLI adapter runs, then none is available to the model or executed. If that cannot be established, the adapter fails closed and the requirement remains blocked.
- AC-7: Given two independent runs, when they execute concurrently, then each uses a distinct temporary directory and neither removes the other's files.
- AC-8: Given a completed run or an error, when logs are examined, then they contain no message, response, credential, or model reasoning.
- AC-9: Given one successful run, when reliable underlying request instrumentation is available, then exactly one LLM request is observed. If reliable instrumentation is unavailable or shows more than one, do not claim this criterion passed.
- AC-10: Given `-Provider Groq` and a valid key, when a valid message is processed, then exactly one HTTP POST is sent to Groq with one user message and no tools, retries, redirects, or provider fallback.
- AC-11: Given a missing Groq key, rejected credentials, HTTP 429, network failure, malformed JSON, or an unexpected tool call, when Groq is selected, then return an explicit sanitized error and do not retry.
- AC-12: Given Groq is selected, when a response is returned or an error occurs, then neither the key nor the message appears in diagnostics, and no Copilot process or application tool is started.
- AC-13: Given an interactive PowerShell 7 terminal at the repository root, when the user runs `.\setup.ps1` and enters a nonempty key at the masked prompt, then it is stored encrypted for that Windows account on that machine outside the repository, without displaying the key or sending a request.
- AC-14: Given that saved key, when a later process running under the same Windows account and machine selects Groq without an environment override, then it loads the key without prompting again.
- AC-15: Given an existing saved key, when setup runs without `-Replace`, then it refuses to overwrite it; with `-Replace`, it prompts for a new nonempty key and replaces it only after successful encryption and persistence.
- AC-16: Given a missing, unreadable, malformed, or undecryptable saved key and no environment override, when Groq is selected, then no HTTP request is sent and a sanitized error identifies the setup command.
- AC-17: Given a nonempty `GROQ_API_KEY` environment variable, when Groq is selected, then that key takes precedence over the saved key; an explicitly empty variable is an error, not a silent fallback.
- AC-18: Given configured providers and explicit confirmation, when the user runs `.\compare.ps1`, then both providers receive the same synthetic cases, each in a fresh single-message call, and a local comparison report is produced.
- AC-19: Given provider-reported usage, when the comparison finishes, then each provider's input and output tokens, available cache/reasoning details, wall-clock latency and effective output-token rate are reported with explicit missing-data coverage rather than invented zeros.
- AC-20: Given valid responses to the synthetic coding cases, when exact-answer cases are scored and the human reviews generated-code cases, then the report shows separate code-comprehension and human-reviewed code-generation counts per provider and labels both as a small diagnostic, not a general coding-quality score.
- AC-21: Given a provider failure, missing usage, rejected confirmation, or incomplete run, when comparison is attempted, then no provider is silently replaced or retried; the report identifies missing or failed cases and does not present an incomplete comparison as complete.
- AC-22: Given a comparison report, when stored or displayed, then it contains no key, prompt, response, reasoning text, raw provider output or sensitive repository code.

## Non-functional criteria

- NF-1: Input is limited to 8,192 UTF-16 code units, verified by boundary tests.
- NF-2: Provider execution times out at 120 seconds, verified with a fake child or HTTP transport and an injected short timeout.

## Assumptions

- Interface: a one-shot Python CLI invoked from PowerShell; setup alone has an interactive hidden key prompt; there is no chat loop or UI. Thin PowerShell wrappers preserve the short setup and comparison commands.
- Stack: Python 3.12.10, PowerShell >=7.6.10,<7.7, and Copilot CLI 1.0.121; an authorized Copilot account is provided independently.
- `mai-code-2-flash` with `low` reasoning is the initial fast, cost-conscious choice. It worked in a local probe; `none` and `minimal` were rejected. Availability and pricing depend on account and may change; fail explicitly if unavailable.
- Groq uses `openai/gpt-oss-20b` with `low` reasoning, the lowest documented effort for that model. Free-tier eligibility, available models and quota must be confirmed in the new account; Groq also publishes paid pricing, so free usage is not guaranteed.
- Review is self-review plus one independent reviewer when available. An agent may merge into the default branch after explicit human approval of the changes and required repository checks and reviews pass. Maintenance is weekly.
- CI is offline and uses fake transports. Live Copilot and Groq checks, including the comparison, are opt-in and may consume free quota or incur charges.

## Out of scope

General-purpose sandboxing, production deployment, multiple turns, retries, tools, persistent conversation state, and broad production-quality benchmarking.

## Open questions

None. The restrictions and request count are explicit feasibility gates, not assumed facts.
