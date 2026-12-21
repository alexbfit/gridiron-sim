""".github/scripts/publish.sh: a job's commit reaches its branch even when another run changed the same files first.
Real git repositories in a temp folder, no network."""
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / ".github" / "scripts" / "publish.sh"
WORKFLOWS = SCRIPT.parent.parent / "workflows"
ENV = {**os.environ, "PUBLISH_WAIT": "0", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
       "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}


def git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, env=ENV, check=True, capture_output=True, text=True).stdout


def commit(cwd, msg, files):
    for f, txt in files.items():
        if txt is None:
            (cwd / f).unlink()
        else:
            (cwd / f).write_text(txt)
    git(cwd, "add", "-A", *files)
    git(cwd, "commit", "-qm", msg)


def publish(cwd):
    return subprocess.run(["bash", str(SCRIPT)], cwd=cwd, env=ENV, capture_output=True, text=True)


@pytest.fixture
def repos(tmp_path):
    git(tmp_path, "init", "-q", "--bare", "-b", "main", "origin.git")
    for n in ("job", "other"):
        git(tmp_path, "clone", "-q", "origin.git", n)
        git(tmp_path / n, "checkout", "-q", "-B", "main")
    job, other = tmp_path / "job", tmp_path / "other"
    commit(job, "base", {"board.json": '{"v": 0}\n', "x_log.csv": "h\n1\n", "table.csv": "h\na\n", "code.py": "a\n", "gone.json": "1\n"})
    git(job, "push", "-q", "origin", "main")
    git(other, "pull", "-q", "origin", "main")
    return job, other


def show(repo, f):
    git(repo, "fetch", "-q", "origin")
    return git(repo, "show", f"origin/main:{f}")


def test_conflict_keeps_this_runs_file_and_both_sides_of_logs(repos):
    job, other = repos
    commit(other, "other run", {"board.json": '{"v": 1}\n', "x_log.csv": "h\n1\n2\n", "table.csv": "h\nb\n", "code.py": "b\n"})
    git(other, "push", "-q", "origin", "main")
    commit(job, "this run", {"board.json": '{"v": 2}\n', "x_log.csv": "h\n1\n3\n", "table.csv": "h\nc\n", "props.json": "paid\n"})
    (job / "gone.json").write_text("local edit, not committed\n")
    r = publish(job)
    assert r.returncode == 0, r.stdout + r.stderr
    assert show(job, "board.json") == '{"v": 2}\n' and show(job, "table.csv") == "h\nc\n"
    assert show(job, "x_log.csv").splitlines() == ["h", "1", "2", "3"]
    assert show(job, "props.json") == "paid\n" and show(job, "code.py") == "b\n"       # new file lands, their other work stays
    assert (job / "gone.json").read_text() == "local edit, not committed\n"            # uncommitted changes survive
    git(job, "checkout", "-q", "gone.json")
    commit(job, "a later step", {"pool.json": "1\n"})                                  # the repository is usable afterwards
    assert publish(job).returncode == 0 and show(job, "pool.json") == "1\n"


def test_two_commits_and_a_deletion(repos):
    job, other = repos
    commit(other, "other run", {"board.json": '{"v": 1}\n', "gone.json": "2\n"})
    git(other, "push", "-q", "origin", "main")
    commit(job, "one", {"board.json": '{"v": 2}\n'})
    commit(job, "two", {"board.json": '{"v": 3}\n', "gone.json": None})
    r = publish(job)
    assert r.returncode == 0, r.stdout + r.stderr
    assert show(job, "board.json") == '{"v": 3}\n'
    assert "gone.json" not in git(job, "ls-tree", "--name-only", "origin/main")


def test_a_branch_run_never_pushes_to_main(repos):
    job, _ = repos
    git(job, "checkout", "-q", "-b", "claude/test")
    git(job, "push", "-q", "origin", "claude/test")
    commit(job, "branch only", {"board.json": '{"v": 9}\n'})
    assert publish(job).returncode == 0
    assert show(job, "board.json") == '{"v": 0}\n' and git(job, "show", "origin/claude/test:board.json") == '{"v": 9}\n'


def test_failure_is_reported_and_leaves_the_branch_clean(repos):
    job, _ = repos
    git(job, "remote", "set-url", "--push", "origin", "/nonexistent")
    commit(job, "x", {"board.json": '{"v": 5}\n'})
    r = publish(job)
    assert r.returncode == 1 and "publish failed" in r.stdout
    assert git(job, "symbolic-ref", "--short", "HEAD").strip() == "main"


def test_every_workflow_uses_it():
    """`git pull --rebase || true; git push` lost commits on 12/16, 12/20 and 12/21."""
    for p in WORKFLOWS.glob("*.yml"):
        for line in p.read_text().splitlines():
            assert "git pull" not in line, f"{p.name}: use .github/scripts/publish.sh"
            assert "git push" not in line or 'origin "$B"' in line, f"{p.name}: use .github/scripts/publish.sh"
