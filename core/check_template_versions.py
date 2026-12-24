#!/usr/bin/env python3
"""Check each template's version and distribution declaration (template.toml).

Usage:
    uv run core/check_template_versions.py            # check every declaration
    uv run core/check_template_versions.py --staged   # also fail if a staged change needs a version bump

Rules: core/VERSIONING.md. Always checked: keys and types, semver, globs that
match nothing, the last section of `sectioned` files, `extra` / `includes`
targets, and that CHANGELOG.md starts with the declared version.
Problems are printed as `path:line: message`. Exit code 1 if any problem.

Only the standard library is used (Python 3.12+).
"""

import argparse
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

from check_readmes import HEADING, list_templates, markdown_lines

CORE = Path(__file__).resolve().parent
DECLARATION = "template.toml"
CHANGELOG = "CHANGELOG.md"
# テンプレート直下にあり、宣言が無くても導入先へ配らないファイル。
NEVER_DISTRIBUTED = {"README.md", CHANGELOG, DECLARATION}
IGNORED_DIRS = {"__pycache__", ".git", "node_modules"}
LOCAL_SECTION = "導入先固有の運用"
MIGRATION_SECTION = "導入先の作業"

REQUIRED_KEYS = ("schema", "version", "description", "install_to")
STRING_KEYS = ("version", "description", "install_to", "source", "after_install")
GLOB_KEYS = ("exclude", "sectioned", "seed")
TABLE_KEYS = {"extra": ("from", "to"), "includes": ("template", "to")}
BUNDLE_KEYS = ("skills", "hooks", "tools")
KNOWN_KEYS = {"schema", *STRING_KEYS, *GLOB_KEYS, *TABLE_KEYS, "bundle"}

VERSION = re.compile(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)")
RELEASE = re.compile(rf"({VERSION.pattern}) - \d{{4}}-\d{{2}}-\d{{2}}")


# --- glob and distribution (also used by starter/check_starters.py) ---------


def compile_glob(pattern):
    """`*` / `?` stay within one level, a `**` segment spans zero or more levels."""
    segments = pattern.split("/")
    regex = ""
    for index, segment in enumerate(segments):
        last = index == len(segments) - 1
        if segment == "**":
            regex += ".+" if last else "(?:[^/]+/)*"
            continue
        regex += re.escape(segment).replace(r"\*", "[^/]*").replace(r"\?", "[^/]")
        if not last:
            regex += "/"
    return re.compile(regex)


def matches(path, patterns):
    return any(compile_glob(pattern).fullmatch(path) for pattern in patterns)


def source_path(path, declaration):
    """Map a template-relative path to a source-relative one, or None if outside the source."""
    source = declaration.get("source")
    if not source:
        return None if path in NEVER_DISTRIBUTED else path
    prefix = f"{source}/"
    return path.removeprefix(prefix) if path.startswith(prefix) else None


def distributed_path(path, declaration):
    """Return the source-relative path of a distributed file, or None if it is not distributed."""
    relative = source_path(path, declaration)
    if relative is None or matches(relative, declaration.get("exclude", [])):
        return None
    return relative


def template_files(template):
    """List template-relative file paths without following links (core/threads/planning)."""
    found = []
    for base, folders, files in os.walk(template):
        folders[:] = [
            name
            for name in folders
            if name not in IGNORED_DIRS
            and not os.path.islink(os.path.join(base, name))
            and not os.path.isjunction(os.path.join(base, name))
        ]
        found += [(Path(base) / name).relative_to(template).as_posix() for name in files]
    return sorted(found)


def distributed_files(template, declaration):
    """List source-relative paths of the files copied to the adopting repository."""
    paths = (distributed_path(path, declaration) for path in template_files(template))
    return [path for path in paths if path is not None]


# --- declaration ------------------------------------------------------------


def parse_version(value):
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    return tuple(map(int, match.groups())) if match else None


def is_relative_path(value):
    if value == ".":
        return True
    return not re.search(r"[\\:]", value) and all(
        part not in ("", ".", "..") for part in value.split("/")
    )


