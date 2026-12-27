import contextlib
import importlib.util
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE / "plans"))

import lint_plans as lp

OVERVIEW_BODY = "\n".join(f"## {name}\n\n本文\n" for name in lp.REQUIRED_SECTIONS["overview"])
MEMO = """## 中断メモ

- **済んだこと**: a（`a1b2c3d`）
- **残り**: b
- **次にやること**: c
- **再開条件**: なし
"""


def frontmatter(status, steps, extra=""):
    lines = "".join(f"  {key}: {state}\n" for key, state in steps.items())
    return f"---\ntype: Plan\nstatus: {status}\n{extra}steps: # 上から実行順\n{lines}---\n\n"


def step(units="- [ ] a\n", extra="", kind="implementation"):
    names = [n for n in lp.REQUIRED_SECTIONS[kind] if n != "作業単位"]
    body = "\n".join(f"## {name}\n\n本文\n" for name in names)
    if units is not None:
        body += f"\n## 作業単位\n\n{units}"
    return f"---\ntype: Plan Step\n---\n\n# Step\n\n{body}\n{extra}"


def wrap_up(report="", completion=""):
    return (
        "---\ntype: Plan Step\n---\n\n# 最後\n\n"
        f"## 報告事項\n\n{report}\n## 完了記録\n\n{completion}"
    )


def single(status, steps, report="", completion="", extra=""):
    names = [n for n in lp.REQUIRED_SECTIONS["single"] if n not in ("報告事項", "完了記録")]
    body = "\n".join(f"## {name}\n\n本文\n" for name in names)
    return (
        frontmatter(status, steps)
        + f"{body}\n{extra}\n## 報告事項\n\n{report}\n## 完了記録\n\n{completion}"
    )


