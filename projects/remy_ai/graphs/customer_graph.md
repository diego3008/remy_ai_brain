---
project: remy_ai
covers: [src/graphs/customer_graph.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# customer_graph

The third subgraph. It asks the person ordering for their name and phone, then finds or creates the customer in remy_api. Design and decisions: `docs/brain-3/` and the task documents for "customer flow and routing" (design discussion 04, outline 05, in the remy_ai worktree's `.agents/artifacts/create-customer-conversation/`, not committed).

## Flow

```text
START -> read_answer --route_after_read--> ask_next_question -> END       (nothing pending, or the reply fit and data is still missing)
                                       ├─> repeat_question  -> END       (the reply did not fit)
                                       └─> find_or_create_customer -> END (name and phone both in the draft)
```

| Node (NODES key) | What it does | Doc |
|---|---|---|
| `read_answer` (`customer_read_answer`) | Reads the latest message as the answer to `pending_question` and writes `answer_ok` | `nodes/customer_nodes.md` |
| `ask_next_question` (`customer_ask_next_question`) | Asks for the first missing field: the name, then the phone | same |
| `repeat_question` (`customer_repeat_question`) | Asks again, or gives up after 3 repeats | same |
| `find_or_create_customer` (`customer_find_or_create`) | Looks the phone up, creates the customer if new, answers with a fixed message | same |

`route_after_read` returns `repeat` when `answer_ok` is false, `save` when the draft holds a name and a phone, and `ask` otherwise.

## How a message gets here

`route_by_category` in `main_graph.py` sends it the first `new_order` of a customer with no `customer_id`, and any reply while a question is pending (`next_flow` is `"customer"`) unless the category is `menu_inquiry`, `business_inquiry` or `customer_complaint` (`graphs/main_graph.md`).

## State

`CustomerState` (`src/state.py`): `messages`, `current_flow`, `pending_question`, `next_flow`, `customer_draft`, `customer_id`, and `answer_ok`. `answer_ok` is internal: it is not in `MainState`, so it does not survive the subgraph. The other keys are shared with `MainState`, so the server keeps them per thread.

## Gotchas

- `CustomerGraph(checkpointer=None)` takes an optional checkpointer so tests can run several turns on one thread. The module exports `customer_graph = CustomerGraph().graph`, which `main_graph` uses as a node.
- The nodes are mixed: `read_answer` and `find_or_create_customer` are `async`; the others are plain functions. Run the graph with `ainvoke`.
- This flow does **not** go through `repeat_pending`: it asks its own questions.
- There is no conversation record. The LangGraph thread is the conversation (`API-7` is open).
- Not registered in `langgraph.json`; only `main_graph` is served.
