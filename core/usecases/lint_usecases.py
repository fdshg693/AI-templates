#!/usr/bin/env python3
"""Lint a usecases folder and generate its OVERVIEW.md.

Usage:
    uv run usecases/lint_usecases.py usecases             # check
    uv run usecases/lint_usecases.py usecases --write     # regenerate OVERVIEW.md, then check
    uv run usecases/lint_usecases.py --examples usecases/references

Records are the .md files directly under the folder, except AGENTS / CLAUDE / README / OVERVIEW.

Checks (the definitions live in guides/recording.md; keep the constants below in sync):
    - record files are kebab-case and not in a subfolder
    - a `#` heading followed by the users and the scope, then one `##` section per use case;
      the section of unwritten use cases comes last; headings are unique
    - each use case has one `重要度の理由:` line and one table with COLUMNS
    - importance, support and evidence values, and the cells each support value needs
    - relative links resolve (with --examples they must also stay inside the folder)
    - OVERVIEW.md matches the records (table padding and blank lines are ignored)
    - a date in a record is a warning: records hold only the current state

Whether a support value is true cannot be checked.

Problems are printed as `path:line: message`.
Exit code 1 if any error. `--strict` also fails on warnings.
`--write` writes nothing while a record has errors.

Only the standard library is used.
"""

import argparse
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote

# guides/recording.md の書式・重要度・対応度・根拠の節と同期する。
COLUMNS = ["パターン", "重要度", "対応度", "根拠", "足りないこと"]
IMPORTANCE = ["高", "中", "低"]
SUPPORT = ["十分", "一部", "未対応", "未確認", "対象外"]
EVIDENCE = ["利用", "動作", "文書"]
# 根拠の種類を限る対応度。無いものは「なし」でもよい。
EVIDENCE_FOR = {"十分": ["利用", "動作"], "一部": EVIDENCE, "未対応": EVIDENCE}
NONE = "なし"
REASON = "重要度の理由"
UNWRITTEN = "まだ書いていないユースケース"
# 改善の候補に出す対応度。この順に並べる（guides/reviewing.md）。
CANDIDATES = ["未対応", "一部", "未確認"]

OVERVIEW = "OVERVIEW.md"
REQUIRED_FILES = ["AGENTS.md", "CLAUDE.md"]
SKIP_FILES = {"readme.md", "agents.md", "claude.md", OVERVIEW.lower()}
SKIP_DIRS = {"guides", "references"}

NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
INLINE_CODE = re.compile(r"`[^`]*`")
CELL_BORDER = re.compile(r"(?<!\\)\|")
SEPARATOR = re.compile(r"^:?-+:?$")
REASON_LINE = re.compile(rf"^{REASON}[:：]\s*(\S.*)$")
EVIDENCE_FORMAT = re.compile(rf"^({'|'.join(EVIDENCE)})[:：]\s*\S")
DATE = re.compile(r"\b\d{4}[-/]\d{1,2}[-/]\d{1,2}\b|\d{4}\s*年\s*\d{1,2}\s*月")


@dataclass
class Row:
    line: int
    pattern: str
    importance: str
    support: str
    evidence: str
    missing: str


@dataclass
class UseCase:
    title: str
    line: int
    reason: str = ""
    rows: list = field(default_factory=list)


@dataclass
class Target:
    name: str
    cases: list = field(default_factory=list)


def body_lines(lines):
    """Yield (line_no, line) outside fenced code blocks."""
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield i, line


def split_cells(line):
    """Cells of a table row, or None if the line is not one. `\\|` stays inside its cell."""
    text = line.strip()
    if not text.startswith("|"):
        return None
    cells = [cell.strip() for cell in CELL_BORDER.split(text)[1:]]
    if cells and not cells[-1]:
        cells.pop()
    return cells


def is_separator(cells):
    return bool(cells) and all(SEPARATOR.match(cell) for cell in cells)


