# T-05 feasibility evidence

Date: 2026-12-05. Installed executable reported GitHub Copilot CLI 1.0.121.
These observations are not a security boundary or approval to enable a provider.

## Offline discovery

From a freshly created empty working directory and fresh `COPILOT_HOME` and
`COPILOT_CACHE_HOME`, with inherited skill and provider overrides and GitHub
token variables removed, set `COPILOT_PLUGIN_DIR_ONLY=true`,
`COPILOT_ALLOW_PROCESS_SPAWN=0`, `COPILOT_ALLOW_ALL=false`, and
`USE_TGREP=false`. No prompt or model request was sent.

- `copilot skill list --json` returned three enabled built-in skills:
  `customize-cloud-agent`, `github-pr-media`, and `pr-stack`.
- `copilot skill disable <name>` succeeded for each; a second list reported
  the same three as disabled, all with source `builtin`.
- `copilot --disable-builtin-mcps mcp list --json` reported one server,
  `computer-use`, source `builtin`, `enabled: false`.

The CLI help describes `--disable-builtin-mcps` as disabling `github-mcp-server`
and `githubiq`; the discovery output is not a complete model-visible tool
inventory and does not prove what a prompt session actually loads. The other
planned prompt flags were not tested as a combined live invocation. Discovery
and disabled configuration do not show whether policy, hooks, other sources,
or the CLI process itself can access files or network. A different installation,
configuration, policy, account or version may have a different inventory.

## Request counting

The [OpenTelemetry reference](https://docs.github.com/en/copilot/reference/enterprise-administrators/opentelemetry-reference#traces)
documents one client `chat` span per LLM request and an `invoke_agent` span.
This is a candidate for observing client-side requests; it does not establish
complete visibility into provider-side inference, including hidden backend
operations or retries. No trace was collected or tested for completeness.
Billing totals, JSON messages and process counts are not substitutes.

## Gaps and fail-closed disposition

- **AC-6 blocked:** no approved live account or model calls; the model-visible
  tool set and file-read, write, shell, web, skill and MCP canaries were not
  exercised. No independently enforced OS filesystem/network isolation was
  supplied or verified. Keep the live Copilot adapter disabled.
- **AC-9 blocked:** no complete, verified instrumentation for every backend
  inference; client spans cannot establish server-internal inference count.
- Offline negative fixtures in `tests/feasibility/test_inventory.py` reject
  enabled or unexpected skills, MCP servers and tools, missing tool evidence,
  and duplicate entries. They exercise a fixture-only predicate, not the CLI,
  production adapter, policy, canaries, or OS isolation. Seven fixtures passed
  when run directly. The repository gate passed but does not run them:
  `scripts/gates/test.py` excludes `tests/feasibility/`. Independent review
  identified that gap; the gate is outside T-05 ownership.

To proceed, explicit account/quota/charge approval is needed before live
canaries, together with a separately specified and independently verified OS
boundary and a complete backend inference counter. Store only sanitized
metadata, never raw event records, prompts, responses, credentials or reasoning.
