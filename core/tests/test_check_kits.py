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
CHECKS = "terraform-checks"
CHECKS_ROOT = CORE / CHECKS / "references"


def load(name):
    spec = importlib.util.spec_from_file_location(f"kit_{name}", CHECKS_ROOT / f"{name}.py")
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
        scenarios = check_kits.SCENARIOS.values()
        self.assertEqual(kits | {CHECKS}, {scenario.template for scenario in scenarios})
        for scenario in scenarios:
            names = [case.name for case in scenario.cases]
            self.assertEqual(len(names), len(set(names)))

    def test_guide_examples_are_a_gate(self):
        guide = (CORE / CHECKS / "guides/adopt.md").read_text(encoding="utf-8")
        path = ".github/workflows/terraform-checks.yml"
        for heading, folder in (
            ("リポジトリのルートに入れたとき", ""),
            ("リポジトリの中のフォルダに入れたとき", "a/b"),
        ):
            with self.subTest(heading):
                examples = check_kits.guide_examples(guide, heading, folder)
                self.assertEqual(len(check_kits.gate_commands(examples[path])), 3)
                self.assertEqual(list(check.check_workflows(folder, [examples[path]])), [])
                self.assertEqual(list(check.check_lefthook(folder, examples["lefthook.yml"])), [])
        with self.assertRaises(check_kits.Failed):
            check_kits.guide_examples(guide, "missing", "")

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
    def test_every_owned_file_is_protected(self):
        for template in (KIT, CHECKS):
            with self.subTest(template):
                declaration, problems = ctv.load_declaration(CORE / template)
                self.assertEqual(problems, [])
                owned = [
                    path
                    for path in ctv.distributed_files(CORE / template, declaration)
                    if not ctv.matches(path, declaration.get("seed", []))
                ]
                self.assertEqual(sorted(owned), sorted(check.PROTECTED[template][1]))

    def test_the_hook_protects_the_same_files(self):
        config = json.loads((KIT_ROOT / ".agents/protect-generated.json").read_text("utf-8"))
        globs = [glob for rule in config["rules"] for glob in rule["paths"]]
        for template in (KIT, CHECKS):
            folder, paths = check.PROTECTED[template]
            for path in paths:
                self.assertTrue(ctv.matches(folder + path, globs), path)

    def test_shipped_files_keep_the_rules(self):
        def text(name):
            return (KIT_ROOT / name).read_text(encoding="utf-8")

        self.assertEqual(list(check.check_justfile(text("justfile"))), [])
        self.assertEqual(list(check.check_lefthook("", text("lefthook.yml"))), [])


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

    def test_gitignore(self):
        def problems(source, pattern="*", folders=("", "a")):
            return list(
                check.check_gitignore(folders, lambda paths: {p: (source, pattern) for p in paths})
            )

        self.assertEqual(problems(".gitignore"), [])
        self.assertEqual(problems("parent/.gitignore"), [])
        every = len(check.REQUIRED_IGNORES)
        # この端末だけの設定と、打ち消しは、数えない。
        for source, pattern in (
            (str(Path.home() / ".gitignore"), "*"),
            (".git/info/exclude", "*"),
            (".gitignore", "!*"),
        ):
            with self.subTest(source=source, pattern=pattern):
                self.assertEqual(len(problems(source, pattern)), every)
        self.assertEqual(len(list(check.check_gitignore([""], lambda _: {}))), every)

    def test_gitignore_advice_keeps_examples(self):
        advised = [p for p in check.check_gitignore([""], lambda _: {}) if "`!*.example`" in p]
        self.assertEqual(len(advised), 1)
        self.assertIn("add the line `.env.*`", advised[0])

    def test_lock_advice(self):
        cached = (
            "Error: registry.terraform.io/hashicorp/azurerm: the cached package does not match any"
            " of the checksums recorded in\nthe dependency lock file"
        )
        self.assertIn("just kit-lock", check.lock_advice(cached))
        self.assertEqual(check.lock_advice("Error: Reference to undeclared input variable"), "")

    def test_configurations(self):
        def found(files):
            return check.configurations(list(files), files.get)

        module = 'module "a" {\n  source = "%s"\n}\n'
        cases = [
            ({"main.tf": ""}, [""]),
            ({"main.tf.json": '{"module": {"a": {"source": "./m"}}}', "m/a.tf": ""}, [""]),
            ({"a/main.tf": module % "../m", "b/main.tf": "", "m/main.tf": ""}, ["a", "b"]),
            ({"main.tf": 'module "a" { source = "./m/" }', "m/main.tf": ""}, [""]),
            ({"main.tf": "# " + module.replace("\n", " ") % "./m", "m/main.tf": ""}, ["", "m"]),
            ({"main.tf": "/*\n" + module % "./m" + "*/", "m/main.tf": ""}, ["", "m"]),
            ({"main.tf": 'x = "https://a" # b\n' + module % "./m", "m/main.tf": ""}, [""]),
            ({"main.tf": module % "hashicorp/m", "m/main.tf": ""}, ["", "m"]),
            ({"main.tf": module % "../outside"}, [""]),
            ({"main.tf": "", "examples/e/main.tf": module % "../.."}, ["examples/e"]),
            (
                {
                    "c/main.tf": "",
                    "c/tests/t.tftest.hcl": module % "./tests/s",
                    "c/tests/s/m.tf": "",
                },
                ["c"],
            ),
            ({"README.md": ""}, []),
        ]
        for files, expected in cases:
            with self.subTest(files):
                self.assertEqual(found(files), expected)

    def test_locks(self):
        lock = check.TERRAFORM_LOCK
        self.assertEqual(list(check.check_locks([lock, "a/" + lock], ["", "a"])), [])
        self.assertEqual(len(list(check.check_locks([lock], ["", "a"]))), 1)
        self.assertEqual(len(list(check.check_locks([lock], []))), 1)

    def test_justfile(self):
        good = "import '.kit/kit.just'\n\ncheck: kit-check check-local\n\ncheck-local:\n"
        cases = [
            (good, 0),
            (good.replace("'", '"') + "x: # note\n", 0),
            ("# " + good, 1),
            (good.replace("import", "import?"), 1),
            (good.replace("kit-check", "kit-check-not"), 1),
            (good.replace("kit-check check-local", "check-local # kit-check"), 1),
            (good.replace("check-local:", "check-local := 'a'"), 1),
            (good.replace("check-local:", "check-local: test"), 0),
            ("", 3),
        ]
        for text, expected in cases:
            with self.subTest(text):
                self.assertEqual(len(list(check.check_justfile(text))), expected)

    def test_lefthook_in_the_root(self):
        cases = [
            ("extends:\n  - .kit/lefthook.yml\n", 0),
            ("extends: ['.kit/lefthook.yml', a.yml]\n", 0),
            ("# note\nextends:\n  # mine\n  - own.yml\n  - '.kit/lefthook.yml' # kit\n", 0),
            ("extends:\n  - own.yml\n# .kit/lefthook.yml\n", 1),
            ("pre-commit:\n  jobs:\n    - run: cat .kit/lefthook.yml\n", 1),
            ("", 1),
        ]
        for text, expected in cases:
            with self.subTest(text):
                self.assertEqual(len(list(check.check_lefthook("", text))), expected)

    def test_lefthook_for_a_folder(self):
        def job(root, command):
            return f"    - name: x\n      root: {root}\n      run: {command}\n"

        kit = "just --justfile .kit/kit.just --working-directory . kit-check"
        files, local = "uv run .kit/check.py", "just check-local"
        head = "pre-commit:\n  jobs:\n"
        cases = [
            (head + "".join(job("a/b/", run) for run in (files, kit, local)), 0),
            (head + job('"a/b"', f"{files} && {kit} && {local}"), 0),
            (head + job("a/b/", files) + job("a/b/", kit) + job("a/c/", local), 1),
            # 引数つきの呼び出しは、ファイルの検査ではない
            (head + job("a/b/", files + " fmt") + job("a/b/", f"{kit} && {local}"), 1),
            (head + job("a/", f"{files} && {kit} && {local}"), 3),
            ("", 3),
        ]
        for text, expected in cases:
            with self.subTest(text):
                self.assertEqual(len(list(check.check_lefthook("a/b", text))), expected)

    def test_kit_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            content = b"a\nb\n"
            lock = "schemaVersion: 1\ntemplates:\n"
            for template, (prefix, paths) in check.PROTECTED.items():
                if template == check.KIT:
                    part = lock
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
            # 部品だけなら、キットのファイルは求めない。キットの記録だけが消えたら落とす。
            rules.write_bytes(content)
            workflows = check.PROTECTED[check.KIT][1]
            self.assertIn("not recorded", problems(part)[0])
            for path in workflows:
                (root / path).unlink()
            self.assertEqual(problems(part), [])
            for path in workflows:
                (root / path).write_bytes(content)
            rules.unlink()
            # `--local` は記録を managed から外す。
            kept = "".join(
                line for line in lock.splitlines(True) if not line.startswith("    rules.md:")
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
