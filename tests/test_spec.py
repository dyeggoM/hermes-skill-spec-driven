import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "spec.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = Path(self.tmp)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *args, "--root", str(self.root)],
            capture_output=True, text=True, cwd=self.root,
        )

    def init(self, slug="feat", title="Offline sync"):
        r = self.run_cli("init", slug, "--title", title, "--request", "users can sync offline")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return self.root / ".spec" / slug / "spec.md"

    def clear_clar(self, spec: Path):
        t = spec.read_text()
        t = "\n".join(l for l in t.splitlines() if "NEEDS CLARIFICATION" not in l) + "\n"
        # collapsing blank runs keeps the file readable
        spec.write_text(t)


class Init(Base):
    def test_init_creates_spec_and_constitution(self):
        spec = self.init()
        self.assertTrue(spec.is_file())
        self.assertTrue((self.root / ".spec" / "constitution.md").is_file())
        self.assertIn("# Spec: Offline sync", spec.read_text())

    def test_init_refuses_duplicate_without_force(self):
        self.init()
        r = self.run_cli("init", "feat", "--title", "Other")
        self.assertEqual(r.returncode, 1)
        self.assertIn("already exists", r.stderr)
        r = self.run_cli("init", "feat", "--title", "Other", "--force")
        self.assertEqual(r.returncode, 0)

    def test_slug_is_normalized(self):
        r = self.run_cli("init", "Login Timeout!", "--title", "Login timeout")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.root / ".spec" / "login-timeout" / "spec.md").is_file())

    def test_scaffold_needs_spec(self):
        r = self.run_cli("scaffold", "nope", "plan")
        self.assertEqual(r.returncode, 1)
        self.assertIn("no spec", r.stderr)


class Phases(Base):
    def test_template_starts_draft_and_blocks_plan(self):
        self.init()
        r = self.run_cli("check", "--slug", "feat", "--stage", "plan")
        self.assertEqual(r.returncode, 1)
        self.assertIn("NEEDS CLARIFICATION", r.stdout)

    def test_after_clarify_phase_is_clarified(self):
        spec = self.init()
        self.clear_clar(spec)
        r = self.run_cli("status", "--slug", "feat", "--json")
        data = json.loads(r.stdout)
        self.assertEqual(data["phase"], "clarified")
        self.assertEqual(data["clarifications"], 0)
        self.assertEqual(data["requirements"], 1)
        self.assertTrue(data["acceptance_scenario"])
        r = self.run_cli("check", "--slug", "feat", "--stage", "plan")
        self.assertEqual(r.returncode, 0, r.stdout)

    def test_scaffold_plan_then_tasks(self):
        spec = self.init()
        self.clear_clar(spec)
        r = self.run_cli("scaffold", "feat", "plan")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("check", "--slug", "feat", "--stage", "tasks")
        self.assertEqual(r.returncode, 0, r.stdout)
        r = self.run_cli("scaffold", "feat", "tasks")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.run_cli("status", "--slug", "feat", "--json")
        self.assertEqual(json.loads(r.stdout)["phase"], "tasked")

    def test_done_needs_all_tasks_checked(self):
        spec = self.init()
        self.clear_clar(spec)
        self.run_cli("scaffold", "feat", "plan")
        self.run_cli("scaffold", "feat", "tasks")
        r = self.run_cli("check", "--slug", "feat", "--stage", "done")
        self.assertEqual(r.returncode, 1)
        self.assertIn("unchecked", r.stdout)
        t = self.root / ".spec" / "feat" / "tasks.md"
        t.write_text(t.read_text().replace("- [ ]", "- [x]"))
        r = self.run_cli("check", "--slug", "feat", "--stage", "done")
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("phase done", self.run_cli("status", "--slug", "feat").stdout)

    def test_uncovered_requirement_blocks_done(self):
        spec = self.init()
        self.clear_clar(spec)
        spec.write_text(spec.read_text().rstrip("\n") + "\n- **FR-002**: MUST keep the local copy.\n")
        self.run_cli("scaffold", "feat", "plan")
        t = self.root / ".spec" / "feat" / "tasks.md"
        t.write_text("- [x] T001 [FR-001] one\n")
        r = self.run_cli("check", "--slug", "feat", "--stage", "done")
        self.assertEqual(r.returncode, 1)
        self.assertIn("FR-002 has no task", r.stdout)

    def test_missing_spec_is_reported(self):
        r = self.run_cli("check", "--slug", "nada")
        self.assertEqual(r.returncode, 1)
        self.assertIn("spec.md missing", r.stdout)


class Cli(Base):
    def test_status_without_slug_lists_all(self):
        self.init("alpha", "Alpha")
        self.init("beta", "Beta")
        out = self.run_cli("status").stdout
        self.assertIn("alpha", out)
        self.assertIn("beta", out)

    def test_no_specs_is_an_error(self):
        r = self.run_cli("status")
        self.assertNotEqual(r.returncode, 0)

    def test_json_check_shape(self):
        spec = self.init()
        self.clear_clar(spec)
        r = self.run_cli("check", "--slug", "feat", "--stage", "plan", "--json")
        self.assertEqual(r.returncode, 0)
        data = json.loads(r.stdout)
        self.assertEqual(data["slug"], "feat")
        self.assertEqual(data["issues"], [])


if __name__ == "__main__":
    unittest.main()
