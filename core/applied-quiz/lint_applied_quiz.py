#!/usr/bin/env python3
"""Lint an applied-quiz folder: activity files, frontmatter, headings, links.

Usage:
    uv run applied-quiz/lint_applied_quiz.py applied-quiz
    python applied-quiz/lint_applied_quiz.py applied-quiz [--strict]
    uv run applied-quiz/lint_applied_quiz.py --examples applied-quiz/references

Checks (the definitions live in guides/format.md; keep the constants below in sync):
    - quiz/{slug}.md: type Quiz, status unanswered / answered, headings 条件 / 問い
    - quiz/{slug}-facts.md: type Quiz Facts, status recorded, heading 聞かれた事実,
      no answer heading, quiz names an existing quiz file
    - walkthroughs/{slug}.md: one base, headings 動いているもの / 同時に動く部分 / 問い
    - walkthroughs/{slug}--{axis}.md: kind variant, one axis, headings 変える軸 / 差分 / 問い,
      base file exists and is kind base
    - builds/{slug}.md: status assembling / assembled, いまの段 is なし only when assembled
    - builds/{slug}--{note}.md: type Build Note, status recorded, non-empty 段 / 決めたこと / 理由
    - spotlights/{slug}.md: part appears in 掘る部品 and not in 動いている状況 or 周りの役割
    - unanswered has no 学習者の答え; answered has it last and non-empty
    - docs/ is an error
    - REQUIRED_FILES exist (skipped with --examples)
    - relative links resolve and stay inside the folder
    - warnings: leftover {placeholder} (skipped with --examples)

`--examples` checks only files that exist. A missing activity folder is not an error.

Problems are printed as `path:line: message`.
Exit code 1 if any error. `--strict` also fails on warnings.

Only the standard library is used.
"""

import argparse
import re
import sys
from pathlib import Path

# --- guides/format.md の表と同期する -------------------------------------------------
QUIZ_TYPE = "Quiz"
QUIZ_STATUSES = {"unanswered", "answered"}
QUIZ_SECTIONS = ["条件", "問い"]
QUIZ_FACTS_TYPE = "Quiz Facts"
QUIZ_FACTS_STATUS = "recorded"
QUIZ_FACTS_SECTIONS = ["聞かれた事実"]
WALKTHROUGH_TYPE = "Walkthrough"
WALKTHROUGH_STATUSES = {"unanswered", "answered"}
WALKTHROUGH_KINDS = {"base", "variant"}
WALKTHROUGH_BASE_SECTIONS = ["動いているもの", "同時に動く部分", "問い"]
WALKTHROUGH_VARIANT_SECTIONS = ["変える軸", "差分", "問い"]
BUILD_TYPE = "Build"
BUILD_STATUSES = {"assembling", "assembled"}
BUILD_SECTIONS = ["作るまとまり", "いまの段", "済んだ段"]
BUILD_IDLE = "なし"
BUILD_NOTE_TYPE = "Build Note"
BUILD_NOTE_STATUS = "recorded"
BUILD_NOTE_SECTIONS = ["段", "決めたこと", "理由"]
SPOTLIGHT_TYPE = "Spotlight"
SPOTLIGHT_STATUSES = {"unanswered", "answered"}
SPOTLIGHT_SECTIONS = ["動いている状況", "掘る部品", "周りの役割", "問題"]
ANSWER_SECTION = "学習者の答え"
# ---------------------------------------------------------------------------------------

REQUIRED_FILES = ["AGENTS.md", "CLAUDE.md"]
SKIP_DIRS = {"guides", "references", "snapshot", ".git", "node_modules"}
SKIP_FILES = {"readme.md", "agents.md", "claude.md"}
ANSWER_KINDS = {"quiz", "walk-base", "walk-variant", "spotlight"}
FORBIDDEN_HEADINGS = {"答え", "解答"}

SLUG = r"[a-z0-9]+(?:-[a-z0-9]+)*"
QUIZ_FACTS_NAME = re.compile(rf"^quiz/({SLUG})-facts\.md$")
QUIZ_NAME = re.compile(rf"^quiz/({SLUG})\.md$")
WALK_VARIANT_NAME = re.compile(rf"^walkthroughs/({SLUG})--({SLUG})\.md$")
WALK_BASE_NAME = re.compile(rf"^walkthroughs/({SLUG})\.md$")
BUILD_NOTE_NAME = re.compile(rf"^builds/({SLUG})--({SLUG})\.md$")
BUILD_NAME = re.compile(rf"^builds/({SLUG})\.md$")
SPOT_NAME = re.compile(rf"^spotlights/({SLUG})\.md$")

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
FENCE = re.compile(r"^\s*(```|~~~)")
H2 = re.compile(r"^##\s+(.+?)\s*$")
PLACEHOLDER = re.compile(r"\{[a-zA-Z_][\w-]*\}")
INLINE_CODE = re.compile(r"`[^`]*`")
FM_LINE = re.compile(r"^([A-Za-z_][\w-]*):\s*(.*?)(?:\s+#.*)?\s*$")


