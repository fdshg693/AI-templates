import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

CORE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CORE / "plans"))

import plan_lock as pl

REF = "refs/plan-locks/plans/foo"


class LockCase(unittest.TestCase):
    """A bare remote and two clones, `a` and `b`, each on a branch of its own name."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        drop = ("GIT_", "CLAUDE")
        clean = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
        clean |= {
            "GIT_CONFIG_GLOBAL": str(self.base / "gitconfig"),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CEILING_DIRECTORIES": str(self.base.parent),
        }
        (self.base / "gitconfig").write_text(
            "[user]\nname = Secret Name\nemail = secret@example.com\n"
            "[init]\ndefaultBranch = main\n[core]\nautocrlf = false\n",
            encoding="utf-8",
        )
        patcher = mock.patch.dict(os.environ, clean, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.remote = self.base / "remote.git"
        self.git(self.base, "init", "-q", "--bare", str(self.remote))
        self.a = self.base / "a"
        self.git(self.base, "clone", "-q", str(self.remote), str(self.a))
        (self.a / "plans/foo").mkdir(parents=True)
        (self.a / "plans/foo/00-overview.md").write_text("x\n", encoding="utf-8")
        (self.a / "plans/foo/01-api.md").write_text("x\n", encoding="utf-8")
        (self.a / "plans/bar.md").write_text("x\n", encoding="utf-8")
        self.commit(self.a)
        self.git(self.a, "push", "-q", "origin", "HEAD:main")
        self.b = self.base / "b"
        self.git(self.base, "clone", "-q", str(self.remote), str(self.b))
        self.git(self.a, "switch", "-qc", "a")
        self.git(self.b, "switch", "-qc", "b")

    def git(self, folder, *args):
        result = subprocess.run(
            ["git", *args], cwd=folder, check=True, capture_output=True, encoding="utf-8"
        )
        return result.stdout.strip()

    def commit(self, repo):
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "--allow-empty", "-m", "x")
        return self.git(repo, "rev-parse", "HEAD")

    def lock(self, repo, command, *args, plan="plans/foo"):
        """(exit code, stdout and stderr)"""
        target = [] if command == "list" else [str(repo / plan)]
        if command == "list":
            target = [str(repo)]
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = pl.main([command, *target, *args])
        return code, output.getvalue()

    def check(self, code, repo, *args, **kwargs):
        actual, output = self.lock(repo, *args, **kwargs)
        self.assertEqual(actual, code, output)
        return output

    def value(self, ref=REF):
        return self.git(self.remote, "for-each-ref", "--format=%(objectname)", ref)

    def record(self, ref=REF):
        return json.loads(self.git(self.remote, "log", "-1", "--format=%B", ref))

    def reject_locks(self):
        hook = self.remote / "hooks/update"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text(
            '#!/bin/sh\ncase "$1" in refs/heads/*) exit 0;; esac\necho branches only\nexit 1\n',
            encoding="utf-8",
            newline="\n",
        )
        hook.chmod(0o755)


class AcquireReleaseTests(LockCase):
    def test_second_clone_is_refused_until_release(self):
        self.check(pl.OK, self.a, "acquire", "--agent", "codex")
        held = self.value()
        output = self.check(pl.HELD, self.b, "acquire")
        self.assertIn("着手中: a、ブランチ a、エージェント codex", output)
        self.assertIn(held[: pl.ID_LENGTH], output)
        self.assertEqual(self.value(), held)
        self.check(pl.OK, self.a, "release")
        self.assertNotIn("warn", self.check(pl.OK, self.b, "acquire"))
        self.assertEqual(self.record()["owner"], "b")

    def test_record_has_no_user_name_and_no_history(self):
        self.check(pl.OK, self.a, "acquire")
        raw = self.git(self.remote, "cat-file", "commit", REF)
        self.assertNotIn("ecret", raw)
        self.assertNotIn("parent", raw)
        self.assertNotIn("session", raw)
        self.assertEqual(self.git(self.remote, "ls-tree", REF), "")
        self.check(pl.OK, self.a, "acquire", "--resume", "--session", "名前")
        self.assertEqual(self.record()["session"], "名前")

    def test_nothing_is_left_in_the_clone(self):
        self.check(pl.OK, self.a, "acquire")
        before = self.git(self.b, "for-each-ref")
        self.check(pl.HELD, self.b, "acquire")
        self.assertEqual(self.git(self.b, "for-each-ref"), before)
        self.assertFalse((self.b / ".git/FETCH_HEAD").exists())
        self.assertEqual(self.git(self.b, "status", "--porcelain"), "")

    def test_pre_push_hook_does_not_run(self):
        hook = self.a / ".git/hooks/pre-push"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8", newline="\n")
        hook.chmod(0o755)
        self.check(pl.OK, self.a, "acquire")

    def test_same_owner_needs_resume(self):
        self.check(pl.OK, self.a, "acquire")
        started = self.record()["started_at"]
        self.assertIn("--resume", self.check(pl.HELD, self.a, "acquire"))
        first = self.value()
        with mock.patch.object(pl, "now", return_value=pl.now().replace(year=2099)):
            self.check(pl.OK, self.a, "acquire", "--resume")
        self.assertNotEqual(self.value(), first)
        self.assertEqual(self.record()["started_at"], started)
        self.check(pl.HELD, self.b, "acquire", "--resume")

    def test_release(self):
        self.assertIn("ロックが無い", self.check(pl.FAILED, self.a, "release"))
        self.check(pl.OK, self.a, "acquire")
        self.check(pl.HELD, self.b, "release")
        self.check(pl.OK, self.a, "release")
        released = self.value()
        self.check(pl.OK, self.a, "release")
        self.assertEqual(self.value(), released)

    def test_owner(self):
        self.git(self.a, "switch", "-q", "--detach")
        self.assertIn("planLock.owner", self.check(pl.FAILED, self.a, "acquire"))
        self.git(self.a, "config", "planLock.owner", "desk")
        self.check(pl.OK, self.a, "acquire")
        self.assertEqual((self.record()["owner"], self.record()["branch"]), ("desk", None))

    def test_list(self):
        self.assertIn("ロックは無い", self.check(pl.OK, self.a, "list"))
        self.check(pl.OK, self.a, "acquire")
        self.check(pl.OK, self.a, "acquire", plan="plans/bar.md")
        self.check(pl.OK, self.a, "release", plan="plans/bar.md")
        lines = self.check(pl.OK, self.b, "list").splitlines()
        self.assertEqual(len(lines), 2)
        self.assertRegex(lines[0], "^plans/bar: 解放済み: .*ブランチ a、")
        self.assertRegex(lines[1], "^plans/foo: 着手中: a、.*0分")

    def test_unreadable_record(self):
        tree = self.git(self.a, "rev-parse", "HEAD^{tree}")
        for message in ("not json", "[]", '{"version": 2, "state": "held"}'):
            with self.subTest(message):
                commit = self.git(self.a, "commit-tree", tree, "-m", message)
                self.git(self.a, "push", "-qf", "origin", f"{commit}:{REF}")
                self.assertIn("記録を読めない", self.check(pl.OK, self.b, "list"))
                self.check(pl.FAILED, self.b, "acquire")
                self.assertEqual(self.value(), commit)


class PlanPathTests(LockCase):
    def test_files_of_one_plan_share_a_lock(self):
        self.check(pl.OK, self.a, "acquire", plan="plans/foo/01-api.md")
        self.check(pl.HELD, self.b, "acquire", plan="plans/foo/00-overview.md")
        self.check(pl.OK, self.a, "acquire", plan="plans/bar")
        self.check(pl.HELD, self.b, "acquire", plan="plans/bar.md")
        self.assertTrue(self.value("refs/plan-locks/plans/bar"))

    def test_not_a_plan(self):
        (self.a / "plans/AGENTS.md").write_text("x\n", encoding="utf-8")
        for plan in ("plans", "plans/missing", "plans/missing.md", "plans/AGENTS.md"):
            with self.subTest(plan):
                self.check(pl.FAILED, self.a, "acquire", plan=plan)
        self.assertEqual(self.value("refs/plan-locks"), "")

    def test_names_git_does_not_allow(self):
        for plan in (".x/plans/a b.lock.md", "計画/在庫 100%..md", "p/a~^@{b}.md"):
            with self.subTest(plan):
                path = self.a / plan
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("x\n", encoding="utf-8")
                self.check(pl.OK, self.a, "acquire", plan=plan)
                self.assertIn(plan.removesuffix(".md") + ": ", self.check(pl.OK, self.b, "list"))

    def test_two_plan_folders(self):
        (self.a / "threads/planning/foo").mkdir(parents=True)
        (self.a / "threads/planning/foo/00-overview.md").write_text("x\n", encoding="utf-8")
        self.check(pl.OK, self.a, "acquire", plan="threads/planning/foo")
        self.check(pl.OK, self.b, "acquire")

    def test_deleted_plan(self):
        self.check(pl.OK, self.a, "acquire")
        shutil.rmtree(self.a / "plans")
        self.check(pl.OK, self.a, "delete")
        self.assertEqual(self.value(), "")


class TakeoverDeleteTests(LockCase):
    def take(self, code, owner="a", lock=None):
        lock = lock or self.value()[: pl.ID_LENGTH]
        return self.check(code, self.b, "takeover", "--from", owner, "--lock", lock)

    def test_takeover(self):
        self.check(pl.OK, self.a, "acquire")
        self.take(pl.HELD, owner="c")
        self.take(pl.HELD, lock="0123456")
        shown = self.value()
        self.check(pl.OK, self.a, "acquire", "--resume")
        self.take(pl.HELD, lock=shown)  # changed since it was shown
        self.take(pl.OK)
        self.assertEqual(self.record()["owner"], "b")
        self.check(pl.HELD, self.a, "release")

    def test_takeover_needs_a_lock_of_someone_else(self):
        self.take(pl.FAILED, lock="0123456")
        self.check(pl.OK, self.b, "acquire")
        self.take(pl.FAILED, owner="b")
        self.check(pl.OK, self.b, "release")
        self.take(pl.FAILED, owner="b")

    def test_delete(self):
        self.check(pl.OK, self.a, "delete")
        self.check(pl.OK, self.a, "acquire")
        self.check(pl.HELD, self.b, "delete")
        self.check(pl.OK, self.a, "delete")
        self.assertEqual(self.value(), "")
        self.check(pl.OK, self.a, "acquire")
        self.check(pl.OK, self.a, "release")
        self.check(pl.OK, self.b, "delete")
        self.assertEqual(self.value(), "")


class ProgressTests(LockCase):
    def test_unmerged_progress_of_the_last_owner(self):
        self.check(pl.OK, self.a, "acquire")
        commit = self.commit(self.a)
        self.git(self.a, "push", "-q", "origin", "a")
        self.assertNotIn("warn", self.check(pl.OK, self.a, "release"))
        output = self.check(pl.OK, self.b, "acquire")
        self.assertIn(f"前の進捗 {commit[: pl.ID_LENGTH]} が今の HEAD に入っていない", output)
        self.assertIn("ブランチ a", output)
        self.check(pl.OK, self.b, "release")
        self.check(pl.OK, self.b, "delete")

        self.check(pl.OK, self.a, "acquire")
        self.check(pl.OK, self.a, "release")
        self.git(self.b, "pull", "-q", "origin", "a")
        self.assertNotIn("warn", self.check(pl.OK, self.b, "acquire"))

    def test_unpushed_progress(self):
        self.check(pl.OK, self.a, "acquire")
        self.commit(self.a)
        self.assertIn("ほかの端末から見えない", self.check(pl.OK, self.a, "release"))
        self.assertIn("手元にもリモートの", self.check(pl.OK, self.b, "acquire"))

    def test_progress_merged_into_another_branch_is_visible(self):
        self.check(pl.OK, self.a, "acquire")
        self.commit(self.a)
        self.git(self.a, "push", "-q", "origin", "a:main")
        self.git(self.a, "switch", "-qc", "later")
        self.commit(self.a)
        self.git(self.a, "push", "-q", "origin", "later:main")
        self.git(self.a, "switch", "-q", "a")
        self.assertNotIn("warn", self.check(pl.OK, self.a, "release"))

    def test_takeover_looks_at_the_pushed_branch(self):
        self.check(pl.OK, self.a, "acquire")
        commit = self.commit(self.a)
        self.git(self.a, "push", "-q", "origin", "a")
        lock = self.value()
        output = self.check(pl.OK, self.b, "takeover", "--from", "a", "--lock", lock)
        self.assertIn(commit[: pl.ID_LENGTH], output)


class FailureTests(LockCase):
    def test_simultaneous_acquire(self):
        """The other clone gets the lock between the read and the push."""
        original = pl.Locks.push

        def push(locks, *args):
            with mock.patch.object(pl.Locks, "push", original):
                self.check(pl.OK, self.b, "acquire")
            return original(locks, *args)

        with mock.patch.object(pl.Locks, "push", push):
            output = self.check(pl.HELD, self.a, "acquire")
        self.assertIn("着手中: b", output)
        self.assertEqual(self.record()["owner"], "b")

    def test_lost_response(self):
        original = pl.Git.run

        def run(git, *args, **kwargs):
            result = original(git, *args, **kwargs)
            return (None, "", "timeout") if args[0] == "push" else result

        with mock.patch.object(pl.Git, "run", run):
            self.check(pl.OK, self.a, "acquire")
        self.assertEqual(self.record()["owner"], "a")

    def test_remote_that_accepts_only_branches(self):
        self.reject_locks()
        output = self.check(pl.FAILED, self.a, "acquire")
        self.assertIn("ブランチ以外への push", output)
        self.assertIn(pl.GUIDE, output)
        self.check(pl.OK, self.a, "list")
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_REMOTE": "true"}):
            self.assertIn("クラウド環境", self.check(pl.FAILED, self.a, "acquire"))

    def test_unreachable_remote(self):
        self.git(self.a, "remote", "set-url", "origin", str(self.base / "missing.git"))
        for command in ("list", "acquire", "release", "delete"):
            with self.subTest(command):
                self.check(pl.FAILED, self.a, command)
        self.check(pl.FAILED, self.b, "acquire", "--remote", "nowhere")

    @unittest.skipIf(os.name == "nt", "uses a shell script as the transport")
    def test_timeout(self):
        script = self.base / "ssh"
        script.write_text("#!/bin/sh\nsleep 30\n", encoding="utf-8")
        script.chmod(0o755)
        self.git(self.a, "remote", "set-url", "origin", "ssh://example.invalid/x.git")
        started = time.monotonic()
        with mock.patch.dict(os.environ, {"GIT_SSH": str(script)}):
            output = self.check(pl.FAILED, self.a, "acquire", "--timeout", "0.5")
        self.assertIn("0.5 秒以内", output)
        self.assertLess(time.monotonic() - started, 10)


if __name__ == "__main__":
    unittest.main()
