---
project: remy_ai
covers: [src/nodes/respond_node.py]
commit: 9f1eae5
taken: 2026-11-24
---

# respond_node

The fallback. Every message whose category is not `business_inquiry` ends up here, so today it is the entire behavior for orders, order changes, confirmations, declines, complaints, feedback and greetings. Registered as `NODES["respond"]`.

## Behavior

Creates a `ChatOpenAI(model="gpt-6-luna")`, calls `invoke(state["messages"])` on the raw conversation, and returns `{"messages": [response]}`. The reducer appends the reply.

## Gotchas

- **No system prompt.** `MESSAGE_WRITER_PROMPT` (the "Remy, receptionist at a hamburger restaurant" persona in `src/prompts.py`) is defined but never used, so these replies come from a bare model with no persona, no menu knowledge and no tools.
- **Nothing here can take an order.** `new_order` and `order_change` are classified and then answered like small talk. Order handling needs remy_api tools, which do not exist yet.
- The model name is hard-coded, and a new client is built on every call.

## Where it goes next

As each category gets its own subgraph (see `graphs/main_graph.md`, "Adding a flow"), the categories leave this node one by one. What remains should be greetings and genuinely unclassified messages, and it should then apply the persona prompt.
