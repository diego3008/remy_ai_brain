---
project: remy_ai
covers: [src/models/menu.py]
commit: be39129
taken: 2026-11-29
---

# models/menu

Pydantic models that mirror remy_api's menu and dish endpoints. The folder `src/models/` is the one `AGENTS.md` describes ("models based in the API"); this is its first file.

| Model | Role |
|---|---|
| `MenuFilters` | Query of `GET /api/v1/menus`: `business_id`, `is_active`, `limit`, `offset` |
| `DishFilters` | Query of `GET /api/v1/dishes`: `business_id`, `menu_id`, `is_available`, `limit`, `offset` |
| `MenuRead` | One menu: `id`, `name`, `is_active` |
| `DishRead` | One dish: `id`, `menu_id`, `name`, `description` (nullable), `price` (`Decimal`), `is_available` |

The filter models go to `build_url_with_model`, which leaves out `None` values. The read models validate what remy_api returns; extra fields (`created_at`, `business_id`, and so on) are ignored.

## Gotchas

- remy_api sends `price` as a JSON **string** (`"55.50"`). Pydantic turns it into a `Decimal`; never compare it as text.
- A row missing a required field (a dish without `name`) fails validation, and `get_all_pages` raises `RemyApiError` for the whole list.
- The shapes come from remy_api's `MenuRead` and `DishRead`; if those change, change these (`projects/remy_api/menus-and-dishes.md`).
