# PROGRESS — spec-driven

Status: **v0.1.0, local repo only (no remote), not installed in profiles yet.**

## What works today
- `init` (spec + once-per-repo constitution), `scaffold plan|tasks`, `status`, `check --stage
  plan|tasks|done` with `--json`.
- Phases: draft → clarified → planned → tasked → done; blocked with named issues.
- 13 tests.

## Roadmap
- [ ] v0.2 — `converge` that runs a test command and records its output as evidence.
- [ ] v0.2 — optional pre-commit gate that runs `check --stage done` when `.spec/` changed.
- [ ] v0.3 — `--ledger` hook: open a work-ledger request when a slug starts.

## Open questions
- Should `.spec/` be committed by default in our repos or gitignored?
