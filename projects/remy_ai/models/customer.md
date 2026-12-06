---
project: remy_ai
covers: [src/models/customer.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# models/customer

Pydantic models that mirror remy_api's customer endpoints (`projects/remy_api/customers.md`).

| Model | Role |
|---|---|
| `CustomerFilters` | Query of `GET /api/v1/customers`: `business_id`, `phone` (exact string), `limit`, `offset` |
| `CustomerCreate` | Body of `POST /api/v1/customers`: `business_id` and `phone` required; `name`, `default_address` optional |
| `CustomerRead` | A customer: `id`, `business_id`, `phone`, `name`, `default_address` |

## What remy_api requires

`business_id` (must exist, else 404) and `phone` (1 to 20 characters). `name` is optional (up to 120). `(business_id, phone)` is unique: a duplicate is a 409. A body without a phone is a 422, which is why the agent has to ask for it.

## Gotchas

- `CustomerCreate` is sent with `exclude_none`, so unset fields are not sent.
- The agent never sends `default_address`.
- If remy_api's `CustomerRead` changes, change these (`projects/remy_api/customers.md`).
