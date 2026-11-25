from pathlib import Path

from check_docs import parse_front_matter

RULES = Path(__file__).resolve().parent.parent / "rules"


def test_template_parses_to_spec_shape():
    front_matter = parse_front_matter((RULES / "_template.md").read_text())

    assert front_matter["id"] == "R-0"
    assert front_matter["title"]
    assert front_matter["status"] == "draft"
    assert front_matter["decided"] == ""
    assert front_matter["applies_to"] == ["remy_api", "remy_ai"]
    assert front_matter["implemented_in"] == {
        "remy_api": {"paths": [], "commit": ""},
        "remy_ai": {"paths": [], "commit": ""},
    }
    # No top-level stamp keys, so check_docs.py skips the template.
    assert "project" not in front_matter
    assert "commit" not in front_matter


def test_readme_documents_statuses():
    readme = (RULES / "README.md").read_text()

    for status in ("draft", "agreed", "implemented"):
        assert status in readme
