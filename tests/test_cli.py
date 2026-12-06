from pathlib import Path

import pytest

from check_docs import main
from git_helpers import commit_all, make_repo


@pytest.fixture(autouse=True)
def no_ambient_repos(monkeypatch):
    """Tests must name their repos explicitly, never fall back to the real worktrees."""
    monkeypatch.delenv("REMY_AI_REPO", raising=False)
    monkeypatch.delenv("REMY_API_REPO", raising=False)


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """A hippocamp-shaped tree (projects/ and rules/) kept apart from the repo under test."""
    path = tmp_path / "hippocamp"
    (path / "projects" / "remy_ai").mkdir(parents=True)
    (path / "projects" / "remy_api").mkdir(parents=True)
    (path / "rules").mkdir()
    return path


def write(root: Path, rel: str, text: str) -> None:
    (root / rel).write_text(text)


def doc(project: str, commit: str, covers: str = "src/a.py") -> str:
    return f"---\nproject: {project}\ncovers: [{covers}]\ncommit: {commit}\ntaken: 2026-11-24\n---\n# Doc\n"


def line_for(out: str, rel: str) -> str:
    matches = [line for line in out.splitlines() if rel in line]
    assert matches, f"no output line mentions {rel}:\n{out}"
    return matches[0]


def test_all_fresh_exit_0(root, repo, monkeypatch, capsys):
    path, sha = repo
    monkeypatch.setenv("REMY_AI_REPO", str(path))
    write(root, "projects/remy_ai/main_graph.md", doc("remy_ai", sha))

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 0
    assert line_for(out, "projects/remy_ai/main_graph.md").startswith("fresh")
    assert "git fetch" not in out


def test_stale_doc_exit_1_and_names_file(root, repo, monkeypatch, capsys):
    path, sha = repo
    monkeypatch.setenv("REMY_AI_REPO", str(path))
    write(root, "projects/remy_ai/main_graph.md", doc("remy_ai", sha))
    (path / "src" / "a.py").write_text("a = 2\n")
    commit_all(path, "change a")

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 1
    assert line_for(out, "projects/remy_ai/main_graph.md").startswith("stale")


def test_doc_without_commit_is_skipped(root, capsys):
    write(root, "projects/remy_ai/backlog.md", "# Backlog\n\nNo front matter here.\n")

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 0
    assert line_for(out, "projects/remy_ai/backlog.md").startswith("skipped (no stamp)")


def test_malformed_front_matter_reports_file_and_exit_1(root, capsys):
    write(root, "projects/remy_ai/broken.md", "---\nproject: remy_ai\ncommit: 9f1eae5\n# never closed\n")

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 1
    assert line_for(out, "projects/remy_ai/broken.md").startswith("error")


@pytest.mark.parametrize("project, env_var", [("remy_ai", "REMY_AI_REPO"), ("remy_api", "REMY_API_REPO")])
def test_missing_repo_names_env_var(root, tmp_path, monkeypatch, capsys, project, env_var):
    monkeypatch.setenv(env_var, str(tmp_path / "nowhere"))
    write(root, f"projects/{project}/some_doc.md", doc(project, "abc1234"))

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 1
    assert "missing-repo" in line_for(out, f"projects/{project}/some_doc.md")
    assert env_var in out


def test_rule_with_empty_paths_not_checked(root, capsys):
    write(root, "rules/R-1-delivery-address.md", (
        "---\nid: R-1\ntitle: Delivery orders need an address\nstatus: draft\ndecided:\n"
        "applies_to: [remy_api, remy_ai]\nimplemented_in:\n"
        "  remy_api: { paths: [], commit: }\n  remy_ai: { paths: [], commit: }\n---\n"
    ))

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 0
    assert line_for(out, "rules/R-1-delivery-address.md").startswith("skipped (no stamp)")


def test_rule_with_implemented_paths_goes_stale(root, repo, monkeypatch, capsys):
    path, sha = repo
    monkeypatch.setenv("REMY_API_REPO", str(path))
    write(root, "rules/R-1-delivery-address.md", (
        "---\nid: R-1\ntitle: Delivery orders need an address\nstatus: implemented\ndecided: 2026-11-24\n"
        "applies_to: [remy_api, remy_ai]\nimplemented_in:\n"
        f"  remy_api: {{ paths: [src/a.py], commit: {sha} }}\n  remy_ai: {{ paths: [], commit: }}\n---\n"
    ))
    (path / "src" / "a.py").write_text("a = 2\n")
    commit_all(path, "change a")

    code = main([], root=root)

    out = capsys.readouterr().out
    assert code == 1
    assert line_for(out, "rules/R-1-delivery-address.md").startswith("stale")


def test_fetch_hint_when_ref_older_than_a_day(root, tmp_path, monkeypatch, capsys):
    old_repo = tmp_path / "old"
    sha = make_repo(old_repo, date="2001-01-01T00:00:00")
    monkeypatch.setenv("REMY_AI_REPO", str(old_repo))
    write(root, "projects/remy_ai/one.md", doc("remy_ai", sha))
    write(root, "projects/remy_ai/two.md", doc("remy_ai", sha, covers="src/b.py"))

    main([], root=root)

    out = capsys.readouterr().out
    assert out.count("git fetch") == 1  # once per repo, not once per doc


def test_summary_line_counts(root, repo, monkeypatch, capsys):
    path, sha = repo
    monkeypatch.setenv("REMY_AI_REPO", str(path))
    write(root, "projects/remy_ai/fresh.md", doc("remy_ai", sha, covers="src/b.py"))
    write(root, "projects/remy_ai/stale.md", doc("remy_ai", sha, covers="src/a.py"))
    write(root, "projects/remy_ai/backlog.md", "# Backlog\n")
    (path / "src" / "a.py").write_text("a = 2\n")
    commit_all(path, "change a")

    main([], root=root)

    last = [line for line in capsys.readouterr().out.splitlines() if line.strip()][-1]
    assert "1 fresh" in last
    assert "1 stale" in last
    assert "1 skipped" in last
