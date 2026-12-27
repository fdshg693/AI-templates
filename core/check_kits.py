#!/usr/bin/env python3
"""Install each kit into an empty repository and check that its rules hold.

Usage (this repository must be the templates/ submodule of the umbrella, fdshg693/AI):
    uv run core/check_kits.py                       # every core/kit-*
    uv run core/check_kits.py kit-terraform-aws     # one kit
    uv run core/check_kits.py --case fmt --case env # only these cases
    uv run core/check_kits.py --keep                # leave the repositories for inspection

Needs git, uv, skill-tools, network access, and the tools of the kit (just, terraform and
lefthook for kit-terraform-aws). For each kit:
    1. install it with skill-tools, prepare it, and run the gate and a commit
    2. run every case in a clone of its own (so no skills and hooks), a few at a time: a
       violation must fail for the expected reason, and an allowed change must pass

The gate is the `run:` lines of the kit's own CI workflow, so what CI runs is what is tested.
Exit code 1 if any case does not behave as expected.

Only the standard library is used.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

CORE = Path(__file__).resolve().parent
UMBRELLA = CORE.parent.parent
WORKERS = 4  # the CPUs of a standard CI runner
IDENTITY = ("-c", "user.name=kit-check", "-c", "user.email=kit-check@example.invalid")


class Failed(Exception):
    """A step that has to succeed did not."""


@dataclass(frozen=True)
class Case:
    """A change to a prepared clone. `expect` is in the output, or None if the gate must pass."""

    name: str
    change: object  # callable(root)
    expect: str | None


def run(command, cwd, env=None):
    result = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        encoding="utf-8",
        errors="replace",
    )
    return result.returncode, result.stdout


def must(command, cwd, env=None):
    code, output = run(command, cwd, env)
    if code:
        raise Failed(f"{' '.join(map(str, command))} exited with {code}\n{output}")
    return output


def git(root, *args):
    return must(["git", *IDENTITY, *args], root)


# --- changes ----------------------------------------------------------------


def write(root, path, text):
    target = root / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def add(path, text="x\n"):
    """Track a new file, even an ignored one."""

    def change(root):
        write(root, path, text)
        git(root, "add", "--force", path)

    return change


def replace(path, old, new):
    def change(root):
        text = (root / path).read_text(encoding="utf-8")
        if old not in text:
            raise Failed(f"{path} no longer contains {old!r}; update the case")
        write(root, path, text.replace(old, new, 1))

    return change


def append(path, text):
    def change(root):
        write(root, path, (root / path).read_text(encoding="utf-8") + text)

    return change


def git_change(*args):
    return lambda root: git(root, *args)


def every(*changes):
    def change(root):
        for item in changes:
            item(root)

    return change


def to_crlf(*folders):
    def change(root):
        for folder in folders:
            for path in (root / folder).rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts:
                    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))

    return change


def track_only_in_module(root):
    """Leave the root without a configuration: `terraform validate` alone would pass."""
    (root / "modules/app").mkdir(parents=True)
    git(root, "mv", "main.tf", "modules/app/main.tf")


KIT_JUST = ".kit/kit.just"
CASES = {
    "kit-terraform-aws": (
        # 秘密を含みうるファイル
        Case("state", add("terraform.tfstate"), "terraform.tfstate: may hold secrets"),
        Case("tfvars", add("env/prod.tfvars"), "env/prod.tfvars: may hold secrets"),
        Case("saved-plan", add("tfplan"), "tfplan: may hold secrets"),
        Case("env", add(".env.local"), ".env.local: may hold secrets"),
        Case("private-key", add("deploy.key"), "deploy.key: may hold secrets"),
        Case("example-is-allowed", add("terraform.tfvars.example"), None),
        # .gitignore の必須の行
        Case("gitignore", replace(".gitignore", "*.tfplan\n", ""), "add the line `*.tfplan`"),
        # 整形
        Case("fmt", append("main.tf", "locals {\n      a = 1\n}\n"), "main.tf\n"),
        # 構文・参照・lock
        Case(
            "invalid-reference",
            append("main.tf", '\noutput "a" {\n  value = var.missing\n}\n'),
            "Reference to undeclared input variable",
        ),
        Case(
            "invalid-child-module",
            every(
                add("modules/a/main.tf", 'output "a" {\n  value = var.missing\n}\n'),
                append("main.tf", '\nmodule "a" {\n  source = "./modules/a"\n}\n'),
            ),
            "Reference to undeclared input variable",
        ),
        Case("no-root-configuration", track_only_in_module, "no tracked .tf file in the root"),
        Case(
            "lock-not-tracked",
            git_change("rm", "--cached", "--quiet", ".terraform.lock.hcl"),
            ".terraform.lock.hcl: not tracked",
        ),
        # キットのファイル
        Case("kit-file", append(".kit/rules.md", "x\n"), ".kit/rules.md: differs"),
        Case(
            "kit-check-emptied",
            replace(KIT_JUST, "kit-check: kit-rules kit-fmt kit-validate", "kit-check: #"),
            ".kit/kit.just: differs",
        ),
        Case(
            "ci-changed",
            append(".github/workflows/kit-check.yml", "# x\n"),
            "kit-check.yml: differs",
        ),
        Case("lint-changed", append("plans/lint_plans.py", "# x\n"), "lint_plans.py: differs"),
        Case(
            "decisions-lint-changed",
            append("decisions/lint_decisions.py", "# x\n"),
            "lint_decisions.py: differs",
        ),
        Case("crlf-is-allowed", to_crlf(".kit"), None),
        # 読み込みの行
        Case(
            "import-commented-out",
            replace("justfile", "import '.kit", "# import '.kit"),
            "justfile: add the line",
        ),
        Case(
            "check-without-kit",
            replace("justfile", "check: kit-check check-local", "check: check-local # kit-check"),
            "justfile: make `check` depend on",
        ),
        Case(
            "extends-commented-out",
            replace("lefthook.yml", "  - .kit", "  # - .kit"),
            "lefthook.yml: add",
        ),
        Case(
            "recipe-overridden",
            every(
                append("justfile", "\nset allow-duplicate-recipes\n\nkit-rules:\n"),
                add("terraform.tfstate"),
            ),
            "terraform.tfstate: may hold secrets",
        ),
        # プランと設計判断の書式
        Case("plan-format", add("plans/bad.md", "# bad\n"), "plans/bad.md:1:"),
        Case(
            "decision-format", add("decisions/0001-bad.md", "# bad\n"), "decisions/0001-bad.md:1:"
        ),
        # 導入先の検査
        Case(
            "local-check",
            append("justfile", "    @echo local check ran && exit 1\n"),
            "local check ran",
        ),
    ),
}


# --- running ----------------------------------------------------------------


def gate_commands(workflow):
    """The `run:` lines of a workflow. A block (`run: |`) is refused, not skipped."""
    commands = re.findall(r"^\s*(?:- )?run:\s*(.*)$", workflow, re.M)
    if not commands or any(command in ("", "|", ">") for command in commands):
        raise Failed("the CI workflow of the kit must use one-line `run:` steps")
    return commands


def run_gate(root, commands, env):
    output = ""
    for command in commands:
        code, text = run(["bash", "-c", command], root, env)
        output += text
        if code:
            return code, output
    return 0, output


def verdict(case, code, output):
    """Return why the case failed, or None."""
    if case.expect is None:
        return None if code == 0 else "should pass, but the gate failed"
    if code == 0:
        return "should fail, but the gate passed"
    return None if case.expect in output else f"failed without {case.expect!r}"


def skill_tools_env(home):
    """Keep the test out of this device's settings, its project ledger and telemetry."""
    return os.environ | {
        "SKILL_TOOLS_HOME": str(home / "state"),
        "XDG_CONFIG_HOME": str(home / "config"),
        "APPDATA": str(home / "config"),
        "CI": "true",
    }