def value_problems(declaration):
    """Yield (key, message) for missing keys and values of the wrong form."""
    for key in REQUIRED_KEYS:
        if key not in declaration:
            yield key, f"必須キー `{key}` がない"
    for key in sorted(declaration.keys() - KNOWN_KEYS):
        yield key, f"知らないキー `{key}`"
    if "schema" in declaration and (
        type(declaration["schema"]) is not int or declaration["schema"] != 1
    ):
        yield "schema", "`schema` は 1 にする"
    for key in STRING_KEYS:
        value = declaration.get(key, "x")
        if not isinstance(value, str) or not value.strip():
            yield key, f"`{key}` は空でない文字列にする"
        elif key in ("install_to", "source") and not is_relative_path(value):
            yield key, f"`{key}` は `/` 区切りの相対パスにする（`..` は使えない）"
    if isinstance(declaration.get("version"), str) and not parse_version(declaration["version"]):
        yield "version", "`version` は X.Y.Z（数字だけ）にする"
    for key in GLOB_KEYS:
        value = declaration.get(key, [])
        if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
            yield key, f"`{key}` は文字列の配列にする"
            continue
        for pattern in value:
            if any("**" in part and part != "**" for part in pattern.split("/")):
                yield key, f"`{pattern}` の `**` は `/` で区切って単独で書く"
    for key, fields in TABLE_KEYS.items():
        value = declaration.get(key, [])
        valid = isinstance(value, list) and all(
            isinstance(item, dict)
            and item.keys() == set(fields)
            and all(isinstance(text, str) and is_relative_path(text) for text in item.values())
            for item in value
        )
        if not valid:
            names = "・".join(f"`{field}`" for field in fields)
            yield key, f"`[[{key}]]` には {names} だけを相対パスで書く"
    if "bundle" in declaration:
        yield from bundle_problems(declaration["bundle"])


def bundle_problems(bundle):
    """名前が実在するかは見ない（この集まりだけでは一覧が分からない）。"""
    if not isinstance(bundle, dict) or not bundle:
        yield "bundle", "`[bundle]` には `skills`・`hooks`・`tools` のどれかを書く"
        return
    for key in sorted(bundle.keys() - set(BUNDLE_KEYS)):
        yield "bundle", f"`[bundle]` に知らないキー `{key}`"
    for key in BUNDLE_KEYS:
        names = bundle.get(key, ["x"])
        if (
            not isinstance(names, list)
            or not names
            or not all(isinstance(name, str) and name and name == name.strip() for name in names)
        ):
            yield "bundle", f"`[bundle]` の `{key}` は名前の配列にする（無ければ書かない）"
        elif len(set(names)) != len(names):
            yield "bundle", f"`[bundle]` の `{key}` に同じ名前が 2 回ある"


def load_declaration(template):
    """Return (declaration, problems). The declaration is None unless it is usable."""
    path = template / DECLARATION
    shown = f"{template.parent.name}/{template.name}/{DECLARATION}"
    if not path.is_file():
        return None, [f"{shown}:1: 宣言がない（書き方は core/VERSIONING.md）"]
    text = path.read_text(encoding="utf-8")
    try:
        declaration = tomllib.loads(text)
    except tomllib.TOMLDecodeError as error:
        return None, [f"{shown}:1: TOML として読めない: {error}"]
    problems = [
        f"{shown}:{key_line(text, key)}: {message}" for key, message in value_problems(declaration)
    ]
    return (None if problems else declaration), problems


def key_line(text, key):
    pattern = re.compile(rf"\[{{0,2}}{re.escape(key)}\s*(\]|=)")
    for number, line in enumerate(text.splitlines(), start=1):
        if pattern.match(line):
            return number
    return 1


def headings(text):
    """Yield (line number, level, title) outside fenced code blocks."""
    for number, line in markdown_lines(text.splitlines()):
        match = HEADING.match(line)
        if match:
            yield number, len(match[1]), match[2].strip()


def check_section(path, shown):
    top = [
        (number, title)
        for number, level, title in headings(path.read_text(encoding="utf-8"))
        if level <= 2
    ]
    count = sum(title == LOCAL_SECTION for _, title in top)
    if count != 1:
        yield f"{shown}:1: `## {LOCAL_SECTION}` を 1 つだけ置く（{count} 個ある）"
    elif top[-1][1] != LOCAL_SECTION:
        yield f"{shown}:{top[-1][0]}: `## {LOCAL_SECTION}` を最後の節にする"


def check_changelog(template, version):
    path = template / CHANGELOG
    shown = f"{template.parent.name}/{template.name}/{CHANGELOG}"
    if not path.is_file():
        yield f"{shown}:1: ファイルがない"
        return
    releases = []  # [line number, version text, has migration section]
    for number, level, title in headings(path.read_text(encoding="utf-8")):
        if level == 2:
            match = RELEASE.fullmatch(title)
            if not match:
                yield f"{shown}:{number}: 版の見出しは `## X.Y.Z - YYYY-MM-DD` にする"
                return
            releases.append([number, match[1], False])
        elif level == 3 and title == MIGRATION_SECTION and releases:
            releases[-1][2] = True
    if not releases:
        yield f"{shown}:1: `## {version} - YYYY-MM-DD` の見出しがない"
        return
    if releases[0][1] != version:
        yield f"{shown}:{releases[0][0]}: 先頭の版 {releases[0][1]} が {DECLARATION} の {version} と違う"
    for (number, newer, migrated), (_, older, _) in zip(releases, releases[1:]):
        new, old = parse_version(newer), parse_version(older)
        if new <= old:
            yield f"{shown}:{number}: 新しい版を上に書く（{newer} の下に {older} がある）"
        elif new[0] > old[0] and not migrated:
            yield f"{shown}:{number}: major を上げた版には `### {MIGRATION_SECTION}` を書く"


