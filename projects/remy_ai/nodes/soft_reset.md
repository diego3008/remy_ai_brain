---
project: remy_ai
covers: [src/nodes/soft_reset_node.py]
commit: 629aac1
taken: 2026-12-04
---

# soft_reset

Starts a clean conversation after a completed order. Runs on every message, between `add_message` and `should_compact`. Registered as `NODES["soft_reset"]` (the function is `soft_reset_node`).

**Nothing triggers it yet:** the order flow that sets `order_completed` is not built.

## Behavior

Returns `{}` unless `order_completed` is true. Then it:

| Does | To |
|---|---|
| Removes (`RemoveMessage`) | every message except the newest one |
| Empties | `conversation_summary`, `retrieved_context`, `menu`, `menu_error`, `current_flow`, `next_flow`, `pending_question`, `customer_draft` |
| Sets to false | `order_completed`, so it runs once per order |
| Keeps | `customer_id`, `last_order` |

## Why on the next message

remy_api sends Telegram the last AI message in the state, so the order's confirmation must still be there when its run ends.

## Where `last_order` is read

`respond_node` (`nodes/respond_node.md`) and `order_unavailable_node` (`nodes/order_unavailable_node.md`). The menu, RAG and categorizer nodes do not see it.