def body_lines(lines):
    """Yield (line_no, line) outside fenced code blocks."""
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            yield i, line


def frontmatter_end(lines):
    """Index of the closing `---`, or None if there is no frontmatter."""
    if not lines or lines[0].strip() != "---":
        return None
    for i, line in enumerate(lines[1:], start=1):
        if line.strip() == "---":
            return i
    return None


def parse_frontmatter(lines):
    """Return {key: (value, line_no)} for `key: value` lines, or None if absent."""
    end = frontmatter_end(lines)
    if end is None:
        return None
    result = {}
    for i in range(1, end):
        match = FM_LINE.match(lines[i])
        if match:
            value = match.group(2)
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            result[match.group(1)] = (value, i + 1)
    return result


def h2_sections(lines):
    """Return [(line_no, title, body_lines)] for `##` headings outside fences."""
    found = []
    current = None
    body = []
    in_fence = False
    for i, line in enumerate(lines, start=1):
        if FENCE.match(line):
            in_fence = not in_fence
            if current is not None:
                body.append(line)
            continue
        match = None if in_fence else H2.match(line)
        if match:
            if current is not None:
                found.append((current[0], current[1], body))
            current = (i, match.group(1).strip())
            body = []
            continue
        if current is not None:
            body.append(line)
    if current is not None:
        found.append((current[0], current[1], body))
    return found


def content_lines(body):
    return [line.strip() for line in body if line.strip()]


def classify(rel):
    """Return (kind, groups) from a posix path, or (None, None) when the name is unknown."""
    text = rel.as_posix()
    for kind, pattern in (
        ("quiz-facts", QUIZ_FACTS_NAME),
        ("quiz", QUIZ_NAME),
        ("walk-variant", WALK_VARIANT_NAME),
        ("walk-base", WALK_BASE_NAME),
        ("build-note", BUILD_NOTE_NAME),
        ("build", BUILD_NAME),
        ("spotlight", SPOT_NAME),
    ):
        match = pattern.match(text)
        if match:
            return kind, match.groups()
    return None, None


