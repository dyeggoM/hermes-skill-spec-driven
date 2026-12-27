# spec-driven

Hermes skill: write the spec first, then plan, tasks and a convergence check, kept in the repo as
Markdown and gated by a small stdlib CLI.

## Credits

Standing on work from these projects:

- [github/spec-kit](https://github.com/github/spec-kit) @ `571736d` (MIT) — the idea: a constitution
  per project, a `spec.md` with `FR-###` requirements, `SC-###` criteria and Given/When/Then
  acceptance scenarios, `[NEEDS CLARIFICATION]` markers, a plan and tasks, and a converge loop.
  Spec Kit ships a native Hermes integration (`specify init --integration hermes`, nine `speckit-*`
  skills under `~/.hermes/skills/`); this skill is a smaller, dependency-free take written for our
  tree — no CLI to install, no `.specify/` scripts, per-repo `.spec/<slug>/` artifacts, and a
  deterministic `check` gate. No text copied from the upstream.
- [NousResearch/hermes-agent](https://github.com/NousResearch/hermes-agent) — the `SKILL.md` format,
  frontmatter fields and symlink install convention this skill follows.

## License

MIT — see [`LICENSE`](LICENSE) (Copyright (c) 2026 Juan Diego Morales del Corral).

## Layout

```
SKILL.md                        the agent-facing contract
scripts/spec.py                 init / scaffold / status / check (stdlib Python)
references/spec-template.md     FR-###, SC-###, Given/When/Then, [NEEDS CLARIFICATION]
references/plan-template.md     approach, impact, testing, constitution check
references/tasks-template.md    - [ ] T001 [FR-001] <change> — path
references/constitution-template.md
tests/test_spec.py              13 tests
```

## Use

```bash
python3 scripts/spec.py init login-flow --title "Login flow" --request "users log in with email"
python3 scripts/spec.py scaffold login-flow plan
python3 scripts/spec.py scaffold login-flow tasks
python3 scripts/spec.py status --slug login-flow
python3 scripts/spec.py check --slug login-flow --stage done
```

Gates: `--stage plan` needs an FR, a Given/When/Then scenario and zero open
`[NEEDS CLARIFICATION]`; `--stage tasks` adds a plan; `--stage done` adds full FR coverage by
checked tasks.

## Alongside the other skills

- `work-ledger` records the request verbatim before edits; `spec.md` is where the agreed reading
  of it lives.
- `code-inventory` supplies the impact section of `plan.md`.
- `hermes-security-scanner` findings keep their own lifecycle; a spec can reference one, not
  replace it.
- `no-comments` applies to the code produced; these artifacts are Markdown.

## Install

```bash
ln -s "$PWD" ~/.hermes/skills/software-development/spec-driven
```
