#!/usr/bin/env python3
"""Lint an applied-quiz folder: activity files, frontmatter, short headings, links.

Usage:
    uv run applied-quiz/lint_applied_quiz.py applied-quiz
    python applied-quiz/lint_applied_quiz.py applied-quiz [--strict]
    uv run applied-quiz/lint_applied_quiz.py --examples applied-quiz/references

Checks (the definitions live in guides/formats.md; keep the constants below in sync):
    - quiz/{area}/{slug}/: QUESTION.md and ANSWER.md; status matches the answer body
    - walkthroughs/{area}/{slug}/: index README, base/, and each variant's four files
    - builds/{slug}/README.md; decisions/*.md headings when that directory exists
    - spotlights/{slug}/README.md and scenarios/*.md
    - relative links under the four activity folders stay inside the lint root
      (AGENTS.md and CLAUDE.md may point outside when the target exists)
    - deliverables/ and directories named temp are skipped
    - leftover {placeholder} is a warning, and an error with --examples

Problems are printed as `path:line: message`.
Exit code 1 if any error. `--strict` also fails on warnings.

Only the standard library is used.
"""

import argparse
import re
import sys
from pathlib import Path

# --- guides/formats.md の表と同期する -------------------------------------------------
# 値を変えるときは guides/formats.md の表も同時に更新する。
LEVELS = ("intro", "applied", "advanced")
QUIZ_STATUSES = ("open", "answered", "reviewed")
WALKTHROUGH_STATUSES = ("unread", "reading", "done")
BUILD_STATUSES = ("drafting", "in-progress", "done")
SPOTLIGHT_STATUSES = ("started", "in-progress", "done")
SCENARIO_KINDS = ("apply", "choose", "diagnose", "operate", "boundary")
QUIZ_HEADING = "設問"
SCENARIO_HEADINGS = ("状況", "問題", "回答", "レビュー", "ポイント")
DECISION_HEADINGS = ("背景", "選択肢", "決定", "理由", "トレードオフ")
PART_FILES = ("README.md", "WALKTHROUGH.md", "QUESTIONS.md", "QA.md")
ACTIVITIES = ("quiz", "walkthroughs", "builds", "spotlights")
# --------------------------------------------------------------------------------------

SKIP_PARTS = {"deliverables", "temp", ".git", "node_modules", "__pycache__"}
NON_VARIANT = {"base", "resource"}
ENTRY_NAMES = {"agents.md", "claude.md"}
KEBAB = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
H2 = re.compile(r"^##\s+(.+?)\s*$")
HEADING = re.compile(r"^#{1,6}\s+")
PLACEHOLDER = re.compile(r"\{[a-zA-Z_][\w-]*\}")
INLINE_CODE = re.compile(r"`[^`]*`")
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def unquote(value):
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        return value[1:-1]
    return value


def parse_value(raw):
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [unquote(part.strip()) for part in inner.split(",")]
    return unquote(raw)


def parse_frontmatter(lines):
    """Return (mapping, line_numbers) or (None, {}) when the file has no frontmatter."""
    if not lines or lines[0].strip() != "---":
        return None, {}
    fm, where, current = {}, {}, None
    for lineno, raw in enumerate(lines[1:], start=2):
        if raw.strip() == "---":
            return fm, where
        line = re.sub(r"\s+#.*$", "", raw).rstrip()
        if not line.strip():
            continue
        item = re.match(r"^\s+-\s+(.+)$", line)
        if item and current is not None:
            existing = fm.get(current)
            if not isinstance(existing, list):
                fm[current] = [] if existing in ("", None) else [existing]
            fm[current].append(unquote(item.group(1).strip()))
            where[f"{current}[{len(fm[current]) - 1}]"] = lineno
            continue
        pair = re.match(r"^([\w-]+):\s*(.*)$", line)
        if pair:
            current = pair.group(1)
            fm[current] = parse_value(pair.group(2).strip())
            where[current] = lineno
            continue
        current = None
    return None, {}


