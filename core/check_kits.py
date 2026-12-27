#!/usr/bin/env python3
"""Install the kits and the parts they are made of, and check that their rules hold.

Usage (this repository must be the templates/ submodule of the umbrella, fdshg693/AI):
    uv run core/check_kits.py                       # every scenario
    uv run core/check_kits.py kit-terraform-aws     # the scenarios of one template
    uv run core/check_kits.py terraform-checks-folder    # one scenario
    uv run core/check_kits.py --case fmt --case env # only these cases
    uv run core/check_kits.py --keep                # leave the repositories for inspection

Needs git, uv, skill-tools, network access, and the tools of the kit (just, terraform and
lefthook for the Terraform ones). Scenarios:
    kit-terraform-aws        the kit in an empty repository
    terraform-checks-root    the checks in the root of a repository that already has Terraform
    terraform-checks-folder  the checks in a folder of such a repository

For each of them:
    1. install the template, prepare it as its guide says, and run the gate and some commits.
       In an existing repository, `kit-gaps` must first report every gap made for it
    2. run every case in a clone of its own (so no skills and hooks), a few at a time: a
       violation must fail for the expected reason, and an allowed change must pass

The gate is the `run:` lines of the CI workflow, so what CI runs is what is tested. The parts
ship no workflow: the one in guides/adopt.md is copied, as an adopter would.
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
import threading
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


@dataclass(frozen=True)
class Scenario:
    """A repository to install a template into. `configuration` is a .tf file commits break."""

    name: str
    template: str
    prepare: object  # callable(scenario, root, home, env), yields (name, problem, output)
    workflow: str
    configuration: str
    cases: tuple
    folder: str = ""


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


def remove(path):
    return git_change("rm", "--quiet", path)


def forget(template):
    """Drop the record of a template from the lock of skill-tools."""

    def change(root):
        text = (root / TEMPLATES_LOCK).read_text(encoding="utf-8")
        kept = re.sub(rf"^- name: {template}\n(?:  .*\n)*", "", text, flags=re.M)
        if kept == text:
            raise Failed(f"{TEMPLATES_LOCK} has no record of {template}; update the case")
        write(root, TEMPLATES_LOCK, kept)

    return change


def untracked(path, text):
    return lambda root: write(root, path, text)


# What `terraform init -backend-config=...` leaves behind.
S3_BACKEND = """{"version": 3, "terraform_version": "1.17.3", "backend": {"type": "s3", "hash": 1,
"config": {"bucket": "kit-check.invalid", "key": "k", "region": "ap-northeast-1"}}}
"""
TEMPLATES_LOCK = "skill-tools.templates.lock"
KIT_JUST = ".kit/kit.just"
KIT_CASES = (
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
    Case("no-configuration", remove("main.tf"), "no tracked .tf file is a configuration"),
    Case(
        "unloaded-module",
        add("modules/b/main.tf", 'output "b" {\n  value = 1\n}\n'),
        "modules/b/.terraform.lock.hcl: not tracked",
    ),
    # 普段 plan を使う端末でも、AWS の認証を求めずに通る
    Case("initialized-backend", untracked(".terraform/terraform.tfstate", S3_BACKEND), None),
    Case(
        "lock-not-tracked",
        git_change("rm", "--cached", "--quiet", ".terraform.lock.hcl"),
        ".terraform.lock.hcl: not tracked",
    ),
    # キットのファイル
    Case("kit-file", append(".kit/rules.md", "x\n"), ".kit/rules.md: differs"),
    Case(
        "kit-check-emptied",
        replace(KIT_JUST, "kit-check: kit-rules kit-fmt kit-validate kit-records", "kit-check: #"),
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
    Case(
        "kit-record-lost",
        forget("kit-terraform-aws"),
        "kit-check.yml: not recorded as a file of `kit-terraform-aws`",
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
    Case("decision-format", add("decisions/0001-bad.md", "# bad\n"), "decisions/0001-bad.md:1:"),
    # 導入先の検査
    Case(
        "local-check",
        append("justfile", "    @echo local check ran && exit 1\n"),
        "local check ran",
    ),
)


# --- an existing repository -------------------------------------------------

VALUE = "a value that must not be printed"
UNFORMATTED = f'      secret="{VALUE}"\n'
CONFIGURATION = """terraform {
  required_providers {
    null = {
      source  = "hashicorp/null"
      version = "~> 3.2"
    }
  }
}
"""
MODULE = '\nmodule "a" {\n  source = "../modules/a"\n}\n'
# The rules of the root .gitignore reach the folder too.
EXISTING = {
    ".gitignore": ".env\n*.pem\ntemp/\n.skill-tools/\n",
    "README.md": "# existing\n",
}
EXISTING_FOLDER = {
    ".gitignore": "terraform/*.tfvars\nterraform/.terraform/\n",
    "justfile": (
        'set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]\n\n'
        "test:\n    @echo tested\n"
    ),
    "terraform/main.tf": CONFIGURATION + MODULE + "\nlocals {\n      a = 1\n}\n",
    "terraform/ingest/main.tf": CONFIGURATION,
    "modules/a/main.tf": 'output "a" {\n  value = 1\n}\n',
}
GAPS = (
    ".gitignore: add the line `*.tfstate`",
    ".gitignore: add the line `*.tfvars` (sample.tfvars could be tracked)",
    "\nterraform/.terraform.lock.hcl: not tracked",
    "\nterraform/ingest/.terraform.lock.hcl: not tracked",
    "justfile: add the line `import",
    "justfile: make `check` depend on",
    "justfile: add the recipe `check-local:`",
    "lefthook.yml",
    ".github/workflows of the repository root: add a workflow",
    "[gap] terraform fmt",
    "[ok] files that may hold secrets are not tracked",
    "[ok] files of the template are unchanged",
)


def guide_examples(guide, heading, folder):
    """Return {path: text} of the blocks under a heading whose first line names their file."""
    match = re.search(rf"^### {re.escape(heading)}\n(.*?)(?=^##|\Z)", guide, re.M | re.S)
    blocks = re.findall(r"^```\w+\n(.*?)^```$", match[1] if match else "", re.M | re.S)
    examples = {}
    for block in blocks:
        name = re.match(r"# (\S+)\n", block)
        examples[name[1] if name else heading] = block.replace("{folder}", folder)
    if not examples:
        raise Failed(f"guides/adopt.md has no example under `### {heading}`")
    return examples


def adopt(scenario, root, gaps, env):
    """Do what guides/adopt.md says, with what `kit-gaps` printed."""
    here = root / scenario.folder
    guide = (CORE / scenario.template / "guides/adopt.md").read_text(encoding="utf-8")
    ignores = re.findall(r"^ *\.gitignore: add the line `([^`]+)`", gaps, re.M)
    append(".gitignore", "".join(f"{line}\n" for line in ignores))(here)
    recipes = guide_examples(guide, "justfile", "")["justfile"]
    imported, rest = recipes.split("\n", 1)
    text = (here / "justfile").read_text(encoding="utf-8")
    write(here, "justfile", f"{imported}\n\n{text}{rest}")
    must(["terraform", "fmt", "terraform/main.tf"], here, env)
    where = (
        "リポジトリの中のフォルダに入れたとき"
        if scenario.folder
        else "リポジトリのルートに入れたとき"
    )
    for path, example in guide_examples(guide, where, scenario.folder).items():
        write(root, path, example)
    must(["just", "kit-lock"], here, env)
    must(["lefthook", "install"], root, env)
    git(root, "add", "--all")


def prepare_existing(scenario, root, home, env):
    here = root / scenario.folder
    git(root.parent, "init", "--quiet", "--initial-branch=main", str(root))
    for base, files in ((root, EXISTING), (here, EXISTING_FOLDER)):
        for path, text in files.items():
            before = (base / path).read_text(encoding="utf-8") if (base / path).exists() else ""
            write(base, path, before + text)
    git(root, "add", "--all")
    git(root, "commit", "--quiet", "-m", "existing")
    write(here, "terraform/terraform.tfvars", UNFORMATTED)
    install(scenario.template, here, home)
    git(root, "add", "--all")

    kit_gaps = ["just", "--justfile", KIT_JUST, "--working-directory", ".", "kit-gaps"]
    code, output = run(kit_gaps, here, env)
    missing = [gap for gap in GAPS if gap.strip("\n") not in output]
    problem = f"kit-gaps did not print {missing}" if missing else None
    if code == 0:
        problem = "kit-gaps passed before the gaps were closed"
    if VALUE in output:
        problem = "kit-gaps printed a value of an ignored file"
    yield "gaps-before", problem, output

    adopt(scenario, root, output, env)
    code, output = run(kit_gaps, here, env)
    yield "gaps-after", "a gap is left" if code or "[gap]" in output else None, output


def existing_cases(folder):
    """The cases of both places. Paths in the output are relative to the folder."""
    base = f"{folder}/" if folder else ""
    main = f"{base}terraform/main.tf"
    where = f" with `working-directory: {folder}`" if folder else ""
    return (
        Case("saved-plan", add(f"{base}terraform/tfplan"), "terraform/tfplan: may hold secrets"),
        Case("fmt", append(main, "locals {\n      b = 1\n}\n"), "terraform/main.tf\n"),
        Case(
            "invalid-reference",
            append(main, '\noutput "a" {\n  value = var.missing\n}\n'),
            "Reference to undeclared input variable",
        ),
        Case(
            "invalid-second-configuration",
            append(f"{base}terraform/ingest/main.tf", '\noutput "a" {\n  value = var.missing\n}\n'),
            "Reference to undeclared input variable",
        ),
        Case(
            "second-lock-not-tracked",
            git_change("rm", "--quiet", f"{base}terraform/ingest/.terraform.lock.hcl"),
            "terraform/ingest/.terraform.lock.hcl: not tracked",
        ),
        Case(
            "unloaded-module",
            replace(
                main, '  source = "../modules/a"', '  # source = "../modules/a"\n  source = "x"'
            ),
            "modules/a/.terraform.lock.hcl: not tracked",
        ),
        Case(
            # 読み込みに見えるが、モジュールではない
            "source-of-something-else",
            every(
                add(f"{base}modules/b/main.tf", 'output "b" {\n  value = 1\n}\n'),
                append(main, '\nlocals {\n  b = {\n    source = "../modules/b"\n  }\n}\n'),
            ),
            "modules/b: no configuration loads this folder",
        ),
        Case(
            "module-of-a-test-is-allowed",
            every(
                add(f"{base}terraform/tests/setup/main.tf", 'output "s" {\n  value = 1\n}\n'),
                add(
                    f"{base}terraform/tests/a.tftest.hcl",
                    'run "setup" {\n  module {\n    source = "./tests/setup"\n  }\n}\n',
                ),
            ),
            None,
        ),
        Case(
            "ignored-values-are-not-read",
            untracked(f"{base}terraform/terraform.tfvars", UNFORMATTED),
            None,
        ),
        Case("ignored-by-the-root", replace(".gitignore", "*.pem\n", ""), "add the line `*.pem`"),
        Case(
            "ignore-undone",
            append(f"{base}.gitignore", "!*.tfplan\n"),
            "add the line `*.tfplan`, after `!*.tfplan`",
        ),
        Case("template-file", append(f"{base}.kit/check.py", "# x\n"), ".kit/check.py: differs"),
        Case("hook-removed", remove("lefthook.yml"), "lefthook.yml"),
        Case(
            "workflow-removed",
            remove(".github/workflows/terraform-checks.yml"),
            f"add a workflow{where} that runs",
        ),
        Case(
            "workflow-step-removed",
            replace(
                ".github/workflows/terraform-checks.yml",
                "      - run: just --justfile",
                "      # - run: just --justfile",
            ),
            f"add a workflow{where} that runs",
        ),
        Case(
            "local-check",
            append(f"{base}justfile", "    @echo local check ran && exit 1\n"),
            "local check ran",
        ),
    )


FOLDER_CASES = (
    *existing_cases("svc"),
    Case("other-folders-are-not-checked", add("other/prod.tfvars"), None),
    Case(
        "hook-of-another-folder",
        replace("lefthook.yml", 'root: "svc/"', 'root: "other/"'),
        "add a pre-commit job with `root: svc/` that runs `.kit/check.py`",
    ),
    Case(
        "workflow-of-another-folder",
        replace(
            ".github/workflows/terraform-checks.yml",
            'working-directory: "svc"',
            'working-directory: "other"',
        ),
        "add a workflow with `working-directory: svc`",
    ),
)


# --- running ----------------------------------------------------------------


def gate_commands(workflow):
    """The `run:` lines of a workflow. A block (`run: |`) is refused, not skipped."""
    # `run:` under `defaults:` has no value but a nested key.
    workflow = re.sub(r"^\s*defaults:\n\s*run:\n", "", workflow, flags=re.M)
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


def install(template, folder, home):
    source = ["--source", "local", "--repo", str(UMBRELLA)]
    must(["skill-tools", "templates", "install", template, *source], folder, skill_tools_env(home))


def prepare_empty(scenario, root, home, env):
    git(root.parent, "init", "--quiet", "--initial-branch=main", str(root))
    install(scenario.template, root, home)
    must(["just", "setup"], root, env)
    git(root, "add", "--all")
    yield from ()


SCENARIOS = {
    scenario.name: scenario
    for scenario in (
        Scenario(
            "kit-terraform-aws",
            "kit-terraform-aws",
            prepare_empty,
            ".github/workflows/kit-check.yml",
            "main.tf",
            KIT_CASES,
        ),
        Scenario(
            "terraform-checks-root",
            "terraform-checks",
            prepare_existing,
            ".github/workflows/terraform-checks.yml",
            "terraform/main.tf",
            existing_cases(""),
        ),
        Scenario(
            "terraform-checks-folder",
            "terraform-checks",
            prepare_existing,
            ".github/workflows/terraform-checks.yml",
            "svc/terraform/main.tf",
            FOLDER_CASES,
            folder="svc",
        ),
    )
}


def check_commits(scenario, root, env):
    """The pre-commit hook lets good changes through and stops violations, here and in a worktree."""

    def commit(where, *args):
        return run(["git", *IDENTITY, "commit", "--quiet", "-m", "x", *args], where, env)

    def stopped(where):
        append(scenario.configuration, "locals {\n      z = 1\n}\n")(where)
        code, output = commit(where, "-a")
        reason = Path(scenario.configuration).name
        good = code != 0 and reason in output
        return None if good else "the commit was not stopped by terraform fmt", output

    code, output = commit(root)
    yield "commit", "the commit was stopped" if code else None, output
    if code:
        return
    worktree = root.parent / "worktree"
    git(root, "worktree", "add", "--quiet", str(worktree))
    yield "pre-commit", *stopped(root)

    append(scenario.configuration, "# a comment\n")(worktree)
    code, output = commit(worktree, "-a")
    yield "commit-in-worktree", "the commit was stopped" if code else None, output
    yield "pre-commit-in-worktree", *stopped(worktree)
    if scenario.folder:
        git(worktree, "reset", "--quiet", "--hard")
        git(worktree, "rm", "--quiet", f"{scenario.folder}/terraform/.terraform.lock.hcl")
        code, output = commit(worktree)
        found = code != 0 and ".terraform.lock.hcl: not tracked" in output
        yield "pre-commit-deletion", None if found else "a deleted lock was not noticed", output
        git(worktree, "commit", "--quiet", "--no-verify", "-am", "broken")
        add("other.txt")(worktree)
        code, output = commit(worktree)
        yield (
            "commit-elsewhere",
            "a commit outside the folder was checked" if code else None,
            output,
        )


def run_case(scenario, case, installed, clone, commands, env):
    """Return (case name, problem or None, output)."""
    git(installed.parent, "clone", "--quiet", str(installed), str(clone))
    case.change(clone)
    code, output = run_gate(clone / scenario.folder, commands, env)
    return case.name, verdict(case, code, output), output


def check_scenario(scenario, base, only, pool):
    """Yield (case name, problem or None, output)."""
    installed = base / "installed"
    env = terraform_env(base / "providers")
    yield from scenario.prepare(scenario, installed, base / "home", env)
    commands = gate_commands((installed / scenario.workflow).read_text(encoding="utf-8"))
    code, output = run_gate(installed / scenario.folder, commands, env)
    yield "after-install", "the gate failed" if code else None, output
    if code:
        return
    # 例は、この時点の最初のコミットを clone して試す。
    commits = check_commits(scenario, installed, env)
    yield (first := next(commits))
    if first[1]:
        return
    source = base / "source"
    git(base, "clone", "--quiet", str(installed), str(source))
    futures = [
        pool.submit(run_case, scenario, case, source, base / f"case-{case.name}", commands, env)
        for case in scenario.cases
        if not only or case.name in only
    ]
    yield from commits
    for future in futures:
        yield future.result()


def main(argv=None):
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "names", nargs="*", metavar="NAME", help="templates or scenarios (default: all)"
    )
    parser.add_argument("--case", action="append", default=[], help="run only this case")
    parser.add_argument("--keep", action="store_true", help="keep the temporary repositories")
    args = parser.parse_args(argv)

    known = {name for item in SCENARIOS.values() for name in (item.name, item.template)}
    if unknown := set(args.names) - known:
        parser.error(f"no such template or scenario: {', '.join(sorted(unknown))}")
    selected = [
        item
        for item in SCENARIOS.values()
        if not args.names or {item.name, item.template} & set(args.names)
    ]
    if unknown := set(args.case) - {case.name for item in selected for case in item.cases}:
        parser.error(f"no such case: {', '.join(sorted(unknown))}")

    failures = []
    printing = threading.Lock()

    def report(scenario, name, problem, output):
        with printing:
            print(f"{'NG' if problem else 'ok'}  {scenario.name}: {name}", flush=True)
            if problem:
                failures.append(name)
                print(f"    {problem}\n" + "".join(f"    | {x}\n" for x in output.splitlines()))

    def check(scenario):
        base = Path(tempfile.mkdtemp(prefix=f"{scenario.name}-"))
        try:
            for result in check_scenario(scenario, base, set(args.case), pool):
                report(scenario, *result)
        except Exception as error:  # a crash of one scenario must not hide the others
            report(
                scenario,
                "stopped",
                repr(error) if not isinstance(error, Failed) else str(error),
                "",
            )
        finally:
            if args.keep:
                print(f"kept: {base}")
            else:
                shutil.rmtree(base, ignore_errors=True)

    # The scenarios mostly wait for downloads. The cases of all of them share one pool.
    with ThreadPoolExecutor(WORKERS) as pool, ThreadPoolExecutor(len(selected)) as scenarios:
        list(scenarios.map(check, selected))
    print(f"{len(selected)} scenarios checked, {len(failures)} errors")
    return 1 if failures else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
