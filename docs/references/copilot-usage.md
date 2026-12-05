# Copilot CLI usage reference

Owner: @meiyang_microsoft  
Last verified: 2026-12-04

Copilot CLI 1.0.121 supports `--usage-output-file <file>` even with `--silent`. Its help describes session totals and per-model metrics. One local, harmless probe produced `modelMetrics.<model>.usage` with `inputTokens`, `outputTokens`, `cacheReadTokens`, `cacheWriteTokens`, and `reasoningTokens`, plus `totalNanoAiu`, `aiCreditsStatus`, `totalPremiumRequestCost`, and `totalApiDurationMs`. These are observed fields, not a guaranteed stable schema. Parse defensively, never treat missing fields as zero, and record the CLI version.

Input counts include provider-added context and may include cached tokens; reasoning counts may overlap output tokens. AI credits and premium requests are different billing units, neither is a currency amount, and their absence does not prove a free call. Session statistics and request counters do not prove a single backend inference.

Source: `copilot help billing` and `copilot --help` from the locally installed CLI; [programmatic reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference).
