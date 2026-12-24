import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_template_versions as ctv

TOML = """schema = 1
version = "{version}"
description = "見本"
install_to = "{name}"
sectioned = ["AGENTS.md"]
"""
CHANGELOG = "# Changelog\n\n## {version} - 2026-12-23\n\n- 変更\n"
AGENTS = "## 規約\n\n本文\n\n## 導入先固有の運用\n\n書き足す。\n"


class GlobTests(unittest.TestCase):
    def test_rules(self):
        cases = [
            ("AGENTS.md", "AGENTS.md", True),
            ("AGENTS.md", "references/AGENTS.md", False),
            ("*.md", "README.md", True),
            ("*.md", "guides/format.md", False),
            ("*", ".gitignore", True),
            ("guides/*", "guides/a/b.md", False),
            ("tests/**", "tests/test_a.py", True),
            ("tests/**", "tests/a/b.py", True),
            ("tests/**", "my-tests/a.py", False),
            ("**", "a/b/c.md", True),
            ("**/AGENTS.md", "AGENTS.md", True),
            ("**/AGENTS.md", "a/b/AGENTS.md", True),
            ("**/AGENTS.md", "a/MY-AGENTS.md", False),
            ("a/**/z.md", "a/z.md", True),
            ("a/**/z.md", "a/b/c/z.md", True),
            ("a/**/z.md", "z.md", False),
            ("a?.md", "ab.md", True),
            ("a?b.md", "a/b.md", False),
            ("study/{topic}/*", "study/{topic}/PLAN.md", True),
            ("a.md", "abmd", False),
            ("agents.md", "AGENTS.md", False),
        ]
        for pattern, path, expected in cases:
            with self.subTest(pattern=pattern, path=path):
                self.assertIs(ctv.matches(path, [pattern]), expected)


class RepoCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.core = self.root / "core"
        # A hook environment would point git at the real repository.
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        patcher = mock.patch.dict(os.environ, clean, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.add_template("alpha")

    def write(self, path, text):
        target = self.core / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")

    def add_template(self, name, version="1.0.0", extra=""):
        self.write(f"{name}/README.md", f"# {name}\n")
        self.write(f"{name}/AGENTS.md", AGENTS)
        self.write(f"{name}/guides/use.md", "# 使い方\n")
        self.write(f"{name}/tests/test_x.py", "")
        self.declare(name, version, extra)

    def declare(self, name="alpha", version="1.0.0", extra=""):
        self.write(f"{name}/template.toml", TOML.format(name=name, version=version) + extra)
        self.write(f"{name}/CHANGELOG.md", CHANGELOG.format(version=version))

    def run_check(self, *argv):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = ctv.main(list(argv), core=self.core)
        return code, output.getvalue()

    def assert_fails(self, message, *argv):
        code, output = self.run_check(*argv)
        self.assertEqual(code, 1, output)
        self.assertIn(message, output)

    def assert_passes(self, *argv):
        code, output = self.run_check(*argv)
        self.assertEqual(code, 0, output)


class DeclarationTests(RepoCase):
    def test_valid(self):
        self.add_template("beta")
        self.declare(
            extra='exclude = ["tests/**"]\nafter_install = "案内"\n'
            '[[extra]]\nfrom = "guides/use.md"\nto = "use.md"\n'
            '[[includes]]\ntemplate = "beta"\nto = "planning"\n'
        )
        self.assert_passes()

    def test_missing_declaration(self):
        (self.core / "alpha/template.toml").unlink()
        self.assert_fails("template.toml:1: 宣言がない")

    def test_broken_toml(self):
        self.write("alpha/template.toml", "schema = \n")
        self.assert_fails("TOML として読めない")

    def test_missing_unknown_and_mistyped_keys(self):
        self.write("alpha/template.toml", 'schema = 2\nversion = "1.0.0"\nseeds = []\nseed = "a"\n')
        for message in ("`install_to` がない", "`seeds`", "`schema` は 1", "`seed` は文字列の配列"):
            self.assert_fails(message)

    def test_bundle(self):
        self.declare(extra='[bundle]\nskills = ["a", "b"]\ntools = ["c"]\n')
        self.assert_passes()
        for body, message in (
            ("", "のどれかを書く"),
            ('agents = ["a"]\n', "知らないキー `agents`"),
            ('skills = "a"\n', "`skills` は名前の配列"),
            ("hooks = []\n", "`hooks` は名前の配列"),
            ('tools = [" a"]\n', "`tools` は名前の配列"),
            ('skills = ["a", "a"]\n', "同じ名前が 2 回"),
        ):
            with self.subTest(body=body):
                self.declare(extra=f"[bundle]\n{body}")
                self.assert_fails("template.toml:6: ")
                self.assert_fails(message)

    def test_version_format(self):
        for version in ("1.0", "1.0.0-beta", "01.0.0", "v1.0.0"):
            with self.subTest(version=version):
                self.declare(version=version)
                self.assert_fails("X.Y.Z")

    def test_unsafe_paths(self):
        for value in ("../x", "/x", "C:/x", "a\\\\b", "a//b"):
            with self.subTest(value=value):
                text = TOML.format(name=value, version="1.0.0")
                self.write("alpha/template.toml", text)
                self.assert_fails("`install_to`")

    def test_missing_source(self):
        self.declare(extra='source = "nowhere"\n')
        self.assert_fails("`source` のフォルダ")

    def test_unmatched_glob(self):
        self.declare(extra='seed = ["nothing/**"]\n')
        self.assert_fails("`nothing/**` に当たるファイルがない")

    def test_root_readme_is_never_distributed(self):
        self.declare(extra='seed = ["README.md"]\n')
        self.assert_fails("`README.md` に当たるファイルがない")

    def test_glob_with_embedded_double_star(self):
        self.declare(extra='seed = ["gui**/use.md"]\n')
        self.assert_fails("`**` は")

    def test_file_in_two_kinds(self):
        self.declare(extra='seed = ["AGENTS.md"]\n')
        self.assert_fails("`sectioned` と `seed` の両方")

    def test_section_must_be_single_and_last(self):
        for text in ("## 規約\n", AGENTS + "\n## 後ろ\n", AGENTS + "\n" + AGENTS):
            with self.subTest(text=text):
                self.write("alpha/AGENTS.md", text)
                self.assert_fails("## 導入先固有の運用")

    def test_heading_in_code_fence_is_ignored(self):
        self.write("alpha/AGENTS.md", AGENTS + "\n```md\n## 例\n```\n\n### 小見出し\n")
        self.assert_passes()

    def test_extra_and_includes_targets(self):
        self.declare(extra='[[extra]]\nfrom = "none.md"\nto = "x.md"\n')
        self.assert_fails("`none.md`")
        self.declare(extra='[[extra]]\nfrom = "guides/use.md"\nto = "AGENTS.md"\n')
        self.assert_fails("置き先 `AGENTS.md` が重なる")
        self.declare(extra='[[includes]]\ntemplate = "none"\nto = "x"\n')
        self.assert_fails("core/none")

    def test_changelog(self):
        self.write("alpha/CHANGELOG.md", CHANGELOG.format(version="0.9.0"))
        self.assert_fails("先頭の版 0.9.0")
        self.write("alpha/CHANGELOG.md", "# Changelog\n\n## Unreleased\n")
        self.assert_fails("## X.Y.Z - YYYY-MM-DD")
        (self.core / "alpha/CHANGELOG.md").unlink()
        self.assert_fails("CHANGELOG.md:1: ファイルがない")

    def test_major_needs_migration_section(self):
        self.declare(version="2.0.0")
        old = "\n## 1.0.0 - 2026-12-01\n\n- 最初の版\n"
        new = CHANGELOG.format(version="2.0.0")
        self.write("alpha/CHANGELOG.md", new + old)
        self.assert_fails("### 導入先の作業")
        self.write("alpha/CHANGELOG.md", new + "\n### 導入先の作業\n\n- 移行\n" + old)
        self.assert_passes()


class StagedTests(RepoCase):
    def setUp(self):
        super().setUp()
        self.declare(extra='exclude = ["tests/**"]\n')
        self.git("init", "-q")
        self.commit()

    def git(self, *args):
        config = ["-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "core.hooksPath="]
        subprocess.run(["git", *config, *args], cwd=self.root, check=True, capture_output=True)

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def stage(self, path, text):
        self.write(path, text)
        self.git("add", "-A")

    def test_guide_change_needs_bump(self):
        self.stage("alpha/guides/use.md", "# 変更\n")
        self.assert_fails("alpha/guides/use.md", "--staged")
        self.assert_passes()
        self.declare(version="1.0.1", extra='exclude = ["tests/**"]\n')
        self.assert_fails("alpha/guides/use.md", "--staged")  # bump is not staged yet
        self.git("add", "-A")
        self.assert_passes("--staged")

    def test_bundle_change_needs_bump(self):
        bundle = 'exclude = ["tests/**"]\n[bundle]\nskills = ["a"]\n'
        self.declare(extra=bundle)
        self.git("add", "-A")
        self.assert_fails("alpha/template.toml", "--staged")
        self.declare(version="1.1.0", extra=bundle)
        self.git("add", "-A")
        self.assert_passes("--staged")

    def test_deleted_and_added_files_need_bump(self):
        (self.core / "alpha/guides/use.md").unlink()
        self.git("add", "-A")
        self.assert_fails("alpha/guides/use.md", "--staged")
        self.git("reset", "-q", "--hard")
        self.stage("alpha/guides/日本語.md", "# 追加\n")
        self.assert_fails("alpha/guides/日本語.md", "--staged")

    def test_undistributed_changes_need_no_bump(self):
        self.write("alpha/README.md", "# 変更\n")
        self.write("alpha/CHANGELOG.md", CHANGELOG.format(version="1.0.0") + "- 追記\n")
        self.stage("alpha/tests/test_x.py", "x = 1\n")
        self.assert_passes("--staged")

    def test_newly_excluded_file_needs_bump(self):
        self.declare(extra='exclude = ["tests/**", "guides/**"]\n')
        self.git("add", "-A")
        self.assert_fails("alpha/template.toml", "--staged")

    def test_comment_in_declaration_needs_no_bump(self):
        self.declare(extra='exclude = ["tests/**"]\n# メモ\n')
        self.git("add", "-A")
        self.assert_passes("--staged")

    def test_version_must_not_go_down(self):
        self.declare(version="0.9.0", extra='exclude = ["tests/**"]\n')
        self.git("add", "-A")
        self.assert_fails("1.0.0 より下がっている", "--staged")

    def test_new_template_is_skipped(self):
        self.add_template("beta")
        self.git("add", "-A")
        self.assert_passes("--staged")

    def test_included_template_change_does_not_affect_parent(self):
        self.add_template("beta", extra='[[includes]]\ntemplate = "alpha"\nto = "planning"\n')
        self.commit()
        self.declare(version="1.0.1", extra='exclude = ["tests/**"]\n')
        self.stage("alpha/guides/use.md", "# 変更\n")
        self.assert_passes("--staged")


if __name__ == "__main__":
    unittest.main()
