---
project: remy_api
covers: [src/api/routes/customers.py, src/models/customer.py, src/schemas/customer.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Customers

The people who order from a business. A customer belongs to one business, so the same person at two restaurants is two rows.

## Model (`Customer`, table `customers`)

| Column | Notes |
|---|---|
| `business_id` | FK, `ON DELETE CASCADE` |
| `phone` | `String(20)`, meant to be E.164 (for example `+528112345678`); the schema only checks length 1 to 20, not the format |
| `name` | Optional, up to 120 characters |
| `default_address` | Optional text; a delivery order with no address takes this one |

Unique constraint `uq_customer_business_phone` on `(business_id, phone)`: a phone number identifies one customer per restaurant.

## Endpoints (`/api/v1/customers`)

Standard five from `routes-common.md`. List filters: `business_id` and `phone`, so "find this customer by phone" is `GET /api/v1/customers?business_id=1&phone=%2B528112345678`.

- `POST` returns 404 if the business does not exist, and **409 if the phone already exists for that business**.
- `CustomerUpdate` can change `phone`, `name` and `default_address`, not `business_id`.
- `DELETE` returns 409 if the customer has orders (`orders.customer_id` is RESTRICT).

## Open question: how does a Telegram user become a customer?

A customer needs a `phone`, but a Telegram message carries only `chat_id`, `user_id` and `username` (`telegram-and-agent.md`), and none of those is passed to the agent. Until this is decided there is no way to tie an order to a Telegram chat other than `Order.thread_id`. Tracked as `API-8`; it also needs a decision on the remy_ai side.
