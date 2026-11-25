---
project: remy_ai
covers: [src/helpers/url_querystring.py]
commit: 9f1eae5
taken: 2026-11-24
---

# url_querystring

`build_url_with_model(url: str, model: Any) -> str` merges a model's fields into a URL's query string. Registered as `helpers["url_query"]`.

## Why it exists

It is prep for the planned direction of remy_ai calling remy_api's list endpoints, which take their filters as query parameters (for example `GET /api/v1/dishes?menu_id=3&business_id=1`; see `projects/connection.md`). A Pydantic model describes the filters, and this helper turns it into the URL. **Nothing calls it yet.**

## Behavior

- Accepts a Pydantic v2 model (`model_dump`), a Pydantic v1 model (`dict`), a dataclass, a plain dict, or any object with `__dict__`. Anything else raises `TypeError`.
- Keeps the query parameters the URL already has.
- Model fields are merged on top, and **a model field wins** on a key collision.
- Fields whose value is `None` are left out.
- Lists become repeated parameters (`doseq=True`).

## Gotchas

- Values are stringified by `urlencode`. Check how enums, dates and booleans come out before sending them to remy_api, whose filters are typed (`status`, `business_id`, `b_active`).
- There are no tests for it in `tests/` at this commit.
