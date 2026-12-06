import os
import subprocess
from pathlib import Path


def git(repo: Path, *args: str, env: dict[str, str] | None = None) -> str:
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=test", "-c", "user.email=test@example.com",
         "-c", "commit.gpgsign=false", *args],
        check=True, capture_output=True, text=True, env={**os.environ, **(env or {})},
    )
    return result.stdout.strip()


def commit_all(repo: Path, message: str, date: str | None = None) -> str:
    """Commit everything, move the local origin/main ref to it, return the sha.

    `date` (ISO 8601) back-dates the commit, to test refs that are older than a day.
    """
    git(repo, "add", "-A")
    env = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date} if date else None
    git(repo, "commit", "-m", message, env=env)
    sha = git(repo, "rev-parse", "HEAD")
    git(repo, "update-ref", "refs/remotes/origin/main", sha)
    return sha


def make_repo(path: Path, date: str | None = None) -> str:
    """Create a throwaway repo with src/a.py, src/b.py and other.py. Returns the first commit sha."""
    (path / "src").mkdir(parents=True)
    git(path, "init", "-b", "main")
    (path / "src" / "a.py").write_text("a = 1\n")
    (path / "src" / "b.py").write_text("b = 1\n")
    (path / "other.py").write_text("other = 1\n")
    return commit_all(path, "initial", date)
