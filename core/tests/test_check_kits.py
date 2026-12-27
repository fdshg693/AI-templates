"""Tests that need no external tool. core/check_kits.py itself installs the kits."""

import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

CORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE))

import check_kits  # noqa: E402
import check_template_versions as ctv  # noqa: E402

KIT = "kit-terraform-aws"
KIT_ROOT = CORE / KIT / "references"


def load(name):
    spec = importlib.util.spec_from_file_location(f"kit_{name}", KIT_ROOT / ".kit" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    # 配るフォルダに __pycache__ を作らない。
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


check = load("check")
check_update = load("check_update")


class RunnerTests(unittest.TestCase):
    def test_every_kit_has_cases_with_unique_names(self):
        kits = {path.name for path in CORE.glob("kit-*") if path.is_dir()}
        self.assertEqual(kits, set(check_kits.CASES))
        for cases in check_kits.CASES.values():
            names = [case.name for case in cases]
            self.assertEqual(len(names), len(set(names)))

    def test_gate_is_every_run_line_of_the_workflow(self):
        workflow = (KIT_ROOT / ".github/workflows/kit-check.yml").read_text(encoding="utf-8")
        commands = check_kits.gate_commands(workflow)
        self.assertEqual(len(commands), 3)
        self.assertEqual(commands[-1], "just check-local")

    def test_a_block_step_is_refused(self):
        for workflow in ("steps:\n  - run: |\n      just check\n", "steps: []\n"):
            with self.subTest(workflow), self.assertRaises(check_kits.Failed):
                check_kits.gate_commands(workflow)

    def test_verdict(self):
        broken = check_kits.Case("a", None, "reason")
        allowed = check_kits.Case("b", None, None)
        self.assertIsNone(check_kits.verdict(broken, 1, "the reason is"))
        self.assertIn("gate passed", check_kits.verdict(broken, 0, "reason"))
        self.assertIn("failed without", check_kits.verdict(broken, 1, "network is down"))
        self.assertIsNone(check_kits.verdict(allowed, 0, ""))
        self.assertIn("should pass", check_kits.verdict(allowed, 1, ""))


class KitFilesTests(unittest.TestCase):
    def test_every_file_the_kit_owns_is_protected(self):
        declaration, problems = ctv.load_declaration(CORE / KIT)
        self.assertEqual(problems, [])
        owned = [
            path
            for path in ctv.distributed_files(CORE / KIT, declaration)
            if not ctv.matches(path, declaration["seed"])
        ]
        self.assertEqual(sorted(owned), sorted(check.PROTECTED[KIT][1]))

    def test_the_hook_protects_the_same_files(self):
        config = json.loads((KIT_ROOT / ".agents/protect-generated.json").read_text("utf-8"))
        globs = [glob for rule in config["rules"] for glob in rule["paths"]]
        for path in check.PROTECTED[KIT][1]:
            self.assertTrue(ctv.matches(path, globs), path)

    def test_shipped_files_keep_the_rules(self):
        def text(name):
            return (KIT_ROOT / name).read_text(encoding="utf-8")

        self.assertEqual(list(check.check_gitignore(text(".gitignore"))), [])
        self.assertEqual(list(check.check_wiring(text("justfile"), text("lefthook.yml"))), [])


class CheckTests(unittest.TestCase):
    def test_secrets(self):
        cases = {
            "terraform.tfstate": True,
            "a/terraform.tfstate.backup": True,
            "PROD.TFVARS": True,
            "a.auto.tfvars.json": True,
            ".env": True,
            ".env.local": True,
            "x/tfplan": True,
            "server.key": True,
            "terraform.tfvars.example": False,
            ".env.example": False,
            "main.tf": False,
            "environment.md": False,
            "monkey": False,
        }
        for path, expected in cases.items():
            with self.subTest(path):
                self.assertIs(bool(list(check.check_secrets([path]))), expected)

    def test_gitignore_needs_the_exact_line(self):
        full = "\n".join(check.REQUIRED_IGNORES)
        self.assertEqual(list(check.check_gitignore(full)), [])
        commented = full.replace("*.tfstate\n", "# *.tfstate\n", 1)
        self.assertEqual(len(list(check.check_gitignore(commented))), 1)

    def test_terraform(self):
        lock = check.TERRAFORM_LOCK
        cases = [
            (["main.tf", lock], 0),
            (["main.tf.json", lock], 0),
            (["modules/a/main.tf", lock], 1),
            (["main.tf", "modules/a/" + lock], 1),
            ([], 2),
        ]
        for files, expected in cases:
            with self.subTest(files):
                self.assertEqual(len(list(check.check_terraform(files, lambda _: True))), expected)
        # 索引に残っていても、作業ツリーから消えていれば validate は何も見ない。
        self.assertEqual(len(list(check.check_terraform(["main.tf", lock], lambda _: False))), 2)

    def test_wiring(self):
        good = "import '.kit/kit.just'\n\ncheck: kit-check check-local\n"
        extends = "extends:\n  - .kit/lefthook.yml\n"
        cases = [
            (good, extends, 0),
            (good.replace("'", '"') + "x: # note\n", "extends: ['.kit/lefthook.yml', a.yml]\n", 0),
            (good, "# note\nextends:\n  # mine\n  - own.yml\n  - '.kit/lefthook.yml' # kit\n", 0),
            ("# " + good, extends, 1),
            (good.replace("import", "import?"), extends, 1),
            (good.replace("kit-check", "kit-check-not"), extends, 1),
            (good.replace("kit-check check-local", "check-local # kit-check"), extends, 1),
            (good, "extends:\n  - own.yml\n# .kit/lefthook.yml\n", 1),
            (good, "pre-commit:\n  jobs:\n    - run: cat .kit/lefthook.yml\n", 1),
            ("", "", 3),
        ]
        for justfile, lefthook, expected in cases:
            with self.subTest(justfile=justfile, lefthook=lefthook):
                self.assertEqual(len(list(check.check_wiring(justfile, lefthook))), expected)

    def test_kit_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            content = b"a\nb\n"
            lock = "schemaVersion: 1\ntemplates:\n"
            for template, (prefix, paths) in check.PROTECTED.items():
                lock += f"- name: {template}\n  version: 1.0.0\n  managed:\n"
                for path in paths:
                    target = root / prefix / path
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(content)
                    lock += f"    {path}: sha256:{check.digest(content)}\n"
                lock += "  seed:\n    justfile: sha256:" + "0" * 64 + "\n"

            def problems(text=lock):
                return list(check.check_kit_files(text, root))

            self.assertEqual(problems(), [])
            self.assertEqual(len(problems("")), 1)
            rules = root / ".kit/rules.md"
            rules.write_bytes(b"a\r\nb\r\n")
            self.assertEqual(problems(), [])
            rules.write_bytes(b"changed\n")
            self.assertEqual(len(problems()), 1)
            rules.unlink()
            self.assertEqual(len(problems()), 1)
            # `--local` は記録を managed から外す。
            kept = "".join(
                line for line in lock.splitlines(True) if not line.startswith("    .kit/rules.md:")
            )
            self.assertIn("not recorded", problems(kept)[0])


class CheckUpdateTests(unittest.TestCase):
    def judge(self, code, *states):
        templates = [
            {"id": f"t{i}", "state": s, "installedVersion": "1.0.0", "availableVersion": "1.1.0"}
            for i, s in enumerate(states)
        ]
        return check_update.judge(code, json.dumps({"scopes": [{"templates": templates}]}))

    def test_states(self):
        self.assertEqual(self.judge(0, "up-to-date", "customized"), (0, ["up to date"]))
        code, lines = self.judge(5, "outdated", "not-in-catalog", "up-to-date")
        self.assertEqual(code, 1)
        self.assertIn("new version: t0 1.0.0 -> 1.1.0", lines[0])
        self.assertIn("needs attention: t1 is not-in-catalog", lines[1])
        self.assertEqual(len(lines), 2)

    def test_attention_without_a_template_is_not_a_new_version(self):
        code, lines = self.judge(5, "up-to-date")
        self.assertEqual(code, 1)
        self.assertIn("other than the templates", lines[0])

    def test_failures_are_not_up_to_date(self):
        self.assertEqual(self.judge(1, "up-to-date")[0], 2)
        self.assertEqual(self.judge(0)[0], 2)
        for output in ("", "{}", "[]", '{"scopes": [{"templates": [{}]}]}'):
            with self.subTest(output):
                self.assertEqual(check_update.judge(0, output)[0], 2)


if __name__ == "__main__":
    unittest.main()
