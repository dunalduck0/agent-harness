# Plan format

The plan is one file: `docs/exec-plans/active/YYYY-MM-DD-bootstrap-<slug>.md`, built from the Plan skeleton below. Replace `<...>`; delete sections that do not apply.

## Task rules

- Every task uses the task card below, with every field filled.
- **Owns** = exact files, or a directory the task owns exclusively. No overlap between tasks in the same wave; test files named in Acceptance checks count as owned. Shared wiring files belong to one task or to the integration task. A UI task owns the journey file for each path it adds.
- Size (*default*): one task ≤ ~5 files and one domain or layer group. The scaffold task may exceed this.
- A wave starts only when the previous wave is merged into the base branch. The gate stays green after every task. The dependency graph is acyclic.
- A lint or check task: its failure message states the rule, the fix, and the doc to read; its Acceptance checks include a violating fixture that makes the check fail.
- Operations that are destructive or irreversible outside an isolated environment (deploys, changes to real data) are never tasks. List them under Human-only steps. The merge of the base branch into the default branch is listed there too, unless `AGENTS.md` allows agents to do it.
- Produce a wave table and a traceability table (AC/NF → tasks → verification).

## Writing rules

Remove guesswork without dictating internals.

- Exact names for everything visible outside the task: owned paths, public functions, contract fields, error codes, env vars, CLI flags, test names.
- Every value stated: limits, defaults, timeouts, page sizes, user-facing messages.
- Test cases listed by name with the expected result.
- UI: components, states (loading, empty, error, success), copy text, placement.
- Banned in tasks: "TBD", "e.g.", "as appropriate", "if needed", "something like", "etc.".

## Blocks

Each block includes its heading. Where a skeleton shows a heading followed by `<Block above.>` or `<Block from plan-format.md.>`, replace both with the block.

### Context for implementers

```markdown
## Context for implementers
- Follow the `implement-plan` skill. Read first: `AGENTS.md`, `ARCHITECTURE.md`, `docs/design-docs/core-beliefs.md`, <other docs>.
- Do NOT ask the user. Follow the plan as written; when something is wrong or missing, log `BLOCKER:` or `DECISION:` in the Progress log and continue (rules: `implement-plan` section 2).
- Base branch: `<branch>`. Create your task branch from it; squash-merge back into it when your task is done.
- Review: self-review, plus one reviewer agent with fresh context (give it the diff, the task card, and `core-beliefs.md`) when you can start one. <Other reviewers and how to request them.>
- Gate command: `<cmd>`. Known-red before this plan: `<cmd → failing checks>` | none.
- Install: `<cmd>`. Run in isolation: `<cmd>` (env: `<PORT, DATA_DIR>`) | not available. Stop and clean up: `<cmd>`.
- A command that this plan creates exists only after the task that creates it (`<T-0X>`); until then, skip the steps that need it.
- Evidence dir: `<path>/<T-ID>/` (committed | attached to the pull request).
- Patterns to follow: `<paths>`. Patterns NOT to copy: `<path>` (TD-###).
- Human-only steps are listed below. Never run them.
```

### Task card

```markdown
### T-0X: <imperative title>
- **Type:** feature | fix | diagnosis | harness | docs | integration
- **Wave:** <n>   **Depends on:** <T-IDs | none>
- **Goal:** <one sentence>
- **Owns:** `<file or directory/>`, ... (exclusive within the wave; nothing else, apart from what `implement-plan` section 0 always allows)
- **Contracts:** uses <name>; provides <name> (Design › Contracts)
- **Covers:** AC-1, NF-2 | Harness: <item> | Docs: <file>
- **Acceptance checks:**
  - Tests to add: `<test file>` — `<test name>` → <expected>
  - Commands that MUST pass: `<cmd>` → <expected>
  - E2E (if any): <exact steps → expected result>
- **Done when:**
  - <objective condition>
  - the gate command passes
  - merged into the base branch, with the `DONE` line in the Progress log
- **Notes:** follow `<pattern file>`; do not copy `<path>` (TD-###).
```

### Human-only steps

```markdown
## Human-only steps
| Step | When | Exact command or action | Check first | Rollback |
|---|---|---|---|---|
| Merge `<base branch>` into `<default branch>` | after the last task | review and merge the pull request | Outcome and evidence | revert the merge |
```

### Decision log

```markdown
## Decision log
| Date | Decision | Alternatives | Reason |
|---|---|---|---|
```

### Progress log