def iter_unfenced(lines):
    in_fence = False
    for lineno, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield lineno, line


def body_after_frontmatter(lines):
    start = 0
    if lines and lines[0].strip() == "---":
        for index, line in enumerate(lines[1:], start=1):
            if line.strip() == "---":
                start = index + 1
                break
    return lines[start:], start


def h2_prefix(lines, title):
    """Return the line number of a level-2 heading whose text starts with title."""
    body, offset = body_after_frontmatter(lines)
    for lineno, line in iter_unfenced(body):
        match = H2.match(line)
        if match and match.group(1).startswith(title):
            return lineno + offset
    return None


def has_prose(lines):
    body, _ = body_after_frontmatter(lines)
    for _, line in iter_unfenced(body):
        if line.strip() and not HEADING.match(line):
            return True
    return False


def expected_quiz_status(lines):
    """formats.md「クイズの status」の上から順。"""
    if h2_prefix(lines, "レビュー"):
        return "reviewed"
    if has_prose(lines):
        return "answered"
    return "open"


class Linter:
    def __init__(self, root, examples=False):
        self.root = root
        self.examples = examples
        self.errors = []
        self.warnings = []
        self.checked = 0

    def show(self, path):
        resolved = path.resolve()
        try:
            return resolved.relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            return path.as_posix()

    def error(self, path, message, line=1):
        self.errors.append(f"{self.show(path)}:{line}: {message}")

    def warn(self, path, message, line=1):
        self.warnings.append(f"{self.show(path)}:{line}: {message}")

    def rel_parts(self, path):
        try:
            return path.resolve().relative_to(self.root.resolve()).parts
        except ValueError:
            return path.parts

    def skipped(self, path):
        return any(part in SKIP_PARTS for part in self.rel_parts(path))

    def read(self, path):
        return path.read_text(encoding="utf-8").splitlines()

    def child_dirs(self, path):
        if not path.is_dir():
            return []
        found = []
        for child in sorted(path.iterdir(), key=lambda item: item.name):
            if child.is_dir() and not child.name.startswith(".") and child.name not in SKIP_PARTS:
                found.append(child)
        return found

    def check_kebab(self, path):
        if not KEBAB.match(path.name):
            self.error(path, "フォルダ名は英小文字・数字・ハイフンにする")

    def require_file(self, path):
        if path.is_file():
            return True
        self.error(path, "必須ファイルがない")
        return False

    def load(self, path):
        lines = self.read(path)
        fm, where = parse_frontmatter(lines)
        if fm is None:
            self.error(path, "frontmatter（先頭の --- ブロック）がない")
        return lines, fm, where

    def require_text(self, path, fm, where, key):
        if fm is None or key not in fm:
            self.error(path, f"frontmatter に {key} がない")
            return None
        value = fm[key]
        line = where.get(key, 1)
        if not isinstance(value, str) or not value.strip():
            self.error(path, f"{key} は空でない文字列にする", line)
            return None
        return value

    def require_choice(self, path, fm, where, key, allowed):
        value = self.require_text(path, fm, where, key)
        if value is None:
            return None
        if value not in allowed:
            listed = " / ".join(allowed)
            self.error(path, f"{key} は {listed} のいずれか（現在: {value!r}）", where.get(key, 1))
            return None
        return value

    def require_area_name(self, path, fm, where, folder_name):
        if fm is None or "area" not in fm:
            self.error(path, "frontmatter に area がない")
            return
        value = fm["area"]
        line = where.get("area", 1)
        if not isinstance(value, str):
            self.error(path, "area はフォルダ名と一致する文字列にする（配列は builds だけ）", line)
            return
        if value != folder_name:
            self.error(
                path, f"area はフォルダ名 {folder_name!r} と一致させる（現在: {value!r}）", line
            )

    def require_headings(self, path, lines, titles):
        for title in titles:
            if h2_prefix(lines, title) is None:
                self.error(path, f"'## {title}' 節がない（前方一致）")

    def lint_question(self, path, area_name, answer_path):
        self.checked += 1
        lines, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_area_name(path, fm, where, area_name)
        self.require_choice(path, fm, where, "level", LEVELS)
        status = self.require_choice(path, fm, where, "status", QUIZ_STATUSES)
        if h2_prefix(lines, QUIZ_HEADING) is None:
            self.error(path, f"'## {QUIZ_HEADING}' 節がない")
        if status is None or not answer_path.is_file():
            return
        expected = expected_quiz_status(self.read(answer_path))
        if status != expected:
            self.error(
                path,
                f"status は回答の中身と一致させる（中身から見ると {expected}）",
                where.get("status", 1),
            )

    def lint_walkthrough_index(self, path, area_name):
        self.checked += 1
        _, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_area_name(path, fm, where, area_name)
        if "status" in fm:
            self.error(path, "題材直下の README に status は置かない", where.get("status", 1))

    def lint_walkthrough_part(self, path, area_name, variant):
        self.checked += 1
        _, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_area_name(path, fm, where, area_name)
        self.require_choice(path, fm, where, "level", LEVELS)
        self.require_choice(path, fm, where, "status", WALKTHROUGH_STATUSES)
        if variant is None:
            if "variant" in fm:
                self.error(path, "base の README に variant は置かない", where.get("variant", 1))
            return
        value = fm.get("variant")
        if value != variant:
            self.error(
                path,
                f"variant はフォルダ名 {variant!r} と一致させる（現在: {value!r}）",
                where.get("variant", 1),
            )

    def lint_part_dir(self, directory, area_name, variant):
        for name in PART_FILES:
            self.require_file(directory / name)
        readme = directory / "README.md"
        if readme.is_file():
            self.lint_walkthrough_part(readme, area_name, variant)

    def lint_build(self, path):
        self.checked += 1
        _, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_choice(path, fm, where, "status", BUILD_STATUSES)
        if "area" not in fm:
            self.error(path, "frontmatter に area がない")
            return
        value = fm["area"]
        line = where.get("area", 1)
        if isinstance(value, str) and value.strip():
            return
        if (
            isinstance(value, list)
            and value
            and all(isinstance(item, str) and item.strip() for item in value)
        ):
            return
        self.error(path, "area は空でない文字列か、その配列にする", line)

    def lint_decision(self, path):
        self.checked += 1
        lines = self.read(path)
        self.require_headings(path, lines, DECISION_HEADINGS)

    def lint_spotlight(self, path):
        self.checked += 1
        _, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_choice(path, fm, where, "status", SPOTLIGHT_STATUSES)
        value = fm.get("area")
        if not isinstance(value, str) or not value.strip():
            self.error(path, "area は空でない文字列にする（部品の種類）", where.get("area", 1))

    def lint_scenario(self, path):
        self.checked += 1
        lines, fm, where = self.load(path)
        if fm is None:
            return
        self.require_text(path, fm, where, "summary")
        self.require_choice(path, fm, where, "type", SCENARIO_KINDS)
        self.require_choice(path, fm, where, "level", LEVELS)
        if "status" in fm:
            self.error(path, "シナリオに status は置かない", where.get("status", 1))
        self.require_headings(path, lines, SCENARIO_HEADINGS)

    def lint_quiz_tree(self):
        base = self.root / "quiz"
        if not base.is_dir():
            return
        for area in self.child_dirs(base):
            self.check_kebab(area)
            for slug in self.child_dirs(area):
                self.check_kebab(slug)
                question = slug / "QUESTION.md"
                answer = slug / "ANSWER.md"
                self.require_file(question)
                self.require_file(answer)
                if question.is_file():
                    self.lint_question(question, area.name, answer)

    def lint_walkthrough_tree(self):
        base = self.root / "walkthroughs"
        if not base.is_dir():
            return
        for area in self.child_dirs(base):
            self.check_kebab(area)
            for slug in self.child_dirs(area):
                self.check_kebab(slug)
                index = slug / "README.md"
                if self.require_file(index):
                    self.lint_walkthrough_index(index, area.name)
                base_dir = slug / "base"
                if base_dir.is_dir():
                    self.lint_part_dir(base_dir, area.name, None)
                else:
                    self.error(base_dir / "README.md", "base/ がない")
                for child in self.child_dirs(slug):
                    if child.name in NON_VARIANT:
                        continue
                    self.check_kebab(child)
                    self.lint_part_dir(child, area.name, child.name)

    def lint_build_tree(self):
        base = self.root / "builds"
        if not base.is_dir():
            return
        for slug in self.child_dirs(base):
            self.check_kebab(slug)
            readme = slug / "README.md"
            if self.require_file(readme):
                self.lint_build(readme)
            decisions = slug / "decisions"
            if not decisions.is_dir():
                continue
            for path in sorted(decisions.rglob("*.md")):
                if not self.skipped(path):
                    self.lint_decision(path)

    def lint_spotlight_tree(self):
        base = self.root / "spotlights"
        if not base.is_dir():
            return
        for slug in self.child_dirs(base):
            self.check_kebab(slug)
            readme = slug / "README.md"
            if self.require_file(readme):
                self.lint_spotlight(readme)
            scenarios = slug / "scenarios"
            if not scenarios.is_dir():
                continue
            for path in sorted(scenarios.glob("*.md")):
                self.lint_scenario(path)

    def lint_links(self):
        root = self.root.resolve()
        for activity in ACTIVITIES:
            base = self.root / activity
            if not base.is_dir():
                continue
            for path in sorted(base.rglob("*.md")):
                if self.skipped(path):
                    continue
                lines = self.read(path)
                allow_outside = path.name.lower() in ENTRY_NAMES
                for lineno, line in iter_unfenced(lines):
                    plain = INLINE_CODE.sub("", line)
                    for found in PLACEHOLDER.findall(plain):
                        message = f"プレースホルダ {found} が残っている"
                        if self.examples:
                            self.error(path, message, lineno)
                        else:
                            self.warn(path, message, lineno)
                    for target in LINK.findall(plain):
                        if not target or target.startswith("#") or SCHEME.match(target):
                            continue
                        dest = (path.parent / target.split("#", 1)[0]).resolve()
                        inside = dest.is_relative_to(root)
                        if not inside and allow_outside:
                            if not dest.exists():
                                self.error(path, f"リンク切れ: {target}", lineno)
                            continue
                        if not inside:
                            self.error(path, f"フォルダ外へのリンク: {target}", lineno)
                        elif not dest.exists():
                            self.error(path, f"リンク切れ: {target}", lineno)

    def run(self):
        if not any((self.root / name).is_dir() for name in ACTIVITIES):
            self.warn(self.root, "quiz / walkthroughs / builds / spotlights が1つも無い")
        self.lint_quiz_tree()
        self.lint_walkthrough_tree()
        self.lint_build_tree()
        self.lint_spotlight_tree()
        self.lint_links()


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "root",
        type=Path,
        help="検査するフォルダ（導入先の applied-quiz/、temp の学習ツリー、または --examples で references/）",
    )
    parser.add_argument(
        "--examples",
        action="store_true",
        help="記入例を検査する。残ったプレースホルダをエラーにする",
    )
    parser.add_argument("--strict", action="store_true", help="警告もエラー扱いにする")
    args = parser.parse_args()
    if not args.root.is_dir():
        print(f"{args.root}: フォルダが見つからない", file=sys.stderr)
        return 2
    linter = Linter(args.root, examples=args.examples)
    linter.run()
    for message in linter.errors:
        print(f"error: {message}")
    for message in linter.warnings:
        print(f"warning: {message}")
    print(
        f"{linter.checked} files checked, {len(linter.errors)} errors, {len(linter.warnings)} warnings"
    )
    failed = linter.errors or (args.strict and linter.warnings)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
