import subprocess
from pathlib import Path

import pytest

from check_docs import StampResult, check_stamp


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def commit_all(repo: Path, message: str) -> str:
    """Commit everything, move the local origin/main ref to it, return the sha."""
    git(repo, "add", "-A")
    git(repo, "commit", "-m", message)
    sha = git(repo, "rev-parse", "HEAD")
    git(repo, "update-ref", "refs/remotes/origin/main", sha)
    return sha


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, str]:
    """A throwaway repo with one commit. Returns (path, first commit sha)."""
    path = tmp_path / "project"
    (path / "src").mkdir(parents=True)
    git(path, "init", "-b", "main")
    (path / "src" / "a.py").write_text("a = 1\n")
    (path / "src" / "b.py").write_text("b = 1\n")
    (path / "other.py").write_text("other = 1\n")
    return path, commit_all(path, "initial")


def test_fresh_when_nothing_changed(repo):
    path, sha = repo

    result = check_stamp(path, sha, ["src/a.py", "src/b.py"])

    assert result.status == "fresh"
    assert result.changed == 0


def test_stale_counts_changed_files(repo):
    path, sha = repo
    (path / "src" / "a.py").write_text("a = 2\n")
    commit_all(path, "change a")

    result = check_stamp(path, sha, ["src/a.py", "src/b.py"])

    assert result.status == "stale"
    assert result.changed == 1


def test_change_outside_covers_stays_fresh(repo):
    path, sha = repo
    (path / "other.py").write_text("other = 2\n")
    commit_all(path, "change something the doc does not cover")

    result = check_stamp(path, sha, ["src/a.py"])

    assert result.status == "fresh"


def test_unknown_commit(repo):
    path, _ = repo

    result = check_stamp(path, "deadbeef" * 5, ["src/a.py"])

    assert result.status == "unknown-commit"


def test_bad_covers_path_never_existed(repo):
    path, sha = repo

    result = check_stamp(path, sha, ["src/a.py", "src/nope.py"])

    assert result.status == "bad-covers"
    assert "src/nope.py" in result.detail


def test_empty_covers_is_an_error_not_a_whole_repo_diff(repo):
    path, sha = repo
    (path / "other.py").write_text("other = 2\n")
    commit_all(path, "change something")

    result = check_stamp(path, sha, [])

    assert result.status == "bad-covers"


@pytest.mark.parametrize("kind", ["absent", "not-a-git-repo"])
def test_missing_repo(tmp_path, kind):
    path = tmp_path / "nowhere"
    if kind == "not-a-git-repo":
        path.mkdir()

    result = check_stamp(path, "abc1234", ["src/a.py"])

    assert result.status == "missing-repo"


def test_deleted_covered_file_is_stale(repo):
    path, sha = repo
    git(path, "rm", "src/a.py")
    commit_all(path, "delete a")

    result = check_stamp(path, sha, ["src/a.py"])

    assert result.status == "stale"
    assert result.changed == 1


def test_stamp_result_is_frozen():
    result = StampResult("fresh", 0, "")

    with pytest.raises(AttributeError):
        result.status = "stale"  # type: ignore[misc]
