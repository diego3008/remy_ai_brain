---
id: R-4
title: Staff move an order forward one step at a time, and can cancel it until it is ready
status: agreed
decided: 2026-12-05
applies_to: [remy_api]
implemented_in:
  remy_api: { paths: [], commit: }   # empty paths = not implemented yet
---

## Rule

Staff move an order forward one step at a time: `pending`, `confirmed`, `preparing`, `ready`, `completed`. Staff can cancel an order while it is `pending`, `confirmed` or `preparing`. `completed` and `cancelled` are final.

## Why

The status follows the kitchen's work in order. Staff may still need to stop an order that is already being prepared.

## Examples

- A `pending` order can become `confirmed` or `cancelled`, not `ready`.
- A `preparing` order can become `ready` or `cancelled`.
- A `ready` order can only become `completed`.
- A `completed` or `cancelled` order cannot change.

## Implementation notes

The webapp's server enforces this for changes made from its dashboard (`changeOrderStatus` in `src/lib/remy-api.server.ts`, BRAIN-4.3). It reads the order and then patches it, so the check is not atomic. remy_api does not enforce it: `PATCH /api/v1/orders/{id}` accepts any status. It cannot yet tell staff from a customer, whose cancellation is stricter (R-2).
