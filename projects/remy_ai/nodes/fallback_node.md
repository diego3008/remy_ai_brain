---
project: remy_ai
covers: [src/nodes/fallback_node.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# fallback_node

Answers a message that matches no declared category with a fixed Spanish reply. No LLM call and no remy_api call. Registered as `NODES["fallback"]`, and a plain node of `main_graph`, not a subgraph.

## Behavior

Returns `{"messages": [AIMessage(FALLBACK_MESSAGE)]}`. It does not write `current_flow`.

`FALLBACK_MESSAGE` (`src/prompts.py`): "Lo siento, con eso no puedo ayudarte. Pero sí puedo ayudarte con tu pedido de comida." Diego approved this wording (2026-11-29).

## When it runs

`route_by_category` returns `"fallback"` for the `unrelated` category and for any `message_category` that is not a declared route: a value outside `MessageCategory`, `""`, `None`, or a missing key. The other declared categories keep their routes (`graphs/main_graph.md`).

The categorizer also returns no category (`None`) when it fails: if the LLM call raises, or the structured output has no `.value`, it logs the error (`logger.exception`) and sets `message_category = None` (`nodes/message_categorizer.md`). A model outage therefore shows the fallback text, not a crash.

## Gotchas

- **Off-topic messages reach it through `unrelated`.** The categorizer has an explicit `unrelated` category (Diego decided, 2026-11-29) for messages about nothing to do with the restaurant, its food or the order. Whether the model picks it for "¿quién ganó el partido?" and does not over-pick it for real customer messages is only a manual check (M-AI-1 in `docs/brain-3/test-plan.md`).
- A real outage and an off-topic message get the same reply. The cause is only in the log.
