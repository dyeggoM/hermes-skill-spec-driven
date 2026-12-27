---
name: spec-driven
description: "Write the spec first: plan, tasks, converge gate."
version: 0.1.0
author: Diego Morales, Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [spec, planning, tasks, workflow, gates]
    related_skills: [work-ledger, code-inventory, hermes-security-scanner]
---

# spec-driven

A feature gets a spec, then a plan, then tasks, then a convergence check — repo-local Markdown
files gated by a small stdlib CLI. A spec states what must be true and how it will be observed;
the plan says how; the tasks say in what order; `check --stage done` refuses to call it finished
until every requirement is covered by a checked task.

## When to Use

- A non-trivial feature or behavioural change: more than one file, or a requirement the caller
  should be able to verify.
- A request whose acceptance criteria are ambiguous — write the spec, mark the gaps
  `[NEEDS CLARIFICATION]`, resolve them before any code.
- Before a refactor whose blast radius needs stating (pair with `code-inventory`).

Don't use for: a one-line fix, a question, or a bug already tracked as a security finding — the
security matrix owns that lifecycle.

## Prerequisites

- `python3` 3.10+ on `PATH`. No third-party packages.
- Write access to the repo root; `.spec/` is where artifacts land.

## Commands

Run from the repo root; `scripts/spec.py` sits in this skill's directory:

```bash
python3 scripts/spec.py init <slug> --title "<title>" --request "<the ask, verbatim>"
python3 scripts/spec.py scaffold <slug> plan      # plan.md from the template
python3 scripts/spec.py scaffold <slug> tasks     # tasks.md from the template
python3 scripts/spec.py status [--slug <slug>] [--json]
python3 scripts/spec.py check --slug <slug> --stage plan|tasks|done [--json]
```

`check` exits 1 with the blocking issues listed; `ok <slug> — stage <name> satisfied` means clear.

## Procedure

1. **Init the spec.** `init` writes `.spec/<slug>/spec.md` and, once per repo,
   `.spec/constitution.md`. Keep the user's ask verbatim in `Request:`; the slug is kebab-case and
   never renamed later.
2. **Clarify until the plan gate is green.** Every unknown is written as
   `[NEEDS CLARIFICATION: question]`, never guessed silently. Resolve them by reading the code or
   asking the user, remove the markers, then `check --stage plan`:
   - at least one `FR-###` requirement (each one testable),
   - at least one `**Given** … **When** … **Then**` acceptance scenario,
   - zero open clarifications.
3. **Plan.** `scaffold plan` and fill it: approach, impact (paths and symbols — query
   `code-inventory` for callers/impact), testing, constitution check. `check --stage tasks` must
   pass before writing tasks.
4. **Tasks.** `scaffold tasks` and write `- [ ] T001 [FR-001] <change> — path`. Every requirement
   needs at least one task that names it. Order by dependency; one concern per task.
5. **Implement one task at a time.** Mark it `[x]` only after its test fails without the change
   and passes with it; run the project's own test command from its manifest.
6. **Converge.** Run `check --slug <slug> --stage done`. Green means: every FR covered by a task,
   every task checked. Re-read the spec against the code once more; if the code drifted, add a
   task or amend the spec — never tick a task the code does not satisfy.

## What goes in the spec

- **Requirements** (`FR-001`, `FR-002`, …) — normative, one observable behaviour each.
- **Success criteria** (`SC-001`, …) — measurable, technology-agnostic.
- **Acceptance scenarios** — Given/When/Then, at least one, written so a test can assert it.
- **Edge cases**, **Assumptions** — explicit; an assumption is a fact you did not verify.
- **Open questions** — only `[NEEDS CLARIFICATION]` markers; `check` blocks on them.

## Pitfalls

- **A `[NEEDS CLARIFICATION]` left in prose blocks the gate.** That is the point — resolve it or
  turn it into an explicit assumption.
- **Tasks without `[FR-0xx]` tags fail coverage.** The tag is how the gate maps task → requirement.
- **A checked box is a claim, not proof.** The gate checks the box; the test output is the evidence.
- **Specs are not implementation plans.** No class names or file paths in `FR-###`; those belong
  to `plan.md` and `tasks.md`.
- **`.spec/` is repo-local state.** Decide once whether it is committed; if it is, review it like
  docs, not code. The CLI does not stage or commit anything.

## Verification

- `python3 -m unittest discover -s tests` in the skill repo passes (13 tests).
- A new slug goes `draft` → `clarified` → `planned` → `tasked` → `done` while the matching
  `check --stage plan|tasks|done` flips from 1 to 0 at each gate.
- Removing an `[FR-00x]` task reference makes `check --stage done` fail naming that requirement.