def tables_in(lines):
    """Group consecutive table lines: [[(line_no, cells), ...], ...]."""
    tables = []
    previous = None
    for i, line in lines:
        cells = split_cells(line)
        if cells is None:
            continue
        if previous != i - 1:
            tables.append([])
        tables[-1].append((i, cells))
        previous = i
    return tables


def reasons_in(lines):
    """Texts of the `重要度の理由:` paragraphs. Wrapped lines are joined."""
    reasons = []
    previous = None  # last line of the paragraph being read
    for i, line in lines:
        match = REASON_LINE.match(line)
        if match:
            reasons.append(match[1].strip())
            previous = i
        elif previous == i - 1 and line.strip() and split_cells(line) is None:
            reasons[-1] += " " + line.strip()
            previous = i
    return reasons


def comparable(text):
    """[(line_no, content)] without what a formatter may change: padding, separators, blank lines."""
    result = []
    for i, line in enumerate(text.splitlines(), start=1):
        cells = split_cells(line)
        if cells is not None:
            if not is_separator(cells):
                result.append((i, tuple(cells)))
        elif line.strip():
            result.append((i, line.strip()))
    return result


def render_table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)


def render_overview(targets):
    blocks = [
        "# 一覧",
        "対象のファイルから `lint_usecases.py --write` で作る写し。手で直さず、対象のファイルを直して作り直す。",
    ]
    if not targets:
        blocks.append("対象のファイルはまだ無い。")
    candidates = []
    for target in targets:
        rows = [(case, row) for case in target.cases for row in case.rows]
        counts = Counter((row.importance, row.support) for _, row in rows)
        blocks += [
            f"## {target.name}",
            f"[{target.name}.md]({target.name}.md)。{len(target.cases)} ユースケース、{len(rows)} パターン。",
            render_table(
                ["重要度", *SUPPORT],
                [[level, *(counts[level, value] for value in SUPPORT)] for level in IMPORTANCE],
            ),
        ]
        candidates += [
            (target.name, case, row)
            for case, row in rows
            if row.importance == IMPORTANCE[0] and row.support in CANDIDATES
        ]
    candidates.sort(key=lambda item: CANDIDATES.index(item[2].support))
    blocks += [
        "## 改善の候補",
        "重要度が `高` で、対応度が `十分` でも `対象外` でもない行。`未対応`、`一部`、`未確認` の順に並べる。"
        "`未確認` は、直す前にまず確かめる。並び順は目安で、頻度と困り方は、表の下の `重要度の理由` で比べる。",
    ]
    if candidates:
        header = ["対象", "ユースケース", "パターン", "対応度", "足りないこと"]
        rows = [
            [name, case.title.replace("|", "\\|"), row.pattern, f"`{row.support}`", row.missing]
            for name, case, row in candidates
        ]
        blocks.append(render_table(header, rows))
        # 表の列にすると、同じユースケースの行ごとに同じ文が繰り返される。
        reasons = {(name, case.title): case.reason for name, case, _ in candidates}
        blocks += [
            f"### 候補の{REASON}",
            "\n".join(
                f"- {name}「{title}」: {reason}" for (name, title), reason in reasons.items()
            ),
        ]
    else:
        blocks.append("今は無い。")
    return "\n\n".join(blocks) + "\n"


