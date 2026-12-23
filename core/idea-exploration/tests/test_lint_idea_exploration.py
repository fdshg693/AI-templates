import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TEMPLATE_ROOT = Path(__file__).resolve().parents[1]
LINTER = TEMPLATE_ROOT / "lint_idea_exploration.py"
EXAMPLES = TEMPLATE_ROOT / "references"


class LintIdeaExplorationTests(unittest.TestCase):
    def run_linter(self, input_path, *options):
        return subprocess.run(
            [sys.executable, str(LINTER), *options, str(input_path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    @staticmethod
    def write_theme(root, readme):
        theme = root / "ideas" / "quick-start"
        theme.mkdir(parents=True)
        (theme / "README.md").write_text(readme, encoding="utf-8")
        return theme

    def test_theme_entry_without_candidates_is_valid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_theme(
                root,
                "# 新しい問い\n\n## 問い\n\n分かっている断片から何を探るか。\n",
            )

            result = self.run_linter(root)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_reference_examples_are_valid(self):
        result = self.run_linter(EXAMPLES, "--examples")

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_question_fails_with_file_line_and_reason(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_theme(root, "# 問いのないテーマ\n\n## 案\n")

            result = self.run_linter(root)

        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertRegex(output, re.escape("README.md") + r":\d+:")
        self.assertIn("問い", output)

    def test_broken_relative_link_fails_at_link_location(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_theme(
                root,
                "# テーマ\n\n## 問い\n\n何を探るか。\n\n## 案\n- [候補](branches/missing.md)\n",
            )

            result = self.run_linter(root)

        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertRegex(output, re.escape("README.md") + r":8:")
        self.assertIn("branches/missing.md", output)

    def test_relative_link_cannot_escape_theme(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.write_theme(
                root,
                "# テーマ\n\n## 問い\n\n何を探るか。\n\n[別テーマ](../other.md)\n",
            )
            (root / "ideas" / "other.md").write_text("# 別テーマ\n", encoding="utf-8")

            result = self.run_linter(root)

        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("README.md:7:", output)
        self.assertIn("テーマ外", output)

    def test_optional_dimensions_and_multiple_held_candidates_are_valid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            theme = self.write_theme(
                root,
                "# テーマ\n\n## 問い\n\n何を探るか。\n\n"
                "## 案\n"
                "- [候補A](branches/a.md)（保留中）\n"
                "- [候補B](branches/b.md)（保留中）\n\n"
                "## 独自の観点\n\n追加の観点は自由に記録する。\n",
            )
            branches = theme / "branches"
            branches.mkdir()
            (branches / "a.md").write_text("# 候補A\n\n状態: 保留中。\n", encoding="utf-8")
            (branches / "b.md").write_text("# 候補B\n\n確認待ちで保留する。\n", encoding="utf-8")

            result = self.run_linter(root)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_missing_input_path_fails_with_location_and_reason(self):
        with tempfile.TemporaryDirectory() as temporary:
            missing = Path(temporary) / "missing"

            result = self.run_linter(missing)

        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertRegex(output, re.escape("missing") + r":1:")
        self.assertIn("存在しない", output)


if __name__ == "__main__":
    unittest.main()
