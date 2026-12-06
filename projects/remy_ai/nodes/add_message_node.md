---
project: remy_ai
covers: [src/nodes/add_message_node.py]
commit: 9f1eae5
taken: 2026-11-24
---

# add_message_node

First node of `main_graph`. It copies the latest message out of `state["messages"]` into `state["current_message"]` so later nodes have one place to read "what the customer just said".

## Behavior

- Takes `state["messages"][-1]`.
- If its text is blank (empty or whitespace only), returns `{}`: no update.
- Otherwise returns `{"current_message": last_message}`.

## Gotchas

- `current_message` receives the **message object** (for example a `HumanMessage`), not a string, although `MainState` types it as `str`. Consumers cope in different ways: `rag_answer_node` uses `getattr(current, "content", current)`, and the categorizer passes the object straight into its prompt.
- On a blank message nothing is written, so `current_message` keeps whatever the previous turn of the thread left there. Downstream nodes can then act on the previous message.
- It assumes `messages` is non-empty; an empty list raises `IndexError`.

Registered as `NODES["add_message"]`.
