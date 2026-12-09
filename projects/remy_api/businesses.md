---
project: remy_api
covers: [src/api/routes/businesses.py, src/models/business.py, src/schemas/business.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Businesses

The restaurants that use remy.ai. Everything else (menus, customers, orders) hangs off a business, so almost every other endpoint takes a `business_id`.

## Model (`Businesses`, table `businesses`)

Legacy naming: the class is plural, and it has no `TimestampMixin`.

| Column | Notes |
|---|---|
| `id` | Primary key |
| `name`, `phone` | Required |
| `b_active` | Required; the list endpoint filters on it |
| `timezone` | `String(64)`, default `"America/Monterrey"` (a Python-side default) |
| `created_at`, `updated_at` | **No server-side defaults**, so the route sets `func.now()` on create, and sets `updated_at` on every effective PATCH |

Relationships (`menus`, `customers`, `orders`) are named from the child side as `restaurant`.

## Endpoints (`/api/v1/businesses`)

The standard five from `routes-common.md`. List filter: `b_active`. `BusinessCreate` needs `name` and `phone` (both non-empty); `b_active` defaults to true.

## Delete behavior

`DELETE` is a Core delete, so the database decides: menus and customers cascade (and dishes under the menus), while **any existing order for the business blocks the delete with 409** (`ondelete="RESTRICT"` on `orders.business_id`).

The webapp's restaurant (`auth.organization`, `metadata.remyBusinessId`) has no foreign key to the business, so deleting a business leaves that organization and its memberships pointing at nothing.

## Notes

- A business's `timezone` is stored but no code reads it yet; opening hours live in remy_ai's knowledge base, not here.
- The agent does not currently know which business it serves (see `telegram-and-agent.md`).
