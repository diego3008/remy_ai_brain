---
project: remy_ai
covers: [src/helpers/remy_api_client.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# remy_api_client

The code in remy_ai that calls remy_api. Registered as `helpers["remy_api_get_all"]` and `helpers["remy_api_post"]`.

## What it provides

| Name | Purpose |
|---|---|
| `get_client()` | Builds an `httpx.AsyncClient` with `base_url=REMY_API_URL` (`settings.md`) and a fixed 10 s timeout. Tests patch this name with an `httpx.MockTransport` client, the same "patch the name in the module that uses it" pattern as the RAG tests |
| `get_all_pages(path, filters, row_model)` | `GET`s a list endpoint and returns a list of `row_model` objects |
| `post_json(path, body, row_model)` | `POST`s a Pydantic body (fields that are `None` are left out) and returns the created row as `row_model` |
| `RemyApiError` | The one error type it raises. `.status` is the HTTP status when remy_api answered, `None` for a network failure or timeout |
| `RemyApiConflict` | A `RemyApiError` for a 409 (for a customer, the same business and phone) |

## Behavior of `get_all_pages`

- Builds each URL with `build_url_with_model(path, filters)` (`helpers/url_querystring.md`), with `limit=200` (remy_api's maximum) and an `offset` that grows by 200. `None` filters are left out.
- remy_api sends **no total count**, so it stops at the first page with fewer than 200 rows. A list of exactly 200 costs one more request, which returns `[]`.
- It stops after `MAX_PAGES = 25` pages (5000 rows) and keeps what it has.
- Rows are validated with the Pydantic model (`models/menu.md`). `price` arrives as a JSON string and becomes a `Decimal`.
- A network error, timeout, non-2xx status, a body that is not JSON, a body that is not a list, or a row that does not fit the model raises `RemyApiError`.

## Gotchas

- `urlencode` writes booleans as `True`, so the URL has `is_available=True`. remy_api reads it as true (Pydantic's bool parser accepts it), and a test pins the exact URL.
- `GET` (lists) and `POST` exist. `PATCH` and `DELETE` do not; the customer flow never changes a stored customer.
- There is no authentication: `/api/v1` has none (`docs/brain-3/plan.md`, D8).
- No retries.
- A `+` in a phone is sent as `%2B` (pinned by `tests/test_customers_client.py`); a raw `+` would read as a space.
- `post_json` returns the parsed row on 201 and raises on 409, any other 4xx or 5xx, a timeout, or a body that does not fit the model.
