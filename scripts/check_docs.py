"""Report which hippocamp docs are stale against the code they describe.

Stdlib only; run with `uv run scripts/check_docs.py`.
"""

import argparse
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

_COMMENT = re.compile(r"(^|\s)#.*$")

# project -> (environment variable that overrides the repo path, default path)
_REPOS = {
    "remy_ai": ("REMY_AI_REPO", "~/orca/workspaces/remy_ai/featherduster"),
    "remy_api": ("REMY_API_REPO", "~/orca/workspaces/remy_api/silverside"),
}
_REF = "origin/main"
_REF_MAX_AGE_SECONDS = 24 * 60 * 60


@dataclass(frozen=True)
class StampResult:
    """Outcome of comparing a doc's stamped commit with the repo's current ref.

    status is one of: fresh, stale, unknown-commit, bad-covers, missing-repo.
    changed counts files under `covers` that differ between the stamp and the ref.
    """

    status: str
    changed: int
    detail: str


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", "-C", str(repo), *args], check=False, capture_output=True, text=True)


def check_stamp(repo: Path, commit: str, covers: list[str], ref: str = "origin/main") -> StampResult:
    if not repo.is_dir() or _git(repo, "rev-parse", "--git-dir").returncode != 0:
        return StampResult("missing-repo", 0, f"{repo} is not a git repository")

    # A value starting with '-' would be read by git as an option, never as a commit.
    if commit.startswith("-") or _git(repo, "cat-file", "-e", f"{commit}^{{commit}}").returncode != 0:
        return StampResult("unknown-commit", 0, f"commit {commit!r} not found in {repo}")

    # With no pathspec, `git diff` would compare the whole repo, so an empty list is an error.
    if not covers:
        return StampResult("bad-covers", 0, "no covers listed")

    for path in covers:
        listed = _git(repo, "ls-tree", "-r", "--name-only", commit, "--", path)
        if listed.returncode != 0 or not listed.stdout.strip():
            return StampResult("bad-covers", 0, f"{path} does not exist at {commit}")

    diff = _git(repo, "diff", "--name-only", f"{commit}..{ref}", "--", *covers)
    if diff.returncode != 0:
        return StampResult("unknown-commit", 0, f"cannot compare {commit} with {ref} in {repo}")

    changed = len([line for line in diff.stdout.splitlines() if line.strip()])
    return StampResult("stale" if changed else "fresh", changed, "")


class FrontMatterError(ValueError):
    """Front matter is malformed or uses a shape this parser does not support."""


def parse_front_matter(text: str) -> dict[str, object]:
    """Parse the front matter block at the top of a markdown file.

    Returns {} when the text has no front matter. Supported shapes only:
      key: scalar
      key: [a, b]
      key:
        sub: { paths: [a], commit: abc }
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    try:
        end = next(i for i in range(1, len(lines)) if lines[i].strip() == "---")
    except StopIteration:
        raise FrontMatterError("front matter opened with '---' but never closed") from None

    result: dict[str, object] = {}
    current: str | None = None  # top-level key that owns the indented lines below it

    for number, raw in enumerate(lines[1:end], start=2):
        line = _COMMENT.sub("", raw).rstrip()
        if not line.strip():
            continue

        if line[0] in " \t":
            if current is None:
                raise FrontMatterError(f"line {number}: unexpected indented line")
            nested = result[current]
            if nested == "":
                nested = result[current] = {}
            assert isinstance(nested, dict)
            name, value = _split_key(line.strip(), number)
            nested[name] = _parse_inline_mapping(value, number)
            continue

        key, value = _split_key(line, number)
        if value == "":
            result[key] = ""
            current = key
        else:
            result[key] = _parse_value(value, number)
            current = None

    return result


def _split_key(line: str, number: int) -> tuple[str, str]:
    key, sep, value = line.partition(":")
    key = key.strip()
    if not sep or not key:
        raise FrontMatterError(f"line {number}: expected 'key: value', got {line!r}")
    return key, value.strip()


def _parse_value(value: str, number: int) -> str | list[str]:
    if value.startswith("["):
        if not value.endswith("]"):
            raise FrontMatterError(f"line {number}: list is missing its closing ']'")
        inner = value[1:-1].strip()
        return [item.strip() for item in inner.split(",") if item.strip()] if inner else []
    if value.startswith("{"):
        raise FrontMatterError(f"line {number}: inline mapping is only supported under a parent key")
    return value


def _parse_inline_mapping(value: str, number: int) -> dict[str, str | list[str]]:
    if not (value.startswith("{") and value.endswith("}")):
        raise FrontMatterError(f"line {number}: expected '{{ key: value, ... }}', got {value!r}")
    inner = value[1:-1].strip()
    mapping: dict[str, str | list[str]] = {}
    for part in _split_top_level(inner):
        key, item = _split_key(part, number)
        mapping[key] = _parse_value(item, number) if item else ""
    return mapping


def _split_top_level(text: str) -> list[str]:
    """Split on commas that are not inside [...] brackets."""
    parts: list[str] = []
    depth = 0
    start = 0
    for i, char in enumerate(text):
        if char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
        elif char == "," and depth == 0:
            parts.append(text[start:i])
            start = i + 1
    parts.append(text[start:])
    return [part.strip() for part in parts if part.strip()]


@dataclass(frozen=True)
class _Target:
    """One stamp to check: a project's repo, the commit it was verified at, and the paths it covers."""

    project: str
    commit: str
    covers: list[str]
    suffix: str  # appended to the output line, to tell a rule's per-project entries apart


