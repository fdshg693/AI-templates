#!/usr/bin/env python3
"""Check the rules every repository with this kit must keep (.kit/rules.md).

Usage (from the repository root):
    uv run --no-project --python 3.13 .kit/check.py

Owned by the kit; do not edit it here. Checks, on the files git tracks:
    - no file that may hold secrets, judged by its name only (`*.example` is allowed)
    - .gitignore keeps the required lines
    - the root has a Terraform configuration and its provider lock is tracked
    - the kit's files are the ones recorded in skill-tools.templates.lock
    - justfile and lefthook.yml still load the kit
Problems are printed as `path: message`. Exit code 1 if any problem.

Only the standard library is used.
"""

import hashlib
import re
import subprocess
import sys
from fnmatch import fnmatchcase
from pathlib import Path

# File names that may hold secrets. The same patterns must be in .gitignore.
SECRETS = (
    "*.tfstate",
    "*.tfstate.*",
    "*.tfvars",
    "*.tfvars.json",
    "tfplan",
    "*.tfplan",
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
)
ALLOWED = ("*.example", "*.example.*")
REQUIRED_IGNORES = (*SECRETS, ".terraform/")
TERRAFORM_LOCK = ".terraform.lock.hcl"
TEMPLATES_LOCK = "skill-tools.templates.lock"
# Template -> (folder, files that must be the ones the lock recorded).
PROTECTED = {
    "kit-terraform-aws": (
        "",
        (
            ".github/workflows/kit-check.yml",
            ".github/workflows/kit-update.yml",
            ".kit/check.py",
            ".kit/check_update.py",
            ".kit/kit.just",
            ".kit/lefthook.yml",
            ".kit/rules.md",
        ),
    ),
    "plans": ("plans/", ("lint_plans.py",)),
    "decisions": ("decisions/", ("lint_decisions.py",)),
}


def tracked_files():
    result = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True)
    return [name for name in result.stdout.decode("utf-8", "surrogateescape").split("\0") if name]


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return ""


def without_comments(text):
    """Drop `#` comments, except a `#` inside quotes or glued to a word."""
    lines = (
        re.sub(r"""^((?:[^'"#]|'[^']*'|"[^"]*"|(?<=\S)#)*?)(?:(?<=\s)|^)#.*$""", r"\1", line)
        for line in text.splitlines()
    )
    return "\n".join(line.rstrip() for line in lines)


def check_secrets(files):
    for path in files:
        name = path.rsplit("/", 1)[-1].lower()
        if any(fnmatchcase(name, pattern) for pattern in ALLOWED):
            continue
        if any(fnmatchcase(name, pattern) for pattern in SECRETS):
            yield (
                f"{path}: may hold secrets, so it must not be tracked. Run `git rm --cached` on it."
                " If it was pushed, replace the secrets"
            )


def check_gitignore(text):
    lines = {line.rstrip() for line in text.splitlines()}
    for pattern in REQUIRED_IGNORES:
        if pattern not in lines:
            yield f".gitignore: add the line `{pattern}`"


def check_terraform(files, exists=lambda path: Path(path).is_file()):
    configuration = [
        path for path in files if "/" not in path and path.endswith((".tf", ".tf.json"))
    ]
    if not any(exists(path) for path in configuration):
        yield (
            "main.tf: no tracked .tf file in the root, so nothing would be validated."
            " Keep the configuration in the root and `git add` it"
        )
    if TERRAFORM_LOCK not in files or not exists(TERRAFORM_LOCK):
        yield f"{TERRAFORM_LOCK}: not tracked. Run `just setup`, then `git add {TERRAFORM_LOCK}`"


def managed_hashes(text):
    """Read {template: {path: sha256}} from the lock, whose layout skill-tools fixes."""
    templates, name, managed = {}, None, False
    for line in text.splitlines():
        if match := re.fullmatch(r"- name: (\S+)", line):
            name, managed = match[1], False
            templates[name] = {}
        elif re.match(r"  \S", line):
            managed = line == "  managed:"
        elif (
            name and managed and (match := re.fullmatch(r"    (\S+): sha256:([0-9a-f]{64})", line))
        ):
            templates[name][match[1]] = match[2]
    return templates


def digest(content):
    """Hash as skill-tools does: a checkout with CRLF is not a change."""
    return hashlib.sha256(content.replace(b"\r\n", b"\n")).hexdigest()


def check_kit_files(lock_text, root=Path()):
    if not lock_text:
        yield f"{TEMPLATES_LOCK}: missing. Commit the one `skill-tools templates install` wrote"
        return
    recorded = managed_hashes(lock_text)
    for template, (folder, paths) in PROTECTED.items():
        for path in paths:
            file = root / folder / path
            expected = recorded.get(template, {}).get(path)
            if expected is None:
                yield (
                    f"{folder}{path}: not recorded as a file of `{template}` in {TEMPLATES_LOCK}."
                    f" Undo `--local`, or install `{template}` again"
                )
            elif not file.is_file() or digest(file.read_bytes()) != expected:
                yield (
                    f"{folder}{path}: differs from the installed `{template}`. Take it back with"
                    f" `skill-tools templates update {template} --theirs {folder}{path}` and put"
                    " your own checks in `check-local`"
                )


def yaml_list(text, key):
    """Items of a top-level list, written inline or as `- item` lines."""
    match = re.search(rf"^{key}:[ \t]*(?:\[([^\]]*)\]|((?:\n+[ \t]*-[ \t]+.*)+))", text, re.M)
    if not match:
        return []
    items = match[1].split(",") if match[1] is not None else re.findall(r"-[ \t]+(.*)", match[2])
    return [item.strip().strip("'\"") for item in items]


def check_wiring(justfile, lefthook):
    justfile = without_comments(justfile)
    if not re.search(r"""^import\s+(['"])\.kit/kit\.just\1$""", justfile, re.M):
        yield "justfile: add the line `import '.kit/kit.just'`"
    if not re.search(r"^check:(?:.*\s)?kit-check(?:\s|$)", justfile, re.M):
        yield "justfile: make `check` depend on `kit-check` (`check: kit-check check-local`)"
    if ".kit/lefthook.yml" not in yaml_list(without_comments(lefthook), "extends"):
        yield "lefthook.yml: add `.kit/lefthook.yml` to `extends`"


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    files = tracked_files()
    problems = [
        *check_secrets(files),
        *check_gitignore(read(".gitignore")),
        *check_terraform(files),
        *check_kit_files(read(TEMPLATES_LOCK)),
        *check_wiring(read("justfile"), read("lefthook.yml")),
    ]
    for problem in problems:
        print(problem)
    print(f"kit rules: {len(problems)} errors")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
