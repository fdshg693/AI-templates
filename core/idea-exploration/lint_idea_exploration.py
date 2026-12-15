#!/usr/bin/env python3
"""Check idea-exploration theme entries and their relative Markdown links.

Usage:
    uv run core/idea-exploration/lint_idea_exploration.py path/to/ideas
    uv run core/idea-exploration/lint_idea_exploration.py --examples core/idea-exploration/references

Only the standard library is used. Problems are printed as `path:line: message`.
"""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
INLINE_CODE_RE = re.compile(r"(`+).*?\1")
LINK_RE = re.compile(
    r"!?\[[^\]]*\]\(\s*(?:<(?P<angle>[^>\n]*)>|(?P<bare>[^)\s]+))"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'))?\s*\)"
)
QUESTION_HEADING_RE = re.compile(r"^ {0,3}##[ \t]+問い[ \t]*#*[ \t]*$")
SKIP_DIRS = {".git", ".venv", "__pycache__", "node_modules"}


def markdown_lines(lines):
    """Yield numbered Markdown lines outside fenced code blocks."""
    fence_marker = None
    fence_length = 0
    for number, line in enumerate(lines, start=1):
        match = FENCE_RE.match(line)
        if fence_marker:
            if (
                match
                and match[1][0] == fence_marker
                and len(match[1]) >= fence_length
                and not match[2].strip()
            ):
                fence_marker = None
            continue
        if match:
            fence_marker = match[1][0]
            fence_length = len(match[1])
            continue
        yield number, line


def markdown_files(theme):
    for path in sorted(theme.rglob("*.md")):
        if not any(part in SKIP_DIRS for part in path.relative_to(theme).parts):
            yield path


def display_path(path, root):
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def check_theme(theme, root):
    errors = []
    entry = theme / "README.md"
    if not entry.is_file():
        errors.append(f"{display_path(entry, root)}:1: テーマ入口の README.md が無い")
    else:
        try:
            lines = entry.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as error:
            errors.append(f"{display_path(entry, root)}:1: 読み込みに失敗: {error}")
        else:
            if not any(QUESTION_HEADING_RE.match(line) for _, line in markdown_lines(lines)):
                errors.append(f"{display_path(entry, root)}:1: 必須見出し `## 問い` が無い")

    theme_root = theme.resolve()
    for path in markdown_files(theme):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as error:
            errors.append(f"{display_path(path, root)}:1: 読み込みに失敗: {error}")
            continue

        for number, line in markdown_lines(lines):
            content = INLINE_CODE_RE.sub("", line)
            for match in LINK_RE.finditer(content):
                target = match["angle"] if match["angle"] is not None else match["bare"]
                if not target:
                    continue
                try:
                    parsed = urlsplit(target)
                except ValueError as error:
                    errors.append(
                        f"{display_path(path, root)}:{number}: 不正なリンク `{target}`: {error}"
                    )
                    continue
                if parsed.scheme or parsed.netloc or not parsed.path:
                    continue

                resolved = (path.parent / unquote(parsed.path)).resolve()
                relative_path = display_path(path, root)
                if not resolved.is_relative_to(theme_root):
                    errors.append(f"{relative_path}:{number}: テーマ外を指す相対リンク: {target}")
                elif not resolved.exists():
                    errors.append(f"{relative_path}:{number}: リンク切れ: {target}")
    return errors


def find_themes(root):
    ideas_root = root / "ideas" if (root / "ideas").is_dir() else root
    if (ideas_root / "README.md").is_file():
        return [ideas_root]
    return [
        path
        for path in sorted(ideas_root.iterdir())
        if path.is_dir() and not path.name.startswith(".") and path.name not in SKIP_DIRS
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--examples",
        action="store_true",
        help="記入例を検査する（検査内容は通常と同じ）",
    )
    parser.add_argument("path", type=Path, help="ideas/、単一テーマ、または references/ のパス")
    args = parser.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if not args.path.is_dir():
        print(f"error: {args.path}:1: 検査対象のディレクトリが存在しない")
        return 1

    root = args.path.resolve()
    themes = find_themes(root)
    if not themes:
        print(f"error: {args.path}:1: 検査対象のテーマが見つからない")
        return 1

    errors = []
    for theme in themes:
        errors.extend(check_theme(theme, root))

    for error in errors:
        print(f"error: {error}")
    print(f"{len(themes)} theme(s) checked, {len(errors)} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
