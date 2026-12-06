---
project: remy_api
covers: [src/api/routes/orders.py, src/models/order.py, src/models/order_item.py, src/models/enums.py, src/schemas/order.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Orders and order items

The most rule-heavy part of remy_api, and the part the agent is meant to drive once remy_ai gets tools. Most of what is below is a business rule enforced in route code, in the database, or both.

## Model

**`Order`** (`orders`): `business_id` and `customer_id` (both `ON DELETE RESTRICT`), `channel`, `fulfillment`, `status` (default `pending`), `delivery_address` (nullable), `total` (`Money`, default 0.00), `thread_id` (`String(128)`, indexed, nullable), plus timestamps. Index `ix_orders_business_status` on `(business_id, status)`.

**`OrderItem`** (`order_items`, no timestamps): `order_id` (`CASCADE`), `dish_id` (`RESTRICT`), `quantity` (check `ck_order_item_quantity_positive`: `> 0`, default 1), `unit_price`, `notes` (for example "no onions").

**Enums** (`src/models/enums.py`), stored **by value** in named Postgres enums through `_enum(EnumCls, "pg_enum_name")`:

| Enum | Values |
|---|---|
| `Channel` (`order_channel`) | `telegram`, `whatsapp`, `phone` |
| `Fulfillment` (`order_fulfillment`) | `delivery`, `pickup` |
| `OrderStatus` (`order_status`) | `pending`, `confirmed`, `preparing`, `ready`, `completed`, `cancelled` |

## Rules the code enforces

- **The customer must belong to the order's business**, otherwise 422.
- **Every dish must belong to the order's business** (checked through its menu), otherwise 422, and **must be available**, otherwise 422. A missing dish is 404.
- **The price is snapshotted:** `unit_price` is copied from `Dish.price` when the item is added, so later price changes do not touch existing orders.
- **The total is always recalculated:** `Order.recalculate_total()` sums `unit_price * quantity`, and runs after every create, item add, item change and item removal.
- **Delivery orders need an address**, enforced twice: `_check_delivery_address` returns 422 in the route, and the database check `ck_order_delivery_needs_address` is the backstop. On **create**, a delivery order without an address takes `customer.default_address` first. On **PATCH** it does not fall back, so switching an order to delivery with no address is a 422.
- Deleting an order cascades to its items. A business or customer with orders cannot be deleted (409).

## Endpoints (`/api/v1/orders`)

Standard five from `routes-common.md`, with these differences:

- `GET ""` lists newest first (`id desc`), with filters `business_id`, `customer_id`, `status` (the query parameter is `status`; the code names it `status_`), and `thread_id`. Items are included.
- `POST ""` accepts the order plus its `items` in one request (`OrderCreate.items`, may be empty). Returns the order with items.
- `PATCH /{id}` (`OrderUpdate`) can change `channel`, `fulfillment`, `status`, `delivery_address` and `thread_id`. It cannot change items, business or customer.
- Nested items, all returning the whole order except the list:
  - `GET /{id}/items` returns the items.
  - `POST /{id}/items` (201) adds an item.
  - `PATCH /{id}/items/{item_id}` changes only `quantity` and `notes`, never the dish.
  - `DELETE /{id}/items/{item_id}` removes it.

`_load_order` re-fetches the order with `selectinload(Order.items)` and `populate_existing=True`. This is the pattern to follow, since async sessions cannot lazy-load.

## Gotchas

- **There is no status state machine.** `PATCH` accepts any status value from any status, so `completed` to `pending` is allowed. If the restaurant needs real transitions, that is a rule to decide (`rules/`).
- **`thread_id` is a soft link** to a LangGraph thread, a plain string with no foreign key. It is the only link between an order and a Telegram conversation today.
- The agent run does not tell remy_ai the business, customer or channel (`telegram-and-agent.md`), so a future order tool has no way to fill `business_id` and `customer_id` by itself; see `customers.md`.
- Nothing computes taxes, fees or discounts: `total` is just the sum of the items.
