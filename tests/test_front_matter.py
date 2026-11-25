import sys
from pathlib import Path

import pytest

# scripts/ is not a package; make check_docs importable. (The plan moves this
# into tests/conftest.py once more test files need it.)
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from check_docs import FrontMatterError, parse_front_matter  # noqa: E402


def test_scalars_and_list():
    text = (
        "---\n"
        "project: remy_ai\n"
        "commit: 9f1eae5\n"
        "covers: [src/a.py, src/b.py]\n"
        "---\n"
        "# Body\n"
    )

    assert parse_front_matter(text) == {
        "project": "remy_ai",
        "commit": "9f1eae5",
        "covers": ["src/a.py", "src/b.py"],
    }


def test_empty_list():
    text = "---\ncovers: []\n---\n"

    assert parse_front_matter(text) == {"covers": []}


def test_nested_inline_mapping():
    text = (
        "---\n"
        "id: R-1\n"
        "implemented_in:\n"
        "  remy_api: { paths: [src/api/routes/orders.py], commit: f6f3b6b }\n"
        "  remy_ai:  { paths: [], commit: }\n"
        "---\n"
    )

    assert parse_front_matter(text) == {
        "id": "R-1",
        "implemented_in": {
            "remy_api": {"paths": ["src/api/routes/orders.py"], "commit": "f6f3b6b"},
            "remy_ai": {"paths": [], "commit": ""},
        },
    }


def test_comment_stripped():
    text = "---\ncommit: 9f1eae5   # commit of origin/main the doc was verified against\n---\n"

    assert parse_front_matter(text) == {"commit": "9f1eae5"}


def test_no_front_matter_returns_empty():
    assert parse_front_matter("# Just a title\n\nSome text.\n") == {}


def test_unclosed_front_matter_raises():
    text = "---\nproject: remy_ai\ncommit: 9f1eae5\n# Body that never closes the block\n"

    with pytest.raises(FrontMatterError):
        parse_front_matter(text)
