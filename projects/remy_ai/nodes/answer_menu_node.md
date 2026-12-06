---
project: remy_ai
covers: [src/nodes/answer_menu_node.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# answer_menu_node

Second node of `menu_graph`. It writes the customer's reply from the menu `fetch_menu` just read. Async. Registered as `NODES["answer_menu"]`.

## Behavior

1. Takes the question from `current_message` (its `.content` if it is a message object), or from the last message if that is blank. Same approach as `rag_answer_node`.
2. Turns `menu` and `menu_error` into text with `format_menu`:
   - error set: "The menu cannot be checked right now."
   - no dishes: "There are no dishes available right now."
   - otherwise one heading per menu and one line per dish, `- Name: 55.50 (description)`.
3. Runs `PromptTemplate(MENU_ANSWER_PROMPT) | ChatOpenAI(model="gpt-6-luna")` with `ainvoke`.
4. Returns `{"messages": [answer]}`. It does not write `current_flow` (`graphs/main_graph.md`).

## Prices

Shown as remy_api sends them (`55.50`, `1250.00`), with no currency symbol and no thousands separator. The `Decimal` is printed with `format(price, "f")`. Diego confirmed this (2026-11-29). A `$55.50` es-MX format was suggested through another session and was not chosen; it would be one helper and one test.

## What the prompt tells the model

`MENU_ANSWER_PROMPT` (`src/prompts.py`): answer only from the menu; a dish that is not in the list is "not available now" (rule R-1); say the menu cannot be checked when it cannot; say there is nothing available when the list is empty; do not claim to have placed an order, and say orders cannot be placed yet only if the customer asks to order.

## Gotchas

- The tests check the prompt, not the model's reply. Whether the model really says "not available now" is a manual check (M-AI-2 in `docs/brain-3/test-plan.md`).
- The model name is hard-coded, like in the other nodes (AI-2).
