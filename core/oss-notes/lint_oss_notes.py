#!/usr/bin/env python3
"""Lint an OSS notes folder, or list what a review should pick up.

Usage:
    uv run oss/lint_oss_notes.py oss
    python oss/lint_oss_notes.py oss [--strict]
    uv run oss/lint_oss_notes.py oss --review
    uv run oss/lint_oss_notes.py --examples oss/references

Every sub-folder of the root is one project, except guides/ and references/.
With --examples the root is references/ itself and its sub-folders are the projects.

Checks (the definitions live in guides/; keep the constants below in sync with them):
    - each project has README.md and learnings.md
    - README.md has `## いまの作業` and `## 索引`, and a `最終振り返り:` line
    - qa/*.md: file name, frontmatter (status / asked / answered_by), required sections,
      `方法` and `結果` in `## 確認` once the status is not unverified
    - work/*.md: file name, frontmatter (status / started), required sections,
      `## 現状と次にやること` while active, `## 結果` once merged or dropped
    - README `## いまの作業` links exactly the active work files
    - notes/*.md mention `参照コミット`
    - every file under notes/, qa/ and work/ is linked from the project README
    - notes and learnings do not cite an unverified answer as fact
      (learnings: never; notes and work: the line must say 未確認)
    - every learnings item has a link to its source
    - relative links in every .md file resolve (with --examples they must also stay inside the folder)
    - leftover `{placeholder}` in project files is a warning (skipped with --examples)

Problems are printed as `path:line: message`.
Exit code 1 if any error. `--strict` also fails on warnings.
`--review` prints unverified answers and active work for every project and exits 0.

Only the standard library is used.
"""

import argparse
import re
import sys
from pathlib import Path

# guides/recording.md「確認状態」と同期する。
QA_STATUSES = {"unverified", "verified", "wrong"}
QA_SECTIONS = ["質問", "回答", "確認"]
QA_CHECKED_LABELS = ["方法", "結果"]
# guides/working.md「状態」と同期する。
WORK_ACTIVE = {"exploring", "working", "submitted"}
WORK_CLOSED = {"merged", "dropped"}
WORK_SECTIONS = ["目的", "関連", "ログ"]
WORK_ACTIVE_SECTION = "現状と次にやること"
WORK_CLOSED_SECTION = "結果"
# guides/recording.md「入口ファイル」と同期する。
README_SECTIONS = ["いまの作業", "索引"]
README_ACTIVE_SECTION = "いまの作業"
README_REVIEW_LABEL = "最終振り返り"
NOTE_COMMIT_LABEL = "参照コミット"
UNVERIFIED_MARK = "未確認"

# 導入先で必ず存在するファイル（検査対象フォルダからの相対パス）。
REQUIRED_FILES = ["AGENTS.md", "CLAUDE.md"]
NON_PROJECT_DIRS = {"guides", "references", "node_modules", "__pycache__"}
RECORD_DIRS = ["notes", "qa", "work"]

