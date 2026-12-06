import sys
from pathlib import Path

import pytest

# scripts/ is not a package; make check_docs importable from every test file.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from git_helpers import make_repo  # noqa: E402


@pytest.fixture
def repo(tmp_path: Path) -> tuple[Path, str]:
    """A throwaway repo with one commit. Returns (path, first commit sha)."""
    path = tmp_path / "project"
    return path, make_repo(path)