```markdown
## Progress log (append-only, one line per entry)
- <date> T-0X STARTED — <branch>
- <date> T-0X DONE — gate: pass | known-red only — tests: <names> — evidence: <path> — notes: <...>
- <date> T-0X BLOCKER: <what, where, needed change>
- <date> T-0X DECISION: <choice> — <reason>
- <date> T-0X ROOT CAUSE: `<file>:<function>` — <faulty logic> — evidence: <...>   (diagnosis tasks only)
- <date> PLANNER RESOLVED (T-0X, <entry date>): <change made>; redo: <T-IDs | none>
```

## Spec template — `docs/product-specs/<slug>.md`

```markdown
# <Product / first feature>

Status: accepted   Plan: `docs/exec-plans/active/<plan>.md`

## Problem
## Users
## Behaviour
## Acceptance criteria
- AC-1: Given <context>, when <action>, then <observable result>.
- AC-2: Given <invalid input>, when <action>, then <error behaviour, status or message>.
## Non-functional criteria
- NF-1: <metric with a number>.
## Assumptions
- <assumption> (default, because <reason>)
## Out of scope
## Open questions
- (none) — must be empty before handoff
```

## Plan skeleton

```markdown
# Plan: Bootstrap <product>

Status: active   Created: <date>   Spec: `docs/product-specs/<slug>.md`

## Context for implementers
<Block above.>

## Stack
| Concern | Choice | Version | Config path |
|---|---|---|---|
| Language / runtime | | | |
| Framework | | | |
| Package manager | | | |
| Formatter | | | |
| Linter | | | |
| Type checker | | | |
| Test runner / coverage | | | |
| Boundary parser | | | |
| Logger | | | |
| Metrics / traces | | | |
| Architecture lint | | | |
| CI | | | |
| UI automation (UI only) | | | |
| Evaluation (if required) | | | |

## Command targets
| Target | Runs |
|---|---|
| setup | |
| dev | |
| stop | |
| health | |
| build | |
| format | |
| lint | |
| typecheck | |
| test | |
| test:integration | |
| seed | |
| logs | |
| docs | |
| ui:snapshot (UI only) | |
| workload (if budgets) | |
| eval (if required) | |
| check | every script in `<gates dir>`: format check, lint, typecheck, architecture lint, doc lint, test, test:integration |

## Design
### Contracts
<Exact types, schemas, signatures, errors, and DB schema, in the target language.>
### Boundary parsing
| Entry point | Source | Schema |
|---|---|---|
### Data flow
- <path>: <entry> → <layers> → <store>

## Waves
| Wave | Tasks (parallel) |
|---|---|
| 0a | T-01 (scaffold: app skeleton, package manager, every tool in the Stack table, command-target file, formatter, linter, type checker, test runner) |
| 0b | T-02 (architecture and taste lints), T-03 (isolated boot, stop, health, logs, seed), T-04 (generated docs, dependency references) |
| 0c | T-05 (CI, maintenance trigger), T-06 (metrics, traces, workload: if required), T-07 (UI observability: if UI) |
| 0d | T-08 (doc lint) |
| 1 | T-09 (contracts) |
| 2 | T-10 … (feature tasks) |
| N | T-NN (integration & verification) |

Dependencies: <list>

## Tasks
<Task cards. The last one is the integration task.>

## Traceability
| AC / NF / harness row | Tasks | Verified by |
|---|---|---|

## Human-only steps
<Block above.>

## Risks & rollback
| Risk | Mitigation | Rollback |
|---|---|---|

## Decision log
<Block above.>

## Progress log (append-only, one line per entry)
<Block above.>

## Outcome (the integration task fills this, then moves the plan to `completed/`)
```

## Integration task (last wave)

```markdown
### T-NN: Integration & verification
- **Type:** integration
- **Wave:** <last>   **Depends on:** all other tasks
- **Goal:** Prove the whole plan works together and close it.
- **Owns:** shared wiring `<paths>`, `README.md`, `docs/QUALITY_SCORE.md`, `docs/generated/`, this plan file, the spec's `Plan:` line and its row in `docs/product-specs/index.md`
- **Covers:** every AC and NF
- **Acceptance checks:**
  - Fresh clone → `<setup cmd>` → `<check cmd>` passes.
  - Two instances boot at the same time on different ports and data dirs; both health checks pass; `<stop cmd>` removes both.
  - Each AC exercised end to end; evidence saved under the evidence dir.
  - Each NF measured with `<cmd or query>`.
  - Every command in `AGENTS.md` works as written.
- **Done when:** all of the above verified; quality grades set; Outcome written; plan moved to `docs/exec-plans/completed/`; the spec's `Plan:` line and index row updated; pull request opened from the base branch to the default branch.
```