QA_NAME = re.compile(r"^\d{4}-\d{2}-\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
WORK_NAME = re.compile(r"^(?:\d+|\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
NOTE_NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
PLACEHOLDER = re.compile(r"\{[a-zA-Z_][\w-]*\}")
INLINE_CODE = re.compile(r"`[^`]*`")
ITEM = re.compile(r"^- ")


def body_lines(lines):
    """Yield (line_no, line) outside fenced code blocks."""
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield i, line


def parse_frontmatter(lines):
    """Return {key: (value, line_no)} for `key: value` lines, or None if absent."""
    if not lines or lines[0].strip() != "---":
        return None
    result = {}
    for i, line in enumerate(lines[1:], start=2):
        if line.strip() == "---":
            return result
        match = re.match(r"^([A-Za-z_][\w-]*):\s*(.*?)\s*$", line)
        if match:
            result[match.group(1)] = (match.group(2), i)
    return None


def sections(lines):
    """Return [(title, heading_line_no, [(line_no, line), ...])] for `##` sections."""
    result = []
    for i, line in body_lines(lines):
        match = HEADING.match(line)
        if match and match.group(1) == "##":
            result.append((match.group(2), i, []))
        elif result and not (match and match.group(1) == "#"):
            result[-1][2].append((i, line))
    return result


def find_section(secs, title):
    for name, line, body in secs:
        if name.startswith(title):
            return line, body
    return None


def links(line):
    """Relative link targets in a line, without the #fragment."""
    for target in LINK.findall(INLINE_CODE.sub("", line)):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
            continue
        yield target.split("#", 1)[0]


def read(path):
    return path.read_text(encoding="utf-8").splitlines()


def title_of(lines):
    for _, line in body_lines(lines):
        match = HEADING.match(line)
        if match and match.group(1) == "#":
            return match.group(2)
    return "(no title)"


class Linter:
    def __init__(self, root, examples=False):
        self.root = root
        self.examples = examples
        self.errors = []
        self.warnings = []
        self.checked = 0

    def _format(self, path, line, msg):
        base = self.root.parent
        rel = path.relative_to(base) if path.is_relative_to(base) else path
        return f"{rel.as_posix()}:{line}: {msg}"

    def error(self, path, msg, line=1):
        self.errors.append(self._format(path, line, msg))

    def warn(self, path, msg, line=1):
        self.warnings.append(self._format(path, line, msg))

    def projects(self):
        return sorted(
            p
            for p in self.root.iterdir()
            if p.is_dir() and not p.name.startswith(".") and p.name not in NON_PROJECT_DIRS
        )

    # --- shared checks -------------------------------------------------

    def check_links(self, path, lines):
        for i, line in body_lines(lines):
            for target in links(line):
                dest = (path.parent / target).resolve()
                if self.examples and not dest.is_relative_to(self.root.resolve()):
                    self.error(path, f"フォルダ外へのリンク: {target}", i)
                elif not dest.exists():
                    self.error(path, f"リンク切れ: {target}", i)

    def check_placeholders(self, path, lines):
        if self.examples:
            return
        for i, line in body_lines(lines):
            for ph in PLACEHOLDER.findall(INLINE_CODE.sub("", line)):
                self.warn(path, f"プレースホルダ {ph} が残っている", i)

    def require_sections(self, path, secs, names):
        for name in names:
            if find_section(secs, name) is None:
                self.error(path, f"'## {name}' 節がない")

    def frontmatter(self, path, lines):
        fm = parse_frontmatter(lines)
        if fm is None:
            self.error(path, "frontmatter（先頭の --- ブロック）がない")
        return fm

    def check_date(self, path, fm, key):
        value, line = fm.get(key, (None, 1))
        if value is None or not DATE.match(value):
            self.error(path, f"{key} は YYYY-MM-DD で書く（現在: {value!r}）", line)

    # --- per file kind -------------------------------------------------

    def check_qa(self, path, lines):
        """Return the status, or None if it could not be read."""
        if not QA_NAME.match(path.name):
            self.error(path, "ファイル名は YYYY-MM-DD-slug.md（slug は英小文字・数字・ハイフン）")
        secs = sections(lines)
        self.require_sections(path, secs, QA_SECTIONS)
        fm = self.frontmatter(path, lines)
        if fm is None:
            return None
        self.check_date(path, fm, "asked")
        value, line = fm.get("answered_by", (None, 1))
        if not value:
            self.error(path, "answered_by に回答した AI の名前を書く", line)
        status, line = fm.get("status", (None, 1))
        if status not in QA_STATUSES:
            allowed = " / ".join(sorted(QA_STATUSES))
            self.error(path, f"status は {allowed} のいずれか（現在: {status!r}）", line)
            return None
        found = find_section(secs, "確認")
        if status != "unverified" and found:
            heading_line, body = found
            text = "\n".join(line for _, line in body)
            for label in QA_CHECKED_LABELS:
                if not re.search(rf"^- {label}[:：]\s*\S", text, re.M):
                    self.error(
                        path,
                        f"status が {status} なら「確認」節に `- {label}: ...` を書く",
                        heading_line,
                    )
        return status

    def check_work(self, path, lines):
        """Return the status, or None if it could not be read."""
        if not WORK_NAME.match(path.name):
            self.error(path, "ファイル名は {issue番号}-slug.md か YYYY-MM-DD-slug.md")
        secs = sections(lines)
        self.require_sections(path, secs, WORK_SECTIONS)
        fm = self.frontmatter(path, lines)
        if fm is None:
            return None
        self.check_date(path, fm, "started")
        status, line = fm.get("status", (None, 1))
        if status not in WORK_ACTIVE | WORK_CLOSED:
            allowed = " / ".join(sorted(WORK_ACTIVE | WORK_CLOSED))
            self.error(path, f"status は {allowed} のいずれか（現在: {status!r}）", line)
            return None
        if status in WORK_ACTIVE:
            if find_section(secs, WORK_ACTIVE_SECTION) is None:
                self.error(
                    path, f"status が {status} なら '## {WORK_ACTIVE_SECTION}' 節が要る", line
                )
        elif find_section(secs, WORK_CLOSED_SECTION) is None:
            self.error(path, f"status が {status} なら '## {WORK_CLOSED_SECTION}' 節が要る", line)
        return status

    def check_unverified_refs(self, path, lines, unverified, strict_file):
        """notes: the citing line must say 未確認. learnings: never cite an unverified answer."""
        for i, line in body_lines(lines):
            for target in links(line):
                if (path.parent / target).resolve() not in unverified:
                    continue
                if strict_file:
                    self.error(path, f"未確認の回答を学びの出典にしている: {target}", i)
                elif UNVERIFIED_MARK not in line:
                    self.error(
                        path,
                        f"未確認の回答へのリンクには「{UNVERIFIED_MARK}」と添える: {target}",
                        i,
                    )

    def check_project(self, project):
        readme = project / "README.md"
        learnings = project / "learnings.md"
        for required in (readme, learnings):
            if not required.exists():
                self.error(required, "必須ファイルがない")

        qa_status, work_status = {}, {}
        for kind in RECORD_DIRS:
            for path in sorted((project / kind).glob("*.md")):
                self.checked += 1
                lines = read(path)
                self.check_placeholders(path, lines)
                if kind == "qa":
                    qa_status[path.resolve()] = self.check_qa(path, lines)
                elif kind == "work":
                    work_status[path.resolve()] = (path, self.check_work(path, lines))
                else:
                    if not NOTE_NAME.match(path.name):
                        self.error(path, "ファイル名は topic.md（英小文字・数字・ハイフン）")
                    if not any(NOTE_COMMIT_LABEL in line for line in lines):
                        self.error(
                            path,
                            f"「{NOTE_COMMIT_LABEL}」を書く（根拠の行番号がどの時点のものかを示す）",
                        )

        unverified = {p for p, s in qa_status.items() if s == "unverified"}
        for path in sorted(
            list((project / "notes").glob("*.md")) + list((project / "work").glob("*.md"))
        ):
            self.check_unverified_refs(path, read(path), unverified, strict_file=False)

        if learnings.exists():
            self.checked += 1
            lines = read(learnings)
            self.check_placeholders(learnings, lines)
            self.check_unverified_refs(learnings, lines, unverified, strict_file=True)
            for i, line in body_lines(lines):
                if ITEM.match(line) and not list(links(line)):
                    self.error(learnings, "学びに出典へのリンクがない", i)

        if readme.exists():
            self.checked += 1
            self.check_readme(readme, project, work_status)

    def check_readme(self, readme, project, work_status):
        lines = read(readme)
        self.check_placeholders(readme, lines)
        secs = sections(lines)
        self.require_sections(readme, secs, README_SECTIONS)
        if not any(re.match(rf"^- {README_REVIEW_LABEL}[:：]", line) for line in lines):
            self.error(
                readme, f"`- {README_REVIEW_LABEL}: YYYY-MM-DD`（未実施なら「なし」）の行がない"
            )

        linked = {
            (readme.parent / t).resolve() for _, line in body_lines(lines) for t in links(line)
        }
        for kind in RECORD_DIRS:
            for path in sorted((project / kind).glob("*.md")):
                if path.resolve() not in linked:
                    self.error(path, "プロジェクトの README.md の索引からリンクされていない")

        found = find_section(secs, README_ACTIVE_SECTION)
        if found is None:
            return
        heading_line, body = found
        active_links = {}
        for i, line in body:
            for target in links(line):
                active_links[(readme.parent / target).resolve()] = i
        for resolved, (path, status) in work_status.items():
            name = path.relative_to(project).as_posix()
            if status in WORK_ACTIVE and resolved not in active_links:
                self.error(
                    readme,
                    f"進行中の作業（{status}）が「{README_ACTIVE_SECTION}」にない: {name}",
                    heading_line,
                )
            if status in WORK_CLOSED and resolved in active_links:
                self.error(
                    readme,
                    f"終わった作業（{status}）が「{README_ACTIVE_SECTION}」に残っている: {name}",
                    active_links[resolved],
                )

    def run(self):
        if not self.examples:
            for name in REQUIRED_FILES:
                if not (self.root / name).exists():
                    self.error(self.root / name, "必須ファイルがない")
        for path in sorted(self.root.rglob("*.md")):
            if any(
                p.startswith(".") or p == "node_modules" for p in path.relative_to(self.root).parts
            ):
                continue
            self.check_links(path, read(path))
        for project in self.projects():
            self.check_project(project)


def review(root):
    """Print what the review procedure (guides/reviewing.md) starts from."""
    linter = Linter(root)
    for project in linter.projects():
        readme = project / "README.md"
        last = "なし"
        if readme.exists():
            for line in read(readme):
                match = re.match(rf"^- {README_REVIEW_LABEL}[:：]\s*(.+)$", line)
                if match:
                    last = match.group(1)
        print(f"# {project.name}（{README_REVIEW_LABEL}: {last}）")
        print("未確認の回答:")
        count = 0
        for path in sorted((project / "qa").glob("*.md")):
            lines = read(path)
            fm = parse_frontmatter(lines) or {}
            if fm.get("status", ("",))[0] == "unverified":
                count += 1
                asked = fm.get("asked", ("?",))[0]
                print(f"  {path.as_posix()}  [{asked}] {title_of(lines)}")
        if not count:
            print("  なし")
        print("進行中の作業:")
        count = 0
        for path in sorted((project / "work").glob("*.md")):
            lines = read(path)
            fm = parse_frontmatter(lines) or {}
            status = fm.get("status", ("",))[0]
            if status in WORK_ACTIVE:
                count += 1
                print(f"  {path.as_posix()}  [{status}] {title_of(lines)}")
                found = find_section(sections(lines), WORK_ACTIVE_SECTION)
                body = [line for _, line in found[1] if line.strip()] if found else []
                for n, line in enumerate(body):
                    if re.match(r"^- 次[:：]", line):
                        # 「次:」の行が空で、続きが入れ子のリストに書かれていれば最初の1行を添える。
                        rest = re.sub(r"^- 次[:：]\s*", "", line)
                        if not rest and n + 1 < len(body) and body[n + 1].startswith(" "):
                            rest = body[n + 1].strip()
                        print(f"    次: {rest}")
        if not count:
            print("  なし")
        print()


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "root",
        type=Path,
        help="検査するフォルダ（導入先の oss/、または --examples で references/）",
    )
    parser.add_argument("--examples", action="store_true", help="テンプレートの記入例を検査する")
    parser.add_argument("--strict", action="store_true", help="警告もエラー扱いにする")
    parser.add_argument(
        "--review", action="store_true", help="未確認の回答と進行中の作業を一覧して終了する"
    )
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not args.root.is_dir():
        print(f"{args.root}: フォルダが見つからない", file=sys.stderr)
        return 2
    if args.review:
        review(args.root)
        return 0
    linter = Linter(args.root, examples=args.examples)
    linter.run()
    for msg in linter.errors:
        print(f"error: {msg}")
    for msg in linter.warnings:
        print(f"warning: {msg}")
    print(
        f"{linter.checked} files checked, {len(linter.errors)} errors, {len(linter.warnings)} warnings"
    )
    failed = linter.errors or (args.strict and linter.warnings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