class PlansCase(unittest.TestCase):
    git = False

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.repo = Path(temporary.name).resolve()
        self.root = self.repo / "plans"
        self.root.mkdir()
        # A hook environment would point git at the real repository.
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        clean["GIT_CEILING_DIRECTORIES"] = str(self.repo.parent)
        patcher = mock.patch.dict(os.environ, clean, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        if self.git:
            self.run_git("init", "-q")

    def run_git(self, *args):
        config = [
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.com",
            "-c",
            "core.autocrlf=false",
        ]
        subprocess.run(["git", *config, *args], cwd=self.repo, check=True, capture_output=True)

    def commit(self):
        self.run_git("add", "-A")
        self.run_git("commit", "-qm", "x")

    def write(self, path, text):
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")

    def folder(self, name="foo", status="ready", api="todo", last="todo", extra="", body=""):
        """A valid folder plan with one implementation step and the last step."""
        steps = {"01-api": api, "99-wrap-up": last}
        self.write(
            f"{name}/00-overview.md", frontmatter(status, steps, extra) + OVERVIEW_BODY + body
        )
        units = {"done": "- [x] a\n"}.get(api, "- [ ] a\n")
        self.write(f"{name}/01-api.md", step(units, MEMO if api == "paused" else ""))
        closed = last in ("paused", "done")
        self.write(f"{name}/99-wrap-up.md", wrap_up(*(("なし\n", "済\n") if closed else ())))

    def lint(self, *argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = lp.main([str(self.root), *map(str, argv)])
        return code, output.getvalue()

    def assert_clean(self, *argv):
        code, output = self.lint("--strict", *argv)
        self.assertEqual(code, 0, output)

    def assert_error(self, message, *argv):
        code, output = self.lint(*argv)
        errors = [line for line in output.splitlines() if line.startswith("error")]
        self.assertTrue(any(message in line for line in errors), output)
        self.assertEqual(code, 1)

    def assert_warns(self, message, *argv):
        code, output = self.lint(*argv)
        warnings = [line for line in output.splitlines() if line.startswith("warn")]
        self.assertTrue(any(message in line for line in warnings), output)
        self.assertEqual(code, 0, output)

    def assert_silent(self, message, *argv):
        self.assertNotIn(message, self.lint(*argv)[1])


class ParserTests(unittest.TestCase):
    def test_nested_values_lists_and_comments(self):
        fm = lp.parse_frontmatter(
            "---\ntype: Plan\nsteps: # 順\n  # 途中\n  01-a: done\n  04-b: todo # 後\n  01-a: todo\n"
            "depends_on:\n  - ../x.md # 条件: 済\nthread: t\n---\n"
        )
        self.assertEqual(fm.steps, {"01-a": "done", "04-b": "todo"})
        self.assertEqual(fm.line("steps.04-b"), 6)
        self.assertEqual(fm.duplicates, [("steps", "01-a", 7)])
        self.assertEqual(fm["depends_on"], ["../x.md"])
        self.assertEqual(fm["thread"], "t")

    def test_threads_linter_reads_plans_with_steps(self):
        spec = importlib.util.spec_from_file_location("lt", CORE / "threads/lint_threads.py")
        lint_threads = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lint_threads)
        fm = lint_threads.parse_frontmatter(
            "---\ntype: Plan\nstatus: ready\nsteps:\n  01-a: todo\nthread: t\n---\n"
        )
        self.assertEqual((fm["status"], fm["thread"]), ("ready", "t"))


class StepsTests(PlansCase):
    def overview(self, status, steps):
        self.write("foo/00-overview.md", frontmatter(status, steps) + OVERVIEW_BODY)

    def test_valid_states(self):
        for status, api, last in (
            ("ready", "todo", "todo"),
            ("implementing-started", "in-progress", "todo"),
            ("implementing-started", "paused", "todo"),
        ):
            with self.subTest(status=status, api=api):
                self.folder(status=status, api=api, last=last)
                self.assert_clean()

    def test_missing_steps(self):
        self.folder()
        text = "---\ntype: Plan\nstatus: {}\n---\n\n" + OVERVIEW_BODY
        self.write("foo/00-overview.md", text.format("ready"))
        self.assert_error("`steps:` が無い")
        self.write("foo/00-overview.md", text.format("planning-research"))
        self.assert_clean()

    def test_bad_value_is_reported_even_while_planning(self):
        self.folder()
        for status in ("planning-breakdown", "ready"):
            with self.subTest(status=status):
                self.overview(status, {"01-api": "doing", "99-wrap-up": "todo"})
                self.assert_error("00-overview.md:5: steps の値が不正: 01-api")

    def test_empty_status_is_an_error_not_a_crash(self):
        self.folder(status="")
        self.assert_error("status が不正")

    def test_duplicate_key(self):
        self.folder(extra="")
        path = self.root / "foo/00-overview.md"
        text = path.read_text(encoding="utf-8")
        self.write("foo/00-overview.md", text.replace("  99-", "  01-api: todo\n  99-", 1))
        self.assert_error("steps のキーが重複: 01-api")

    def test_keys_match_files(self):
        self.folder()
        self.overview("ready", {"02-form": "todo", "99-wrap-up": "todo"})
        self.assert_error("02-form.md が無い")
        self.assert_error("01-api.md が steps に無い")

    def test_last_step(self):
        self.folder()
        self.overview("ready", {"99-wrap-up": "todo", "01-api": "todo"})
        self.assert_error("steps の最後は `99-wrap-up`")
        self.write("bar.md", single("ready", {"implement": "todo"}))
        self.assert_error("steps の最後は `wrap-up`")

    def test_status_mismatch(self):
        for status, api, last, expected in (
            ("implementing-started", "todo", "todo", "ready"),
            ("ready", "in-progress", "todo", "implementing-started"),
            ("implementing-started", "done", "todo", "implementing-in-progress"),
            ("implementing-in-progress", "done", "done", "implementing-done"),
        ):
            with self.subTest(expected=expected):
                self.folder(status=status, api=api, last=last)
                self.assert_error(f"steps からは {expected}")

    def test_last_step_starts_after_the_others(self):
        self.folder(status="implementing-started", api="in-progress", last="in-progress")
        self.assert_error("ほかに done でないステップがあるのに")

    def test_old_format_says_where_to_move(self):
        self.folder(body="\n## 実装ステータス\n\n- [ ] a\n")
        self.assert_error("`## 実装ステータス` は廃止した")
        for old, new in (
            ("implementing-done", "done"),
            ("implementing-started", "in-progress"),
            ("ready", "todo"),
        ):
            with self.subTest(old=old):
                text = step().replace("type: Plan Step\n", f"type: Plan Step\nstatus: {old}\n")
                self.write("foo/01-api.md", text)
                self.assert_error("01-api.md:3: Plan Step に `status` は書かない")
                self.assert_error(f"`01-api: {new}`")


class SectionTests(PlansCase):
    def test_required_sections(self):
        self.folder()
        self.write("foo/01-api.md", step(units=None))
        self.write("foo/99-wrap-up.md", "---\ntype: Plan Step\n---\n")
        self.assert_error("必須の節 `## 作業単位`")
        self.assert_error("必須の節 `## 報告事項`")
        self.folder(status="planning-breakdown")
        self.write("foo/01-api.md", "---\ntype: Plan Step\n---\n")
        self.assert_clean()

    def test_done_step_needs_no_units(self):
        self.folder(status="implementing-in-progress", api="done")
        self.write("foo/01-api.md", step(units=None, kind="research"))
        self.assert_silent("作業単位")

    def test_units_agree_with_state(self):
        for status, api, units, message in (
            ("implementing-in-progress", "done", "- [x] a\n- [ ] b\n", "done だが"),
            ("ready", "todo", "- [x] a\n", "todo だが"),
            ("implementing-started", "in-progress", "Step 1 の後に決める\n", "項目が無い"),
        ):
            with self.subTest(api=api):
                self.folder(status=status, api=api)
                self.write("foo/01-api.md", step(units))
                self.assert_error(message)

    def test_units_in_code_blocks_and_other_sections_do_not_count(self):
        self.folder(status="implementing-in-progress", api="done")
        fenced = "- [x] a\n\n````markdown\n```\n- [ ] b\n```\n- [ ] c\n````\n"
        self.write("foo/01-api.md", step(fenced, "## 検証\n\n- [ ] d\n"))
        self.assert_silent("未チェック")

    def test_too_many_units(self):
        self.folder()
        self.write("foo/01-api.md", step("- [ ] a\n" * 5))
        self.assert_clean()
        self.write("foo/01-api.md", step("- [ ] a\n" * 6))
        self.assert_warns("6 項目")

    def test_memo(self):
        self.folder(status="implementing-started", api="paused")
        self.write("foo/01-api.md", step())
        self.assert_error("`## 中断メモ` が無い")
        self.write("foo/01-api.md", step(extra=MEMO.replace("**残り**: b", "**残り**:")))
        self.assert_error("「残り」が空")
        self.write("foo/01-api.md", step(extra=MEMO.replace("- **残り**: b\n", "")))
        self.assert_error("「残り」が無い")
        self.write("foo/01-api.md", step(extra=MEMO.replace("**: b", "**:\n  - b")))
        self.assert_clean()
        self.folder()
        self.write("foo/01-api.md", step(extra=MEMO))
        self.assert_error("paused でないのに")

    def test_memo_in_single_plan(self):
        steps = {"implement": "paused", "wrap-up": "todo"}
        self.write("foo.md", single("implementing-started", steps))
        self.assert_error("`## 中断メモ` が無い")
        self.write("foo.md", single("implementing-started", steps, extra=MEMO))
        self.assert_clean()
        steps = {"implement": "done", "wrap-up": "paused"}
        self.write("foo.md", single("implementing-in-progress", steps, "なし\n", "済\n"))
        self.assert_silent("中断メモ")

    def test_report_destination(self):
        self.folder()
        self.write("foo/99-wrap-up.md", wrap_up("- [x] a\n"))
        self.assert_error("`→ 行き先` が無い")
        self.write("foo/99-wrap-up.md", wrap_up("- [x] a →\n"))
        self.assert_error("`→ 行き先` が無い")
        self.write("foo/99-wrap-up.md", wrap_up("- [x] a\n  → 報告のみ\n- [ ] b\n"))
        self.assert_clean()

    def test_report_links(self):
        self.folder()
        report = "- [x] a → 別のプランへ: [bar](../bar.md#x)、[web](https://example.com/x)\n"
        self.write("foo/99-wrap-up.md", wrap_up(report))
        self.assert_error("リンクが切れている: ../bar.md")
        self.assert_warns("リンクが切れている: ../bar.md", "--examples")
        self.write("bar.md", single("ready", {"implement": "todo", "wrap-up": "todo"}))
        self.assert_clean()

    def test_closing_needs_report_and_completion(self):
        for last, status in (
            ("paused", "implementing-in-progress"),
            ("done", "implementing-done"),
        ):
            with self.subTest(last=last):
                self.folder(status=status, api="done", last=last)
                self.assertEqual(self.lint()[0], 0)
                self.write("foo/99-wrap-up.md", wrap_up("- [ ] a\n", "<!-- 後で -->\n"))
                self.assert_error("報告事項に未チェックがある")
                self.assert_error("`## 完了記録` が空")
                self.write("foo/99-wrap-up.md", wrap_up("", "済\n"))
                self.assert_error("`## 報告事項` が空")

    def test_replans(self):
        for item, message in (
            ("- 2026-12-24 分けた。組み替え前: `a1b2c3d`", None),
            ("- 分けた（2026-12-24）。組み替え前: `a1b2c3d`", "日付"),
            ("- 2026-12-24 分けた", "hash"),
        ):
            with self.subTest(item=item):
                self.folder(body=f"\n## 組み替えの記録\n\n{item}\n")
                self.assert_error(message) if message else self.assert_clean()


class LeftoverTests(PlansCase):
    def test_report_pending(self):
        for last, message in (
            ("todo", "報告が残っている"),
            ("in-progress", "報告が残っている"),
            ("paused", "返事待ち"),
        ):
            with self.subTest(last=last):
                self.folder(status="implementing-in-progress", api="done", last=last)
                self.assert_warns(message)
                self.assert_clean("--examples")

    def test_finished_plan_remains(self):
        self.folder(status="implementing-done", api="done", last="done")
        self.folder("bar", body="\n[foo](../foo/01-api.md)\n")
        self.assert_warns("完了したプランが残っている")
        line = len((self.root / "bar/00-overview.md").read_text(encoding="utf-8").splitlines())
        self.assert_warns(f"参照: {self.root / 'bar/00-overview.md'}:{line}")
        self.assert_clean("--examples")
        self.folder(status="implementing-done", api="done", last="done", extra="thread: t\n")
        self.assert_clean()

    def test_progress_and_snapshot(self):
        self.folder()
        self.write("foo/progress/01-raw.md", "# 応答例\n\n```\n# 残り\n```\n\n## 調査の残し方\n")
        self.assert_clean()
        self.write("foo/progress/01-raw.md", "# メモ\n\n### 残る課題\n")
        self.assert_warns("01-raw.md:3: 「残る課題」")
        self.write("foo/snapshot/00-overview.md", "x")
        self.assert_warns("snapshot/ は廃止した")


class DependencyTests(PlansCase):
    def link(self, a_extra, b_extra):
        self.folder("a", extra=a_extra)
        self.folder("b", extra=b_extra)

    def test_pairs_and_cycles(self):
        a = "order: 1/2\nblocks:\n  - ../b/00-overview.md\n"
        b = "order: 2/2\ndepends_on:\n  - ../a/00-overview.md\n"
        self.link(a, b)
        self.assert_clean()
        self.link("", b)
        self.assert_error("片側宣言")
        self.link(
            a + "depends_on:\n  - ../b/00-overview.md\n",
            b + "blocks:\n  - ../a/00-overview.md\n",
        )
        self.assert_error("depends_on が循環: a -> b -> a")
        # Both members of the cycle see it, whichever one the search started from.
        for name in ("a", "b"):
            self.assert_error("循環", "--only", self.root / name / "01-api.md")


class OnlyTests(PlansCase):
    def test_reports_only_the_given_plans(self):
        self.folder("good")
        self.folder("bad", status="broken")
        self.assert_error("status が不正", "--only", self.root / "bad/01-api.md")
        self.assert_clean("--only", self.root / "good/01-api.md")
        self.assert_clean("--only")

    def test_ignores_paths_outside_plans(self):
        self.folder("bad", status="broken")
        self.write("guides/a.md", "x")
        self.write("AGENTS.md", "x")
        paths = ("guides/a.md", "AGENTS.md", "lint_plans.py", "../README.md")
        self.assert_clean("--only", *(self.root / p for p in paths))

    def test_missing_target_reports_the_plans_pointing_at_it(self):
        self.folder("b", extra="order: 2/2\ndepends_on:\n  - ../a/00-overview.md\n")
        self.assert_error("参照先が見つからない", "--only", self.root / "a/00-overview.md")
        self.assert_error("参照先が見つからない", "--only", self.root / "a/01-api.md")
        self.assert_clean("--only", self.root / "c.md")


class GitTests(PlansCase):
    git = True

    def test_first_version_must_be_tracked(self):
        message = "git に追跡されていない"
        self.folder()
        self.assert_silent(message)
        self.folder(status="implementing-started", api="in-progress")
        self.assert_error(message)
        self.assert_clean("--examples")
        self.run_git("add", "plans/foo/00-overview.md")
        # The hook of another repository must not redirect git.
        with mock.patch.dict(os.environ, {"GIT_DIR": "nowhere", "GIT_INDEX_FILE": "nowhere"}):
            self.assert_clean()

    def test_single_plan_must_be_tracked(self):
        steps = {"implement": "in-progress", "wrap-up": "todo"}
        self.write("foo.md", single("implementing-started", steps))
        self.assert_error("git に追跡されていない")

    def test_deleted_before_report(self):
        message = "報告が済んでいないプラン"
        files = [self.root / "foo" / f for f in ("00-overview.md", "01-api.md", "99-wrap-up.md")]
        for status, api, last, warned in (
            ("ready", "todo", "todo", True),
            ("implementing-in-progress", "done", "paused", False),
        ):
            with self.subTest(last=last):
                self.folder(status=status, api=api, last=last)
                self.commit()
                for file in files:
                    file.unlink()
                if warned:
                    self.assert_warns(message, "--only", *files)
                    self.assert_warns(message, "--only", files[1])
                else:
                    self.assert_clean("--only", *files)

    def test_conversion_to_folder_is_not_a_deletion(self):
        self.write("foo.md", single("ready", {"implement": "todo", "wrap-up": "todo"}))
        self.commit()
        (self.root / "foo.md").unlink()
        self.assert_warns("報告が済んでいないプラン", "--only", self.root / "foo.md")
        self.folder()
        self.assert_clean("--only", self.root / "foo.md", self.root / "foo/00-overview.md")


class DefaultFolderTests(PlansCase):
    def test_default_folder_is_the_one_of_the_script(self):
        self.write("a.md", "本文\n")  # no frontmatter: an error that shows the path
        script = self.root / "lint_plans.py"
        script.write_bytes((CORE / "plans/lint_plans.py").read_bytes())
        elsewhere = self.repo / "other"
        elsewhere.mkdir()
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        for cwd, shown in ((self.repo, Path("plans/a.md")), (elsewhere, self.root / "a.md")):
            with self.subTest(cwd=cwd):
                result = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=cwd,
                    env=env,
                    capture_output=True,
                    encoding="utf-8",
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(f"error: {shown}:", result.stdout)


class ExampleTests(unittest.TestCase):
    def test_examples_need_a_folder(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
            lp.main(["--examples"])
        self.assertEqual(caught.exception.code, 2)

    def test_bundled_examples_have_no_errors(self):
        for folder in ("plans/references", "threads/references/planning"):
            with self.subTest(folder):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = lp.main(["--examples", str(CORE / folder)])
                self.assertEqual(code, 0, output.getvalue())
                self.assertIn("checked 2 plan(s)", output.getvalue())


if __name__ == "__main__":
    unittest.main()
