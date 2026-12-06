---
project: remy_ai
covers: [src/nodes/repeat_pending_node.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# repeat_pending_node

The last step of every flow except the customer flow. After the agent answered an interruption (a menu question, a business question, a complaint) while it was waiting for the customer to answer something, it adds the question it is still waiting on. Registered as `NODES["repeat_pending"]`.

## Behavior

```text
Cliente: ¿cuánto cuesta la doble queso?        (a question is pending: ¿A nombre de quién hago el pedido?)
Agent  : La doble queso cuesta 150.50.
         ¿A nombre de quién hago el pedido?    (one message)
```

It rewrites the **last AI message** with the text `"{content}\n\n{pending_question['text']}"` and the **same id**, so `add_messages` replaces it instead of appending a second message.

It returns `{}` (changes nothing) when there is no pending question or it has no text, the last message is not an AI message, or the last AI message has no id.

## Why it replaces the message

remy_api sends Telegram only the **last AI message** (`_extract_reply` in remy_api's `agent_client.py` returns the first AI message with content, scanning from the end). A second message would hide the answer.

## Where it sits

`business_inquiry`, `menu`, `respond` and `fallback` all end in `repeat_pending -> END` (`graphs/main_graph.md`). The customer flow ends directly.

## Gotchas

- It does not touch `pending_question`, `next_flow` or `current_flow`; the flow stays where it was.
- A second interruption does not stack the question: each run starts from a new answer message.
- With a pending question and an unknown `next_flow`, the router sends the reply to `fallback`, and this node then adds the question after the fallback text.
