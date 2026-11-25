"""Report which hippocamp docs are stale against the code they describe.

Stdlib only; run with `uv run scripts/check_docs.py`.
"""

import re

_COMMENT = re.compile(r"(^|\s)#.*$")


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