class Linter:
    def __init__(self, root, examples=False):
        self.root = root
        self.examples = examples
        self.errors = []
        self.warnings = []
        self.targets = []

    def _format(self, path, line, msg):
        base = self.root.parent
        rel = path.relative_to(base) if path.is_relative_to(base) else path
        return f"{rel.as_posix()}:{line}: {msg}"

    def error(self, path, msg, line=1):
        self.errors.append(self._format(path, line, msg))

    def warn(self, path, msg, line=1):
        self.warnings.append(self._format(path, line, msg))

    def check_records(self):
        for path in sorted(self.root.rglob("*.md")):
            folders = path.relative_to(self.root).parts[:-1]
            if folders and folders[0] in SKIP_DIRS:
                continue
            if folders:
                self.error(path, "対象のファイルは、フォルダの直下に置く")
            elif path.name.lower() not in SKIP_FILES:
                self.check_record(path)

    def check_record(self, path):
        if not NAME.match(path.name):
            self.error(path, "ファイル名は英小文字・数字・ハイフンにする（例: booking-app.md）")
        target = Target(path.stem)
        self.targets.append(target)

        title_line = None
        intro = False
        sections = []  # (title, line, [(line_no, line), ...])
        for i, line in body_lines(path.read_text(encoding="utf-8").splitlines()):
            if DATE.search(line):
                self.warn(path, "日付がある。今の状態だけを書き、過去は git で見る", i)
            match = HEADING.match(line)
            if match and len(match[1]) == 1:
                if title_line is not None or sections:
                    self.error(path, "# 見出しは、先頭に 1 つだけ書く", i)
                title_line = title_line or i
            elif match and len(match[1]) == 2:
                sections.append((match[2], i, []))
            elif sections:
                sections[-1][2].append((i, line))
            elif line.strip() and title_line is not None:
                intro = True
        if title_line is None:
            self.error(path, "対象の名前を書いた # 見出しが無い")
        elif not intro:
            self.error(path, "# 見出しの下に、対象の利用者と範囲を書く", title_line)

        seen = set()
        for index, (title, line, lines) in enumerate(sections):
            if title in seen:
                self.error(path, f"見出しが重複している: {title}", line)
            seen.add(title)
            if title == UNWRITTEN:
                if index != len(sections) - 1:
                    self.error(path, f"'## {UNWRITTEN}' は最後の節にする", line)
                continue
            case = UseCase(title, line)
            target.cases.append(case)
            self.check_case(path, case, lines)
        if not target.cases:
            self.error(path, "ユースケースの節が無い")

    def check_case(self, path, case, lines):
        reasons = reasons_in(lines)
        if len(reasons) != 1:
            self.error(path, f"'{REASON}: …' の行を 1 つ書く（現在: {len(reasons)}）", case.line)
        else:
            case.reason = reasons[0]
        tables = tables_in(lines)
        if not tables:
            self.error(path, "パターンの表が無い", case.line)
            return
        if len(tables) > 1:
            self.error(path, "1 つのユースケースに書く表は 1 つにする", tables[1][0][0])
        table = tables[0]
        if table[0][1] != COLUMNS:
            self.error(path, "表の列は " + "・".join(COLUMNS) + " の順にする", table[0][0])
            return
        rows = [(i, cells) for i, cells in table[1:] if not is_separator(cells)]
        if not rows:
            self.error(path, "表に行が無い", table[0][0])
        seen = set()
        for line, cells in rows:
            if len(cells) != len(COLUMNS):
                self.error(
                    path,
                    f"列の数が {len(COLUMNS)} でない（現在: {len(cells)}）。文中の | は \\| と書く",
                    line,
                )
                continue
            row = Row(line, cells[0], cells[1].strip("`"), cells[2].strip("`"), cells[3], cells[4])
            case.rows.append(row)
            if row.pattern in seen:
                self.error(path, f"パターンが重複している: {row.pattern}", line)
            seen.add(row.pattern)
            self.check_row(path, row)

    def check_row(self, path, row):
        if not row.pattern:
            self.error(path, "パターンが空", row.line)
        if row.importance not in IMPORTANCE:
            allowed = "・".join(IMPORTANCE)
            self.error(path, f"重要度は {allowed} のどれか（現在: {row.importance!r}）", row.line)
        if row.support not in SUPPORT:
            allowed = "・".join(SUPPORT)
            self.error(path, f"対応度は {allowed} のどれか（現在: {row.support!r}）", row.line)
            return
        evidence = EVIDENCE_FORMAT.match(row.evidence)
        needed = EVIDENCE_FOR.get(row.support)
        if not evidence and row.evidence != NONE:
            kinds = "・".join(EVIDENCE)
            self.error(
                path,
                f"根拠は {kinds} のどれかと : で始めて内容を書くか、{NONE} と書く（現在: {row.evidence!r}）",
                row.line,
            )
        elif needed and (not evidence or evidence[1] not in needed):
            self.error(
                path, f"`{row.support}` の根拠には {'・'.join(needed)} のどれかが要る", row.line
            )
        has_missing = row.missing not in ("", NONE)
        if row.support == "十分" and row.missing != NONE:
            self.error(
                path,
                f"`十分` なら足りないことは {NONE} と書く。不足があるなら対応度を見直す",
                row.line,
            )
        elif row.support != "十分" and not has_missing:
            what = {"対象外": "対応しない理由", "未確認": "確かめていないこと"}
            self.error(
                path,
                f"`{row.support}` なら足りないことに{what.get(row.support, '今の不足')}を書く",
                row.line,
            )

    def check_links(self):
        for path in sorted(self.root.rglob("*.md")):
            for i, line in body_lines(path.read_text(encoding="utf-8").splitlines()):
                for link in LINK.findall(INLINE_CODE.sub("", line)):
                    if re.match(r"^[a-z][a-z0-9+.-]*:", link, re.I) or link.startswith("#"):
                        continue
                    dest = (path.parent / unquote(link.split("#", 1)[0])).resolve()
                    if self.examples and not dest.is_relative_to(self.root.resolve()):
                        self.error(
                            path,
                            f"フォルダ外へのリンク（記入例はコピー先に無いものを指せない）: {link}",
                            i,
                        )
                    elif not dest.exists():
                        self.error(path, f"リンク切れ: {link}", i)

    def overview_drift(self):
        """Return (line, message) for the first difference from the records, or None."""
        path = self.root / OVERVIEW
        if not path.exists():
            return 1, "一覧が無い。--write で作る"
        actual = comparable(path.read_text(encoding="utf-8"))
        expected = comparable(render_overview(self.targets))
        if [content for _, content in actual] == [content for _, content in expected]:
            return None
        line = actual[-1][0] if actual else 1
        for (number, content), (_, wanted) in zip(actual, expected):
            if content != wanted:
                line = number
                break
        return line, "一覧が対象のファイルと違う。--write で作り直す"

    def run(self, write=False):
        """Check everything. Return True if OVERVIEW.md was written."""
        if not self.examples:
            for name in REQUIRED_FILES:
                if not (self.root / name).exists():
                    self.error(self.root / name, "必須ファイルが無い")
        self.check_records()
        written = False
        # 記録に誤りがあると件数も正しく数えられないので、一覧はその後に見る。
        if not self.errors:
            drift = self.overview_drift()
            if drift and write:
                text = render_overview(self.targets)
                (self.root / OVERVIEW).write_text(text, encoding="utf-8", newline="\n")
                written = True
            elif drift:
                self.error(self.root / OVERVIEW, drift[1], drift[0])
        self.check_links()
        return written


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "root",
        type=Path,
        help="検査するフォルダ（導入先の usecases/、または --examples で references/）",
    )
    parser.add_argument("--write", action="store_true", help=f"{OVERVIEW} を作り直す")
    parser.add_argument("--examples", action="store_true", help="テンプレートの記入例を検査する")
    parser.add_argument("--strict", action="store_true", help="警告もエラー扱いにする")
    args = parser.parse_args()
    if not args.root.is_dir():
        print(f"{args.root}: フォルダが見つからない", file=sys.stderr)
        return 2
    linter = Linter(args.root.resolve(), examples=args.examples)
    if linter.run(write=args.write):
        print(f"wrote {(args.root / OVERVIEW).as_posix()}")
    for msg in linter.errors:
        print(f"error: {msg}")
    for msg in linter.warnings:
        print(f"warning: {msg}")
    cases = [case for target in linter.targets for case in target.cases]
    print(
        f"{len(linter.targets)} targets, {len(cases)} use cases, "
        f"{sum(len(case.rows) for case in cases)} patterns checked, "
        f"{len(linter.errors)} errors, {len(linter.warnings)} warnings"
    )
    failed = linter.errors or (args.strict and linter.warnings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
