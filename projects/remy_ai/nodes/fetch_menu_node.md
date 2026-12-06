---
project: remy_ai
covers: [src/nodes/fetch_menu_node.py]
commit: be39129
taken: 2026-11-29
---

# fetch_menu_node

First node of `menu_graph`. It reads the menu from remy_api. Async. Registered as `NODES["fetch_menu"]`.

## Behavior

1. Reads `BUSINESS_ID` through `load_settings()` (`settings.md`).
2. Calls `GET /api/v1/menus?business_id=N&is_active=true` and `GET /api/v1/dishes?business_id=N&is_available=true`, each paged through `helpers["remy_api_get_all"]` (`helpers/remy_api_client.md`).
3. Groups the dishes by `menu_id`, under the menu's name, in menu id order.
4. Returns `{"menu": [...], "menu_error": ""}`.

`menu` is a list of `{"menu": "Brunch", "dishes": [{"id", "name", "description", "price"}]}`. `price` is a `Decimal`.

## Failures

A `RemyApiError` (network failure, non-2xx, bad JSON, a row that does not fit the model) does not raise. The node returns `{"menu": [], "menu_error": "<reason>"}`, and `answer_menu` tells the customer the menu cannot be checked. It always writes both keys, so a stale menu from an earlier turn of the thread is never reused.

## Rule R-1: no filtering here

remy_api hides dishes of an inactive menu (`rules/R-1-inactive-menu-hides-dishes.md`). This node does not filter on `is_active` itself. A dish whose `menu_id` is not in the menu list is **kept**, under the heading `Otros`, not dropped.

## Gotchas

- An empty list proves nothing about the business: remy_api answers 200 `[]` for an unknown `business_id` too.
- A dish list is capped at 25 pages of 200 (see `helpers/remy_api_client.md`).
- Two requests per turn, one after the other.
