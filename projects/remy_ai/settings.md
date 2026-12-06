---
project: remy_ai
covers: [src/settings.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# settings

Environment variables remy_ai needs to call remy_api. `langgraph.json` already loads `.env`, so they go there. Neither is a secret.

| Variable | Rule |
|---|---|
| `REMY_API_URL` | Required, non-empty. A trailing `/` is stripped. For example `http://localhost:8000` |
| `BUSINESS_ID` | Required, a positive integer. Which business this deployment serves |
| `DEFAULT_COUNTRY_CODE` | Optional, 1 to 3 digits, a leading `+` is accepted. Default `52`. Added to a 10-digit phone (`helpers/phone.md`) |

`load_settings()` returns a frozen `Settings(remy_api_url, business_id, default_country_code)`, or raises `SettingsError` that names the variable.

## Where it runs

- `main_graph.py` calls `load_settings()` when it is imported, so `langgraph dev` stops at startup if either variable is missing or invalid.
- `fetch_menu_node`, the customer nodes and `get_client()` call it again at run time (it only reads the environment).

## Why `BUSINESS_ID` is a setting

The graph gets only the message text from remy_api, no business and no chat id (`projects/connection.md`). Diego chose option A in `docs/brain-3/plan.md` (D9): one business per deployment, the same stance as the webapp's `REMY_BUSINESS_ID`. Option B, remy_api passing `config.configurable.business_id`, is kept for slice 3.2.

## Gotchas

- `tests/conftest.py` sets defaults (`http://remy-api.test`, `7`) before any test module imports `main_graph`.
- A deployment with several businesses cannot use this.
