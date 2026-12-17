# Agent harness

A minimal Python single-message agent backed by the Copilot CLI or Groq.

## Start here
1. [Architecture](ARCHITECTURE.md)
2. [Core beliefs](docs/design-docs/core-beliefs.md)
3. [Active plans](docs/exec-plans/active/) and [planning process](docs/PLANS.md)

## Planned commands

These commands are planned, not yet implemented. Run them in PowerShell >=7.6.10,<7.7 from the repository root; the application and tooling are implemented in Python.

| Purpose | Command |
|---|---|
| Install tooling | `pwsh -NoProfile -File scripts/run.ps1 setup` |
| Save Groq key once | `.\setup.ps1` |
| Compare providers | `.\compare.ps1` |
| Run one message | `pwsh -NoProfile -File scripts/run.ps1 dev -Message 'Hello'` |
| Check readiness | `pwsh -NoProfile -File scripts/run.ps1 health` |
| Run all gates | `pwsh -NoProfile -File scripts/run.ps1 check` |
| Unit / integration | `pwsh -NoProfile -File scripts/run.ps1 test` / `pwsh -NoProfile -File scripts/run.ps1 test:integration` |
| Clean owned runtime files | `pwsh -NoProfile -File scripts/run.ps1 stop` |
| Other targets | [Command targets](docs/exec-plans/active/2026-12-04-bootstrap-naive-agent.md#command-targets) |

## Where to look
- [Product spec](docs/product-specs/index.md), [designs](docs/design-docs/index.md)
- [Product principles](docs/PRODUCT_SENSE.md), [security](docs/SECURITY.md), [reliability](docs/RELIABILITY.md)
- [Quality](docs/QUALITY_SCORE.md), [debt](docs/exec-plans/tech-debt-tracker.md)
- [Dependency references](docs/references/index.md), [generated docs](docs/generated/index.md)
- Agent scripts: `scripts/` (planned).

## Hard rules
- Treat the CLI adapter as an experiment, not a sandbox or proof of one model request.
- Never log messages, responses, tokens, or reasoning.
- Review before merging. Agents may merge into `main` only after explicit human approval of the changes being merged and required repository checks and reviews pass.
- Follow `implement-plan` for an assigned plan task.
