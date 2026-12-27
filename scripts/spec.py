#!/usr/bin/env python3
import argparse
import json
import re
import sys
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parent.parent / "references"

FR_RE = re.compile(r"\bFR-(\d{3,})\b")
SC_RE = re.compile(r"\bSC-(\d{3,})\b")
CLAR_RE = re.compile(r"\[NEEDS CLARIFICATION[^\]]*\]")
TASK_RE = re.compile(r"^\s*[-*]\s*\[([ xX])\]\s*(.+?)\s*$", re.M)
GWT_RE = re.compile(r"\*\*Given\*\*.*\*\*When\*\*.*\*\*Then\*\*|Given\s+.+When\s+.+Then", re.I | re.S)
STAGES = ("plan", "tasks", "done")


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not s:
        raise SystemExit("spec-driven: empty slug")
    return s[:64]


def render(name: str, **values: str) -> str:
    p = TEMPLATES / name
    if not p.is_file():
        raise SystemExit(f"spec-driven: template missing: {p}")
    t = p.read_text()
    for k, v in values.items():
        t = t.replace("{" + k.upper() + "}", v)
    return t


def find_slugs(root: Path) -> list[str]:
    d = root / ".spec"
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.iterdir() if p.is_dir() and (p / "spec.md").is_file())


def pick(root: Path, slug: str | None) -> list[str]:
    if slug:
        return [slugify(slug)]
    return find_slugs(root)


def analyze(d: Path) -> dict:
    spec = (d / "spec.md").read_text(errors="replace") if (d / "spec.md").is_file() else ""
    plan_p = d / "plan.md"
    tasks_p = d / "tasks.md"
    plan = plan_p.read_text(errors="replace") if plan_p.is_file() else ""
    tasks = tasks_p.read_text(errors="replace") if tasks_p.is_file() else ""
    frs = sorted({"FR-" + n for n in FR_RE.findall(spec)})
    scs = sorted({"SC-" + n for n in SC_RE.findall(spec)})
    clar = len(CLAR_RE.findall(spec + "\n" + plan))
    task_list = TASK_RE.findall(tasks)
    referenced = {"FR-" + n for n in FR_RE.findall(tasks)}
    uncovered = [fr for fr in frs if fr not in referenced]
    unchecked = sum(1 for c, _ in task_list if c == " ")
    done = sum(1 for c, _ in task_list if c in "xX")
    if not (d / "spec.md").is_file():
        phase = "missing"
    elif not frs or clar:
        phase = "draft"
    elif not plan_p.is_file():
        phase = "clarified"
    elif not tasks_p.is_file():
        phase = "planned"
    elif uncovered or unchecked or not task_list:
        phase = "tasked"
    else:
        phase = "done"
    return {
        "slug": d.name,
        "phase": phase,
        "requirements": len(frs),
        "success_criteria": len(scs),
        "acceptance_scenario": bool(GWT_RE.search(spec)),
        "clarifications": clar,
        "has_plan": plan_p.is_file() and bool(plan.strip()),
        "has_tasks": tasks_p.is_file(),
        "tasks_total": len(task_list),
        "tasks_done": done,
        "tasks_unchecked": unchecked,
        "uncovered": uncovered,
    }


def issues_for(a: dict, stage: str) -> list[str]:
    errs = []
    if a["phase"] == "missing":
        return ["spec.md missing"]
    if stage in ("plan", "tasks", "done"):
        if a["requirements"] == 0:
            errs.append("no FR-### requirements in spec")
        if not a["acceptance_scenario"]:
            errs.append("no Given/When/Then acceptance scenario in spec")
        if a["clarifications"]:
            errs.append(f"{a['clarifications']} open [NEEDS CLARIFICATION]")
    if stage in ("tasks", "done"):
        if not a["has_plan"]:
            errs.append("plan.md missing or empty")
    if stage == "done":
        if not a["has_tasks"]:
            errs.append("tasks.md missing")
        elif a["tasks_total"] == 0:
            errs.append("tasks.md has no checkbox task")
        for fr in a["uncovered"]:
            errs.append(f"{fr} has no task ([{fr}])")
        if a["tasks_unchecked"]:
            errs.append(f"{a['tasks_unchecked']} unchecked task(s)")
    return errs


