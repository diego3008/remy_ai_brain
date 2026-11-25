---
project: remy_api
covers: [src/api/routes/menus.py, src/api/routes/dishes.py, src/models/menu.py, src/models/dish.py, src/schemas/menu.py, src/schemas/dish.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Menus and dishes

What a business sells. A business has menus, a menu has dishes. This is the data the agent will need to answer menu and price questions, which remy_ai's knowledge base does not have (`projects/remy_ai/utils/rag_utils.md`).

## Models

**`Menu`** (`menus`): `business_id` (FK, `ON DELETE CASCADE`, indexed), `name` (`String(80)`, default `"Main"`), `is_active` (default true), plus timestamps.

**`Dish`** (`dishes`): `menu_id` (FK, `ON DELETE CASCADE`, indexed), `name` (`String(120)`), `description` (nullable text), `price` (`Money`, check `ck_dish_price_nonnegative`: `price >= 0`), `is_available` (default true), plus timestamps. A dish is available or not; there is no stock count.

## Endpoints

Both follow `routes-common.md`.

| Route | List filters | Notes |
|---|---|---|
| `/api/v1/menus` | `business_id`, `is_active` | `POST` returns 404 if the business does not exist |
| `/api/v1/dishes` | `menu_id`, `business_id`, `is_available` | `business_id` joins through `Menu`. `POST` returns 404 if the menu does not exist |

- `MenuUpdate` cannot change `business_id`. `DishUpdate` **can** change `menu_id` (to move a dish between menus), and the new menu is checked to exist.
- `DishCreate` validates `price` as `>= 0` with at most 10 digits and 2 decimals.
- To get "what can this business sell right now", use `GET /api/v1/dishes?business_id=<id>&is_available=true`, and page through it if there are more than 50 (maximum 200 per page).

## Delete behavior

- Deleting a menu cascades to its dishes in the database, **unless** one of those dishes is referenced by an order item, which then blocks it with 409 (`order_items.dish_id` is RESTRICT).
- Deleting a dish that any order item references returns 409. The route's own comment says the way out: mark it `is_available = false` instead.

## Why the dish price is copied onto orders

An order item stores its own `unit_price` at the moment it is added, so changing a dish's price later never changes past orders (`orders.md`).
