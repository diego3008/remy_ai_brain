---
id: R-2
title: A customer can cancel an order only before it is being prepared
status: agreed
decided: 2026-12-05
applies_to: [remy_api, remy_ai]
implemented_in:
  remy_api: { paths: [], commit: }   # empty paths = not implemented yet
  remy_ai: { paths: [], commit: }
---

## Rule

A customer can cancel their order only while it has not reached `preparing`: that is, while its status is `pending` or `confirmed`. From `preparing` on, the customer cannot cancel it.

## Why

Once the kitchen starts on an order, cancelling it wastes the food and the work.

## Examples

- The order is `pending` or `confirmed` and the customer writes "cancela mi pedido": the order moves to `cancelled` and the agent says so.
- The order is `preparing` or `ready` and the customer writes "cancela mi pedido": nothing changes, and the agent says it can no longer be cancelled.
- The agent never says an order was cancelled unless remy_api accepted the cancellation.

## Implementation notes

Not implemented yet (checked in remy_api's `src/api/routes/orders.py` and remy_ai, 2026-12-05).

- **remy_api** accepts any status change through `PATCH /api/v1/orders/{id}`. Enforcing the rule there, and not only in the agent, covers an order that moves to `preparing` between the agent reading it and cancelling it.
- **remy_api** also has `DELETE /api/v1/orders/{id}`. The examples above assume a cancellation sets `status=cancelled` and keeps the row.
- **remy_ai** creates no orders yet. It will need the order's id, a read of its current status and a `PATCH` call.
- Staff cancellation is wider and decided separately: `rules/R-4-staff-order-status-changes.md`.
- **Not decided:** whether items can be changed and until when (the rest of D3, `docs/brain-3/plan.md`).
