---
project: remy_ai
covers: [src/nodes/order_unavailable_node.py]
commit: 629aac1
taken: 2026-12-04
---

# order_unavailable_node

Fixed reply to `order_change`, `confirmation` and `order_inquiry`, which the agent cannot handle yet. No LLM call and no remy_api call. Registered as `NODES["order_unavailable"]`, a plain node of `main_graph` that ends through `repeat_pending`.

| `last_order` | Reply (`src/prompts.py`) |
|---|---|
| not set | `ORDER_UNAVAILABLE_MESSAGE`: "Todavía no tomo pedidos por aquí, así que no hay ningún pedido registrado." |
| set | `ORDER_REGISTERED_MESSAGE`: "Tu pedido ya quedó registrado. Desde aquí no puedo cambiarlo, cancelarlo ni consultar su estado." |

Diego approved both (2026-12-04).

## Why it is not a model

A model here told customers their order was confirmed, changed or cancelled when none existed, and sent a status question to an app nobody had mentioned.

## When it runs

While a question is pending, `order_change` and `confirmation` are read as the answer and do not come here. `order_inquiry` interrupts: it gets this reply and the question is asked again (`graphs/main_graph.md`).
