#!/usr/bin/env python3
"""Check template README coverage and scope rules.

Usage:
    uv run core/check_readmes.py

Templates are direct children of core/ containing README.md and AGENTS.md.
Each must be linked from the guide's 一覧 section and have a 前提と限界 section
that names no other template. Template READMEs must avoid 別テンプレート.
Problems are printed as `path:line: message`. Exit code 1 if any problem.
"""

import re
from pathlib import Path

CORE = Path(__file__).resolve().parent
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*)$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
# Consume code spans before looking for relative README links.
INLINE_CODE_OR_LINK = re.compile(
    r"(?<!`)(?P<ticks>`+)(?!`).*?(?<!`)(?P=ticks)(?!`)"
    r"|(?<![!\\])\[[^\]]+\]\([ \t]*(?P<angle><)?(?:\./)?"
    r"(?P<folder>[^/\s<>]+)/README\.md(?:#[^\s<>()]*)?(?(angle)>)"
    r"(?:[ \t]+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?[ \t]*\)"
)


def list_templates(core):
    return [
        folder
        for folder in sorted(core.iterdir())
        if folder.is_dir() and (folder / "README.md").is_file() and (folder / "AGENTS.md").is_file()
    ]


def markdown_lines(lines):
    """Yield 1-based line numbers and text outside fenced code blocks."""
    fence = ""
    for number, line in enumerate(lines, start=1):
        match = FENCE.match(line)
        if fence:
            if match:
                marker, suffix = match.groups()
                if marker.startswith(fence) and not suffix.strip():
                    fence = ""
            continue
        if match:
            fence = match[1]
            continue
        yield number, line


def section_ranges(lines, title):
    """Yield the heading line and exclusive end of each matching level-2 section."""
    start = None
    for number, line in markdown_lines(lines):
        heading = HEADING.match(line)
        if not heading or len(heading[1]) > 2:
            continue
        if start is not None:
            yield start, number
            start = None
        if heading[1] == "##" and re.sub(r"[ \t]+#+$", "", heading[2].rstrip()) == title:
            start = number
    if start is not None:
        yield start, len(lines) + 1


def check_guide(guide, names):
    lines = guide.read_text(encoding="utf-8").splitlines()
    sections = list(section_ranges(lines, "一覧"))
    if not sections:
        yield "core/README.md:1: `## 一覧` 節がない"
        return

    linked = {
        match["folder"]
        for start, end in sections
        for _, line in markdown_lines(lines[start : end - 1])
        for match in INLINE_CODE_OR_LINK.finditer(line)
        if match["folder"]
    }
    for name in sorted(names - linked):
        yield f"core/README.md:{sections[0][0]}: `## 一覧` 節に `{name}/README.md` へのリンクがない"


def check_readme(readme, other_names):
    path = readme.relative_to(CORE.parent).as_posix()
    lines = readme.read_text(encoding="utf-8").splitlines()
    sections = list(section_ranges(lines, "前提と限界"))
    if not sections:
        yield f"{path}:1: `## 前提と限界` 節がない"

    if other_names:
        alternatives = "|".join(re.escape(name) for name in sorted(other_names))
        template_name = re.compile(rf"(?<![A-Za-z0-9-])(?:{alternatives})(?![A-Za-z0-9-])")
        for start, end in sections:
            for number in range(start + 1, end):
                for name in sorted(set(template_name.findall(lines[number - 1]))):
                    yield f"{path}:{number}: `## 前提と限界` 節に他テンプレート名 `{name}` がある"

    for number, line in enumerate(lines, start=1):
        if "別テンプレート" in line:
            yield f"{path}:{number}: `別テンプレート` の言い回しがある"


def main():
    templates = list_templates(CORE)
    names = {folder.name for folder in templates}
    problems = list(check_guide(CORE / "README.md", names))
    for folder in templates:
        problems.extend(check_readme(folder / "README.md", names - {folder.name}))

    for problem in problems:
        print(problem)
    print(f"{len(templates)} template READMEs checked, {len(problems)} errors")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