class _BadDoc(ValueError):
    """The front matter parsed, but does not describe a checkable stamp."""


def _targets(is_rule: bool, front_matter: dict[str, object]) -> list[_Target]:
    """The stamps a file asks us to check. Empty means the file has nothing to check."""
    if is_rule:
        implemented = front_matter.get("implemented_in", {})
        if not isinstance(implemented, dict):
            raise _BadDoc("'implemented_in' must be a mapping")
        found = []
        for project, entry in implemented.items():
            if not isinstance(entry, dict) or not entry.get("paths"):
                continue  # nothing implemented for this project yet
            paths = entry["paths"]
            if not isinstance(paths, list):
                raise _BadDoc(f"'paths' for {project} must be a list")
            found.append(_Target(project, str(entry.get("commit", "")), paths, f" [{project}]"))
        return found

    commit = front_matter.get("commit")
    if not commit:
        return []
    project = front_matter.get("project")
    covers = front_matter.get("covers", [])
    if not isinstance(project, str) or not project:
        raise _BadDoc("a stamped doc needs a 'project'")
    if not isinstance(covers, list):
        raise _BadDoc("'covers' must be a list")
    return [_Target(project, str(commit), covers, "")]


def _ref_is_old(repo: Path) -> bool:
    committed = _git(repo, "log", "-1", "--format=%ct", _REF)
    if committed.returncode != 0 or not committed.stdout.strip().isdigit():
        return False
    return time.time() - int(committed.stdout.strip()) > _REF_MAX_AGE_SECONDS


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0]).parse_args(argv)
    root = root or Path(__file__).resolve().parent.parent

    files = sorted(root.glob("projects/**/*.md")) + sorted(root.glob("rules/*.md"))
    counts = {"fresh": 0, "stale": 0, "error": 0, "skipped": 0}
    hinted_repos: set[Path] = set()
    explained_projects: set[str] = set()

    for path in files:
        rel = path.relative_to(root).as_posix()
        is_rule = path.parent.name == "rules" and path.name.startswith("R-")
        try:
            targets = _targets(is_rule, parse_front_matter(path.read_text()))
        except (FrontMatterError, _BadDoc) as problem:
            print(f"error: {rel}: {problem}")
            counts["error"] += 1
            continue

        if not targets:
            print(f"skipped (no stamp): {rel}")
            counts["skipped"] += 1
            continue

        for target in targets:
            if target.project not in _REPOS:
                print(f"error: {rel}: unknown project {target.project!r}")
                counts["error"] += 1
                continue

            env_var, default = _REPOS[target.project]
            repo = Path(os.environ.get(env_var) or default).expanduser()
            result = check_stamp(repo, target.commit, target.covers, _REF)

            if result.status == "fresh":
                print(f"fresh: {rel}{target.suffix}")
                counts["fresh"] += 1
            elif result.status == "stale":
                print(f"stale ({result.changed} files): {rel}{target.suffix}")
                counts["stale"] += 1
            else:
                print(f"{result.status}: {rel}{target.suffix}: {result.detail}")
                counts["error"] += 1

            if result.status == "missing-repo" and target.project not in explained_projects:
                explained_projects.add(target.project)
                print(f"  set {env_var} to the path of the {target.project} repo")
            elif result.status != "missing-repo" and repo not in hinted_repos:
                hinted_repos.add(repo)
                if _ref_is_old(repo):
                    print(f"hint: {_REF} in {repo} is more than a day old; run git fetch there")

    print(", ".join(f"{counts[name]} {name}" for name in ("fresh", "stale", "error", "skipped")))
    return 0 if counts["stale"] == 0 and counts["error"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