def fmt(a: dict) -> str:
    line = (
        f"spec-driven: {a['slug']} — phase {a['phase']} | "
        f"{a['requirements']} FR, {a['success_criteria']} SC, "
        f"clarifications {a['clarifications']}, tasks {a['tasks_done']}/{a['tasks_total']}"
    )
    if a["uncovered"]:
        line += f", uncovered {', '.join(a['uncovered'])}"
    return line


def cmd_init(args) -> int:
    root = Path(args.root).resolve()
    slug = slugify(args.slug)
    d = root / ".spec" / slug
    if (d / "spec.md").exists() and not args.force:
        print(f"spec-driven: {slug} already exists ({d/'spec.md'}); use --force", file=sys.stderr)
        return 1
    d.mkdir(parents=True, exist_ok=True)
    (root / ".spec").mkdir(exist_ok=True)
    con = root / ".spec" / "constitution.md"
    if not con.exists():
        con.write_text(render("constitution-template.md"))
    req = args.request or args.title
    (d / "spec.md").write_text(render("spec-template.md", title=args.title, request=req, slug=slug, date=args.date))
    print(f"spec-driven: wrote {d/'spec.md'}")
    return 0


def cmd_scaffold(args) -> int:
    root = Path(args.root).resolve()
    slug = slugify(args.slug)
    d = root / ".spec" / slug
    if not (d / "spec.md").is_file():
        print(f"spec-driven: no spec for {slug}; run init first", file=sys.stderr)
        return 1
    name = "plan.md" if args.kind == "plan" else "tasks.md"
    tpl = "plan-template.md" if args.kind == "plan" else "tasks-template.md"
    target = d / name
    if target.exists() and not args.force:
        print(f"spec-driven: {target} exists; use --force", file=sys.stderr)
        return 1
    title = re.search(r"^# Spec:\s*(.+)$", (d / "spec.md").read_text(), re.M)
    target.write_text(render(tpl, title=(title.group(1).strip() if title else slug), slug=slug))
    print(f"spec-driven: wrote {target}")
    return 0


def _selected(args) -> tuple[Path, list[str]]:
    root = Path(args.root).resolve()
    slugs = pick(root, args.slug)
    if not slugs:
        raise SystemExit("spec-driven: no spec found under .spec/")
    return root, slugs


def cmd_status(args) -> int:
    root, slugs = _selected(args)
    rows = [analyze(root / ".spec" / s) for s in slugs]
    if args.json:
        print(json.dumps(rows if len(rows) > 1 else rows[0], indent=2))
    else:
        for a in rows:
            print(fmt(a))
    return 0


def cmd_check(args) -> int:
    root, slugs = _selected(args)
    bad = 0
    out = []
    for s in slugs:
        a = analyze(root / ".spec" / s)
        errs = issues_for(a, args.stage)
        out.append({"slug": s, "stage": args.stage, "phase": a["phase"], "issues": errs})
        if errs:
            bad = 1
    if args.json:
        print(json.dumps(out if len(out) > 1 else out[0], indent=2))
    else:
        for row in out:
            if row["issues"]:
                print(f"BLOCKED {row['slug']} at stage {row['stage']}:")
                for e in row["issues"]:
                    print(f"  - {e}")
            else:
                print(f"ok {row['slug']} — stage {row['stage']} satisfied")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(prog="spec.py")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("init")
    p.add_argument("slug")
    p.add_argument("--title", required=True)
    p.add_argument("--request", default="")
    p.add_argument("--root", default=".")
    p.add_argument("--force", action="store_true")
    p.add_argument("--date", default="")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("scaffold")
    p.add_argument("slug")
    p.add_argument("kind", choices=("plan", "tasks"))
    p.add_argument("--root", default=".")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_scaffold)

    p = sub.add_parser("status")
    p.add_argument("--slug")
    p.add_argument("--root", default=".")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("check")
    p.add_argument("--slug")
    p.add_argument("--root", default=".")
    p.add_argument("--stage", choices=STAGES, default="done")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_check)

    a = ap.parse_args()
    return a.func(a)


if __name__ == "__main__":
    sys.exit(main())
