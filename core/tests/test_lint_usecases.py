import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

CORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE / "usecases"))

import lint_usecases as lu

HEADER = "| パターン | 重要度 | 対応度 | 根拠 | 足りないこと |\n| --- | --- | --- | --- | --- |\n"
GOOD = "| ふつうの場合 | 高 | `十分` | 動作: 試した | なし |\n"


def case(title="予約する", rows=GOOD, reason="重要度の理由: 毎日使う。\n\n", header=HEADER):
    return f"## {title}\n\n利用者が、目的を達成できる。\n\n{reason}{header}{rows}\n"


def target(*cases, intro="利用者は社員。範囲は予約の画面。\n\n", rest=""):
    return f"# 予約\n\n{intro}{''.join(cases) or case()}{rest}"


class UsecasesCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "usecases"
        self.root.mkdir()
        self.write("AGENTS.md", "# 入口\n")
        self.write("CLAUDE.md", "@./AGENTS.md\n")

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        return path

    def run_main(self, *options):
        out = io.StringIO()
        with (
            mock.patch.object(sys, "argv", ["lint", str(self.root), *options]),
            contextlib.redirect_stdout(out),
        ):
            code = lu.main()
        return code, out.getvalue()

    def lint(self, text, name="booking.md"):
        """Check one record with an up-to-date overview, so only its own problems remain."""
        self.write(name, text)
        self.run_main("--write")
        return self.run_main()

    def assert_error(self, text, message):
        code, out = self.lint(text)
        self.assertEqual(code, 1, out)
        self.assertRegex(out, rf"error: usecases/booking\.md:\d+: .*{message}")


class RecordTests(UsecasesCase):
    def test_valid_record_passes(self):
        code, out = self.lint(target())
        self.assertEqual(code, 0, out)
        self.assertIn("1 targets, 1 use cases, 1 patterns checked, 0 errors, 0 warnings", out)

    def test_every_support_value_passes(self):
        rows = (
            GOOD
            + "| a | 高 | `一部` | 文書: 読んだ | 手間が要る |\n"
            + "| b | 中 | `未対応` | 利用: 見た | できない |\n"
            + "| c | 低 | `対象外` | なし | 別の道具で足りる |\n"
            + "| d | 高 | `未確認` | なし | 動かしていない |\n"
        )
        code, out = self.lint(target(case(rows=rows)))
        self.assertEqual(code, 0, out)

    def test_rejected_rows(self):
        rows = {
            "重要度は": "| a | 最高 | `十分` | 動作: 試した | なし |\n",
            "対応度は": "| a | 高 | `完了` | 動作: 試した | なし |\n",
            "`十分` の根拠": "| a | 高 | `十分` | 文書: 読んだ | なし |\n",
            "`一部` の根拠": "| a | 高 | `一部` | なし | 手間が要る |\n",
            "根拠は": "| a | 高 | `一部` | 試した | 手間が要る |\n",
            "`未対応` なら": "| a | 高 | `未対応` | 動作: 試した | なし |\n",
            "`対象外` なら": "| a | 低 | `対象外` | なし | |\n",
            "`十分` なら": "| a | 高 | `十分` | 動作: 試した | 少し遅い |\n",
            "パターンが空": "| | 高 | `十分` | 動作: 試した | なし |\n",
            "列の数": "| a | 高 | `十分` | 動作: 試した |\n",
            "が重複": GOOD + GOOD,
        }
        for message, row in rows.items():
            with self.subTest(message):
                self.assert_error(target(case(rows=row)), message)

    def test_evidence_kind_needs_content(self):
        self.assert_error(target(case(rows="| a | 高 | `十分` | 動作: | なし |\n")), "根拠は")

    def test_escaped_pipe_stays_in_the_cell(self):
        code, out = self.lint(
            target(case(rows="| `a \\| b` で絞る | 高 | `一部` | 動作: 試した | 遅い |\n"))
        )
        self.assertEqual(code, 0, out)
        overview = (self.root / "OVERVIEW.md").read_text(encoding="utf-8")
        self.assertIn("`a \\| b` で絞る", overview)

    def test_structure(self):
        tests = {
            "見出しが重複": target(case(), case()),
            "重要度の理由": target(case(reason="")),
            "表の列は": target(case(header=HEADER.replace("根拠", "証拠"))),
            "表が無い": target("## 予約する\n\n重要度の理由: 毎日。\n"),
            "行が無い": target(case(rows="")),
            "利用者と範囲": target(intro=""),
            "最後の節": target("## まだ書いていないユースケース\n\n- a\n\n", case()),
            "ユースケースの節が無い": "# 予約\n\n利用者は社員。\n",
            "見出しが無い": "利用者は社員。\n\n" + case(),
        }
        for message, text in tests.items():
            with self.subTest(message):
                self.assert_error(text, message)

    def test_second_table_is_an_error(self):
        self.assert_error(target(case(rows=GOOD + "\n" + HEADER + GOOD)), "表は 1 つ")

    def test_unwritten_section_and_code_blocks_are_not_records(self):
        rest = "## まだ書いていないユースケース\n\n- 取り消す\n\n```markdown\n## 予約する\n```\n"
        code, out = self.lint(target(rest=rest))
        self.assertEqual(code, 0, out)

    def test_date_is_a_warning(self):
        text = target(case(rows=GOOD.replace("試した", "2026-12-28 に試した")))
        code, out = self.lint(text)
        self.assertEqual(code, 0, out)
        self.assertIn("warning: usecases/booking.md:", out)
        self.assertEqual(self.run_main("--strict")[0], 1)

    def test_file_name_and_place(self):
        code, out = self.lint(target(), name="Booking_App.md")
        self.assertEqual(code, 1)
        self.assertIn("ファイル名は", out)
        (self.root / "Booking_App.md").unlink()
        code, out = self.lint(target(), name="web/booking.md")
        self.assertEqual(code, 1)
        self.assertIn("フォルダの直下", out)