class Linter:
    def __init__(self, root, examples=False):
        self.root = root
        self.examples = examples
        self.errors = []
        self.warnings = []
        self.checked = 0
        self.base_walks = []

    def _format(self, path, line, msg):
        base = self.root.parent
        try:
            rel = path.relative_to(base)
        except ValueError:
            rel = path
        return f"{rel.as_posix()}:{line}: {msg}"

    def error(self, path, msg, line=1):
        self.errors.append(self._format(path, line, msg))

    def warn(self, path, msg, line=1):
        self.warnings.append(self._format(path, line, msg))

    def is_artifact(self, path):
        parts = path.relative_to(self.root).parts
        skip = SKIP_DIRS - {"references"} if self.examples else SKIP_DIRS
        return not any(part in skip for part in parts[:-1]) and path.name.lower() not in SKIP_FILES

    def get(self, fm, key):
        if not fm or key not in fm:
            return "", 1
        return fm[key]

    def check_type(self, path, fm, expected):
        value, line = self.get(fm, "type")
        if value != expected:
            self.error(path, f"type は '{expected}' にする（現在: {value!r}）", line)

    def check_status(self, path, fm, allowed):
        value, line = self.get(fm, "status")
        if value not in allowed:
            listed = " / ".join(sorted(allowed))
            self.error(path, f"status は {listed} のいずれか（現在: {value!r}）", line)
        return value

    def check_key(self, path, fm, key, expected, label):
        value, line = self.get(fm, key)
        if value != expected:
            self.error(path, f"{label} は '{expected}' にする（現在: {value!r}）", line)
        return value

    def check_sections(self, path, sections, required, allow_answer, status):
        titles = [title for _, title, _ in sections]
        for line, title, _body in sections:
            if title in FORBIDDEN_HEADINGS or (title == ANSWER_SECTION and not allow_answer):
                self.error(path, f"見出し '## {title}' は置かない", line)
            elif title == ANSWER_SECTION and status != "answered":
                if status == "unanswered":
                    self.error(path, f"unanswered に '## {ANSWER_SECTION}' は置かない", line)
                else:
                    self.error(path, f"'## {ANSWER_SECTION}' は answered のときだけ置く", line)
        answer_last = bool(titles) and titles[-1] == ANSWER_SECTION
        if allow_answer and status == "answered" and not answer_last:
            self.error(path, f"answered は最後を '## {ANSWER_SECTION}' にする")
        elif allow_answer and status == "answered" and not content_lines(sections[-1][2]):
            self.error(path, f"'## {ANSWER_SECTION}' の本文が空", sections[-1][0])
        expected = list(required)
        if allow_answer and status == "answered":
            expected.append(ANSWER_SECTION)
        comparable = titles
        if allow_answer and status != "answered":
            comparable = [title for title in titles if title != ANSWER_SECTION]
        illegal_answer = ANSWER_SECTION in titles and not (allow_answer and status == "answered")
        if (
            comparable != expected
            and not any(title in FORBIDDEN_HEADINGS for title in titles)
            and not illegal_answer
        ):
            self.error(path, f"見出しは {' / '.join(expected)} の順にする")
        by_title = {}
        for line, title, body in sections:
            if title in by_title:
                self.error(path, f"見出し '## {title}' が重複している", line)
            by_title[title] = (line, body)
        for title in required:
            if title not in by_title:
                continue
            line, body = by_title[title]
            if not content_lines(body):
                self.error(path, f"'## {title}' の本文が空", line)
        return by_title

    def check_idle(self, path, by_title, title, want_idle):
        if title not in by_title:
            return
        line, body = by_title[title]
        idle = content_lines(body) == [BUILD_IDLE]
        if want_idle and not idle:
            self.error(path, f"'## {title}' は '{BUILD_IDLE}' の1行にする", line)
        if not want_idle and idle:
            self.error(path, f"'## {title}' を '{BUILD_IDLE}' のままにしない", line)

    def check_part(self, path, fm, by_title):
        part, line = self.get(fm, "part")
        if not part.strip():
            self.error(path, "part が空", line)
            return
        text = {title: "\n".join(body) for title, (_line, body) in by_title.items()}
        if "掘る部品" in text and part not in text["掘る部品"]:
            self.error(path, f"part {part!r} が '## 掘る部品' に無い", by_title["掘る部品"][0])
        for title in ("動いている状況", "周りの役割"):
            if title in text and part in text[title]:
                self.error(path, f"part {part!r} が '## {title}' にある", by_title[title][0])

    def existing_value(self, rel_posix, key, expected):
        path = self.root / rel_posix
        if not path.is_file():
            return False
        fm = parse_frontmatter(path.read_text(encoding="utf-8").splitlines())
        value, _line = self.get(fm, key)
        return value == expected

    def check_file(self, path, lines):
        rel = path.relative_to(self.root)
        kind, groups = classify(rel)
        if kind is None:
            self.error(path, "ファイル名が書式ガイドに無い")
            return
        self.checked += 1
        fm = parse_frontmatter(lines)
        if fm is None:
            self.error(path, "frontmatter（先頭の --- ブロック）がない")
            return
        sections = h2_sections(lines)
        if kind == "quiz":
            (slug,) = groups
            if slug.endswith("-facts"):
                self.error(path, "{slug} の末尾は -facts にしない")
            self.check_type(path, fm, QUIZ_TYPE)
            status = self.check_status(path, fm, QUIZ_STATUSES)
            self.check_sections(path, sections, QUIZ_SECTIONS, True, status)
        elif kind == "quiz-facts":
            (slug,) = groups
            if slug.endswith("-facts"):
                self.error(path, "{slug} の末尾は -facts にしない")
            self.check_type(path, fm, QUIZ_FACTS_TYPE)
            self.check_status(path, fm, {QUIZ_FACTS_STATUS})
            self.check_key(path, fm, "quiz", slug, "quiz")
            self.check_sections(path, sections, QUIZ_FACTS_SECTIONS, False, "")
            target = f"quiz/{slug}.md"
            if not (self.root / target).is_file():
                self.error(path, f"対になるファイルが無い: {target}", self.get(fm, "quiz")[1])
        elif kind == "walk-base":
            self.base_walks.append(path)
            self.check_type(path, fm, WALKTHROUGH_TYPE)
            status = self.check_status(path, fm, WALKTHROUGH_STATUSES)
            self.check_key(path, fm, "kind", "base", "kind")
            for key in ("base", "axis"):
                value, line = self.get(fm, key)
                if value:
                    self.error(path, f"基本に {key} は書かない", line)
            self.check_sections(path, sections, WALKTHROUGH_BASE_SECTIONS, True, status)
        elif kind == "walk-variant":
            base_slug, axis = groups
            self.check_type(path, fm, WALKTHROUGH_TYPE)
            status = self.check_status(path, fm, WALKTHROUGH_STATUSES)
            self.check_key(path, fm, "kind", "variant", "kind")
            self.check_key(path, fm, "base", base_slug, "base")
            self.check_key(path, fm, "axis", axis, "axis")
            self.check_sections(path, sections, WALKTHROUGH_VARIANT_SECTIONS, True, status)
            target = f"walkthroughs/{base_slug}.md"
            if not (self.root / target).is_file():
                self.error(path, f"基本のファイルが無い: {target}", self.get(fm, "base")[1])
            elif not self.existing_value(target, "kind", "base"):
                self.error(path, f"基本の kind が base ではない: {target}", self.get(fm, "base")[1])
        elif kind == "build":
            self.check_type(path, fm, BUILD_TYPE)
            status = self.check_status(path, fm, BUILD_STATUSES)
            by_title = self.check_sections(path, sections, BUILD_SECTIONS, False, status)
            self.check_idle(path, by_title, "いまの段", status == "assembled")
            if status == "assembled":
                self.check_idle(path, by_title, "済んだ段", False)
        elif kind == "build-note":
            (slug, _note) = groups
            self.check_type(path, fm, BUILD_NOTE_TYPE)
            self.check_status(path, fm, {BUILD_NOTE_STATUS})
            self.check_key(path, fm, "build", slug, "build")
            self.check_sections(path, sections, BUILD_NOTE_SECTIONS, False, "")
            target = f"builds/{slug}.md"
            if not (self.root / target).is_file():
                self.error(path, f"組み立てのファイルが無い: {target}", self.get(fm, "build")[1])
        elif kind == "spotlight":
            self.check_type(path, fm, SPOTLIGHT_TYPE)
            status = self.check_status(path, fm, SPOTLIGHT_STATUSES)
            by_title = self.check_sections(path, sections, SPOTLIGHT_SECTIONS, True, status)
            self.check_part(path, fm, by_title)

    def check_links(self, path, lines):
        for i, line in body_lines(lines):
            for target in LINK.findall(INLINE_CODE.sub("", line)):
                if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith("#"):
                    continue
                dest = (path.parent / target.split("#", 1)[0]).resolve()
                try:
                    inside = dest.is_relative_to(self.root.resolve())
                except OSError:
                    inside = False
                if not inside:
                    self.error(path, f"フォルダ外へのリンク: {target}", i)
                elif not dest.exists():
                    self.error(path, f"リンク切れ: {target}", i)

    def check_placeholders(self, path, lines):
        for i, line in body_lines(lines):
            for ph in PLACEHOLDER.findall(INLINE_CODE.sub("", line)):
                self.warn(path, f"プレースホルダ {ph} が残っている", i)

    def run(self):
        docs = self.root / "docs"
        if docs.is_dir():
            self.error(docs, "docs/ は作らない（単一概念の解説はこの活動に入れない）")
        if not self.examples:
            for name in REQUIRED_FILES:
                if not (self.root / name).exists():
                    self.error(self.root / name, "必須ファイルがない")
        for path in sorted(self.root.rglob("*.md")):
            if any(part in {".git", "node_modules"} for part in path.relative_to(self.root).parts):
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            self.check_links(path, lines)
            if not self.is_artifact(path):
                continue
            self.check_file(path, lines)
            if not self.examples:
                self.check_placeholders(path, lines)
        if len(self.base_walks) > 1:
            for path in self.base_walks[1:]:
                self.error(path, "基本は1本まで")


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "root",
        type=Path,
        help="検査するフォルダ（導入先の applied-quiz/、または --examples で references/）",
    )
    parser.add_argument("--examples", action="store_true", help="テンプレートの記入例を検査する")
    parser.add_argument("--strict", action="store_true", help="警告もエラー扱いにする")
    args = parser.parse_args()
    if not args.root.is_dir():
        print(f"{args.root}: フォルダが見つからない", file=sys.stderr)
        return 2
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