def terraform_env(cache):
    """Let every clone link the providers downloaded once."""
    cache.mkdir()
    return os.environ | {"TF_PLUGIN_CACHE_DIR": str(cache)}


def prepare(kit, root, home, env):
    root.mkdir()
    git(root, "init", "--quiet", "--initial-branch=main")
    must(
        ["skill-tools", "templates", "install", kit, "--source", "local", "--repo", str(UMBRELLA)],
        root,
        skill_tools_env(home),
    )
    must(["just", "setup"], root, env)
    git(root, "add", "--all")


def run_case(case, installed, clone, commands, env):
    """Return (case name, problem or None, output)."""
    git(installed.parent, "clone", "--quiet", str(installed), str(clone))
    case.change(clone)
    code, output = run_gate(clone, commands, env)
    return case.name, verdict(case, code, output), output


def check_kit(kit, base, only):
    """Yield (case name, problem or None, output)."""
    installed = base / "installed"
    env = terraform_env(base / "providers")
    prepare(kit, installed, base / "home", env)
    commands = gate_commands(
        (installed / ".github/workflows/kit-check.yml").read_text(encoding="utf-8")
    )
    code, output = run_gate(installed, commands, env)
    yield "after-install", "the gate failed" if code else None, output
    if code:
        return
    # `just setup` が入れた pre-commit が、通る変更を通し、違反を止めるか。
    must(["git", *IDENTITY, "commit", "--quiet", "-m", "install the kit"], installed, env)
    append("main.tf", "locals {\n      a = 1\n}\n")(installed)
    code, output = run(["git", *IDENTITY, "commit", "--quiet", "-am", "break"], installed, env)
    stopped = code != 0 and "main.tf" in output
    yield "pre-commit", None if stopped else "the commit was not stopped by the kit", output

    cases = [case for case in CASES[kit] if not only or case.name in only]
    with ThreadPoolExecutor(WORKERS) as pool:
        yield from pool.map(
            lambda case: run_case(case, installed, base / f"case-{case.name}", commands, env), cases
        )


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("kits", nargs="*", metavar="KIT", help="kit names (default: all)")
    parser.add_argument("--case", action="append", default=[], help="run only this case")
    parser.add_argument("--keep", action="store_true", help="keep the temporary repositories")
    args = parser.parse_args(argv)

    kits = sorted(path.name for path in CORE.glob("kit-*") if path.is_dir())
    if unknown := set(args.kits) - set(kits):
        parser.error(f"no such kit: {', '.join(sorted(unknown))}")
    selected = args.kits or kits
    if missing := set(selected) - CASES.keys():
        parser.error(f"no cases in CASES for: {', '.join(sorted(missing))}")
    names = {case.name for kit in selected for case in CASES[kit]}
    if unknown := set(args.case) - names:
        parser.error(f"no such case: {', '.join(sorted(unknown))}")

    failures = 0
    for kit in selected:
        base = Path(tempfile.mkdtemp(prefix=f"{kit}-"))
        try:
            for name, problem, output in check_kit(kit, base, set(args.case)):
                print(f"{'NG' if problem else 'ok'}  {kit}: {name}", flush=True)
                if problem:
                    failures += 1
                    print(f"    {problem}\n" + "".join(f"    | {x}\n" for x in output.splitlines()))
        except Failed as error:
            failures += 1
            print(f"NG  {kit}: {error}")
        finally:
            if args.keep:
                print(f"kept: {base}")
            else:
                shutil.rmtree(base, ignore_errors=True)
    print(f"{len(selected)} kits checked, {failures} errors")
    return 1 if failures else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