class LinkTests(UsecasesCase):
    def test_link_outside_the_folder_is_allowed_only_when_it_exists(self):
        text = target(case(rows=GOOD.replace("試した", "[test](../tests/a.py)")))
        self.assert_error(text, "リンク切れ")
        (self.root.parent / "tests").mkdir()
        (self.root.parent / "tests" / "a.py").write_text("", encoding="utf-8")
        self.assertEqual(self.lint(text)[0], 0)
        code, out = self.run_main("--examples")
        self.assertEqual(code, 1)
        self.assertIn("フォルダ外へのリンク", out)


class OverviewTests(UsecasesCase):
    def overview(self):
        return (self.root / "OVERVIEW.md").read_text(encoding="utf-8")

    def test_missing_overview_is_an_error_and_write_creates_it(self):
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertIn("--write", out)
        self.assertEqual(self.run_main("--write")[0], 0)
        self.assertEqual(self.run_main()[0], 0)

    def test_stale_overview_is_an_error(self):
        self.lint(target())
        self.write("booking.md", target(case(rows=GOOD.replace("高", "中"))))
        code, out = self.run_main()
        self.assertEqual(code, 1)
        self.assertRegex(out, r"error: usecases/OVERVIEW\.md:\d+: ")
        self.run_main("--write")
        self.assertEqual(self.run_main()[0], 0)

    def test_removed_or_added_line_is_stale(self):
        self.lint(target())
        good = self.overview()
        self.write("OVERVIEW.md", good + "\nメモ\n")
        self.assertEqual(self.run_main()[0], 1)
        self.write("OVERVIEW.md", good.rsplit("\n\n", 1)[0] + "\n")
        self.assertEqual(self.run_main()[0], 1)

    def test_formatting_is_not_stale_and_is_kept_by_write(self):
        self.lint(target(case(rows=GOOD.replace("`十分`", "`未対応`").replace("なし", "無い"))))
        formatted = self.overview().replace("| --- |", "| :------- |").replace(" | ", "    | ")
        self.write("OVERVIEW.md", formatted + "\n")
        code, out = self.run_main()
        self.assertEqual(code, 0, out)
        self.run_main("--write")
        self.assertEqual(self.overview(), formatted + "\n")

    def test_candidates_are_high_rows_in_order(self):
        rows = (
            GOOD
            + "| r1 | 高 | `未確認` | なし | 見ていない |\n"
            + "| r2 | 高 | `一部` | 動作: 試した | 手間 |\n"
            + "| r3 | 高 | `未対応` | 動作: 試した | 無い |\n"
            + "| r4 | 中 | `未対応` | 動作: 試した | 無い |\n"
            + "| r5 | 高 | `対象外` | なし | 作らない |\n"
        )
        self.lint(target(case(rows=rows)))
        candidates = self.overview().split("## 改善の候補")[1]
        self.assertRegex(candidates, r"(?s)r3.*r2.*r1")
        for name in ("ふつうの場合", "r4", "r5"):
            self.assertNotIn(name, candidates)
        self.assertIn("| 高 | 1 | 1 | 1 | 1 | 1 |", self.overview())

    def test_reasons_of_candidates_are_listed_once_below_the_table(self):
        low = "| r1 | 高 | `一部` | 動作: 試した | 手間 |\n| r2 | 高 | `未対応` | 動作: 試した | 無い |\n"
        self.lint(
            target(
                case("探す", rows=low, reason="重要度の理由: 毎日使う。\n困ると止まる。\n\n"),
                case("消す", reason="重要度の理由: 候補が無い節。\n\n"),
            )
        )
        reasons = self.overview().split("### 候補の重要度の理由")[1]
        self.assertEqual(reasons.strip(), "- booking「探す」: 毎日使う。 困ると止まる。")

    def test_changed_reason_is_stale(self):
        rows = GOOD.replace("`十分`", "`一部`").replace("なし", "手間")
        self.lint(target(case(rows=rows)))
        self.write("booking.md", target(case(rows=rows, reason="重要度の理由: まれ。\n\n")))
        self.assertEqual(self.run_main()[0], 1)

    def test_no_candidates_means_no_reasons(self):
        self.lint(target())
        self.assertNotIn("候補の重要度の理由", self.overview())

    def test_write_refuses_when_a_record_is_broken(self):
        self.lint(target())
        before = self.overview()
        self.write("booking.md", target(case(rows=GOOD.replace("高", "最高"))))
        code, out = self.run_main("--write")
        self.assertEqual(code, 1)
        self.assertIn("重要度は", out)
        self.assertEqual(self.overview(), before)


class ShippedExamplesTests(unittest.TestCase):
    def test_examples_pass(self):
        out = io.StringIO()
        argv = ["lint", "--examples", str(CORE / "usecases" / "references"), "--strict"]
        with mock.patch.object(sys, "argv", argv), contextlib.redirect_stdout(out):
            self.assertEqual(lu.main(), 0, out.getvalue())


if __name__ == "__main__":
    unittest.main()