def check_template(template, names):
    declaration, problems = load_declaration(template)
    yield from problems
    if declaration is None:
        return
    folder = f"{template.parent.name}/{template.name}"
    text = (template / DECLARATION).read_text(encoding="utf-8")

    def at(key, message):
        return f"{folder}/{DECLARATION}:{key_line(text, key)}: {message}"

    source = declaration.get("source")
    if source and not (template / source).is_dir():
        yield at("source", f"`source` のフォルダ `{source}` がない")
        return
    candidates = [source_path(path, declaration) for path in template_files(template)]
    candidates = [path for path in candidates if path is not None]
    distributed = distributed_files(template, declaration)
    for key in GLOB_KEYS:
        targets = candidates if key == "exclude" else distributed
        for pattern in declaration.get(key, []):
            if not any(matches(path, [pattern]) for path in targets):
                yield at(key, f"`{key}` の `{pattern}` に当たるファイルがない")
    base = template / (source or "")
    for path in distributed:
        if matches(path, declaration.get("sectioned", [])):
            yield from check_section(base / path, (Path(folder) / (source or "") / path).as_posix())
            if matches(path, declaration.get("seed", [])):
                yield at("seed", f"`{path}` が `sectioned` と `seed` の両方に当たる")

    destinations = set(distributed)
    for item in declaration.get("extra", []):
        if item["from"] not in distributed:
            yield at("extra", f"`extra` の `{item['from']}` が配るファイルにない")
        if item["to"] in destinations:
            yield at("extra", f"`extra` の置き先 `{item['to']}` が重なる")
        destinations.add(item["to"])
    for item in declaration.get("includes", []):
        if item["template"] not in names - {template.name}:
            yield at("includes", f"`includes` の core/{item['template']} がない")
    yield from check_changelog(template, declaration["version"])


# --- version bump -----------------------------------------------------------


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, capture_output=True)


def declaration_at(root, revision, path):
    """Parse a declaration from HEAD (`HEAD`) or the index (``). None if absent or unusable."""
    result = git(root, "show", f"{revision}:./{path}")
    if result.returncode != 0:
        return None
    try:
        declaration = tomllib.loads(result.stdout.decode("utf-8"))
    except (UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    return None if any(value_problems(declaration)) else declaration


def check_staged(core):
    root = core.parent
    result = git(
        root, "diff", "--cached", "--name-only", "--no-renames", "--relative", "-z", "--", core.name
    )
    if result.returncode != 0:
        raise SystemExit(f"git diff に失敗した: {result.stderr.decode('utf-8', 'replace').strip()}")
    changed = {}
    for path in result.stdout.decode("utf-8").split("\0"):
        parts = path.split("/", 2)
        if len(parts) == 3:
            changed.setdefault(parts[1], []).append(parts[2])

    for name, paths in sorted(changed.items()):
        shown = f"{core.name}/{name}/{DECLARATION}"
        old = declaration_at(root, "HEAD", shown)
        new = declaration_at(root, "", shown)
        if old is None or new is None:
            continue  # 新規・削除、または形式の検査が別に報告する。
        old_version, new_version = parse_version(old["version"]), parse_version(new["version"])
        if new_version > old_version:
            continue
        if new_version < old_version:
            yield f"{shown}:1: `version` が HEAD の {old['version']} より下がっている"
            continue
        reasons = [
            path
            for path in paths
            if distributed_path(path, old) is not None or distributed_path(path, new) is not None
        ]
        if {**old, "version": ""} != {**new, "version": ""}:
            reasons.append(DECLARATION)
        if reasons:
            files = ", ".join(f"{core.name}/{name}/{path}" for path in reasons)
            yield (
                f"{shown}:1: 導入先に届く変更があるのに `version` が {old['version']} のまま: {files}\n"
                f"  直し方: `version` を上げ、{CHANGELOG} の先頭にその版を書いてステージする。"
                "major / minor / patch の選び方は core/VERSIONING.md"
            )


def main(argv=None, core=CORE):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--staged", action="store_true", help="ステージした変更に対する版の上げ忘れも検査する"
    )
    args = parser.parse_args(argv)
    templates = list_templates(core)
    names = {template.name for template in templates}
    problems = [problem for template in templates for problem in check_template(template, names)]
    if args.staged:
        problems.extend(check_staged(core))
    for problem in problems:
        print(problem)
    print(f"{len(templates)} template declarations checked, {len(problems)} errors")
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
