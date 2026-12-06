---
project: remy_ai
covers: [src/nodes/respond_node.py]
commit: 629aac1
taken: 2026-12-04
---

# respond_node

The generic reply. Messages in `RESPOND_CATEGORIES` end up here: `decline`, `greeting`, `customer_complaint` and `customer_feedback`. `order_change`, `confirmation` and `order_inquiry` get a fixed reply instead (`nodes/order_unavailable_node.md`). `new_order` and `menu_inquiry` go to the `menu` subgraph, `business_inquiry` to its subgraph, and a message with no declared category goes to `fallback` (`nodes/fallback_node.md`), not here. Registered as `NODES["respond"]`.

## Behavior

Creates a `ChatOpenAI(model="gpt-6-luna")`, calls `invoke` on an instruction followed by the conversation, and returns `{"messages": [response]}`. The instruction is `RESPOND_PROMPT` (no order exists; never claim one was taken, changed or cancelled; mention orders only if the latest message asks), or `RESPOND_AFTER_ORDER_PROMPT` when `last_order` is set (that order was placed; its status and date are unknown). When `conversation_summary` is set, a second `SystemMessage` holds the summary. Neither is added to the state.

## Gotchas

- **The instruction is a guard, not a persona.** `MESSAGE_WRITER_PROMPT` is still unused, and the model has no menu knowledge and no tools.
- **The guard is only a prompt.** Before it existed the model told customers that orders were confirmed or cancelled (9 of 15 runs). Real-model runs are in `evals/order_false_claims.json` in remy_ai. After an order, "mejor no" once answered "Entendido, no hay problema.", which can sound like a cancellation.
- The model name is hard-coded, and a new client is built on every call.

## Where it goes next

As each category gets its own subgraph (see `graphs/main_graph.md`, "Adding a flow"), the categories leave this node one by one. What remains should be greetings, complaints and feedback, and it should then apply the persona prompt. `RESPOND_PROMPT` says no order exists, so it must change with the order flow. Genuinely unclassified messages already leave through `fallback`.
