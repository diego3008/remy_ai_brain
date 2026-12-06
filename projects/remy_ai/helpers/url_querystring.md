---
project: remy_ai
covers: [src/helpers/url_querystring.py]
commit: be39129
taken: 2026-11-29
---

# url_querystring

`build_url_with_model(url: str, model: Any) -> str` merges a model's fields into a URL's query string. Registered as `helpers["url_query"]`.

## Why it exists

remy_api's list endpoints take their filters as query parameters (for example `GET /api/v1/dishes?menu_id=3&business_id=1`; see `projects/connection.md`). A Pydantic model describes the filters, and this helper turns it into the URL. **`helpers/remy_api_client.py` calls it** for every request (`helpers/remy_api_client.md`), with the models in `models/menu.md`.

## Behavior

- Accepts a Pydantic v2 model (`model_dump`), a Pydantic v1 model (`dict`), a dataclass, a plain dict, or any object with `__dict__`. Anything else raises `TypeError`.
- Keeps the query parameters the URL already has.
- Model fields are merged on top, and **a model field wins** on a key collision.
- Fields whose value is `None` are left out.
- Lists become repeated parameters (`doseq=True`).

## Gotchas

- Values are stringified by `urlencode`. A boolean becomes `True`, so the URL has `is_available=True`; remy_api reads that as true (Pydantic accepts it). Check enums and dates before sending them to remy_api, whose filters are typed (`status`, `business_id`, `b_active`).
- It has no test of its own. `tests/test_remy_api_client.py` pins the URLs it builds for menus and dishes.
