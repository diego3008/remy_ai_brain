---
project: remy_ai
covers: [src/graphs/main_graph.py, src/state.py]
commit: 629aac1
taken: 2026-12-04
---

# main_graph

The entry graph of remy_ai. `langgraph.json` registers it under the key `main_graph`, and remy_api calls it by that assistant ID (see `projects/connection.md`).

## Flow

```text
START -> add_message -> soft_reset -> should_compact -> categorize --route_by_category--> business_inquiry (subgraph) -+
                                                                        ├-> menu (subgraph)           -+
                                                                        ├-> respond                   -+-> repeat_pending -> END
                                                                        ├-> fallback                  -+
                                                                        ├-> order_unavailable         -+
                                                                        └-> customer (subgraph)       ------------------> END
```

`soft_reset` starts a clean conversation after a completed order (`nodes/soft_reset.md`). `should_compact` keeps the context window bounded (`nodes/compact_context.md`). `repeat_pending` adds the question the agent is still waiting on after an interruption (`nodes/repeat_pending_node.md`); the customer flow asks its own questions and ends directly.

## Routing (`route_by_category`)

In this order:

1. **A question is pending** (`pending_question` is set) and the category is not one of `INTERRUPTING_CATEGORIES` (`menu_inquiry`, `business_inquiry`, `customer_complaint`, `order_inquiry`): go to `next_flow`, if it is one of `FLOW_ROUTES` (`customer`, `menu`, `business_inquiry`), else `fallback`. The reply is read first as the answer, whatever the categorizer called it ("Soy Carlos, hola" is a `greeting`).
2. `new_order` and no `customer_id`: `customer` (the first order of a customer the agent does not know).
3. `business_inquiry`: `business_inquiry` (RAG: hours, location, service).
4. `menu_inquiry`, `new_order`: `menu` (live menu from remy_api, `graphs/menu_graph.md`).
5. `order_change`, `confirmation`, `order_inquiry` (`FIXED_ORDER_CATEGORIES`): `order_unavailable`, a fixed reply with no model (`nodes/order_unavailable_node.md`).
6. `decline`, `greeting`, `customer_complaint`, `customer_feedback` (`RESPOND_CATEGORIES`): `respond`.
7. Anything else (`unrelated`, a value outside `MessageCategory`, `""`, `None`, a missing key): `fallback`.

`INTERRUPTING_CATEGORIES` is a named constant so it can grow later.

## State

`MainState` (`src/state.py`) is a `TypedDict`:

| Key | Meaning |
|---|---|
| `messages` | Conversation, with the `add_messages` reducer (appends and dedupes by id; a message with an existing id replaces it) |
| `current_message` | The latest user message. Typed `str`, but `add_message` stores the message **object** |
| `message_category` | Set by `categorize`, read by the router |
| `conversation_summary` | Summary of the messages `should_compact` removed |
| `current_flow` | The flow **in progress** (`"customer"` while it waits for an answer), empty otherwise. Only the customer flow writes it |
| `next_flow` | Where the next reply goes first (`"customer"` while a question is pending) |
| `pending_question` | `{"key", "text", "attempts"}`: what the agent just asked and is waiting on, or `None` |
| `customer_draft` | `{"name", "phone"}` collected so far |
| `customer_id` | The customer once found or created; kept for the rest of the thread |
| `order_completed` | The order flow sets it when it completes an order; `soft_reset` acts on the next message. Nothing sets it yet |
| `last_order` | What was ordered and when, as text; survives the reset. Nothing sets it yet |
| `retrieved_context` | RAG text the answer was built from |
| `menu`, `menu_error` | Menu read from remy_api, or why it could not be read |
| `response` | Declared but never written or read |

`BusinessInquiryState`, `MenuState` and `CustomerState` are subsets. Because each subgraph is added directly as a node, the keys it shares with `MainState` flow through unchanged. `CustomerState` also has an internal `answer_ok`.

## How it is built

- **Graph-as-class:** `MainGraph.__init__(checkpointer=None)` builds a `StateGraph(MainState)` and stores `self.graph = workflow.compile(checkpointer=...)`. The module exports `main_graph = MainGraph().graph` **without** a checkpointer, which is what `langgraph.json` points at; the checkpointer argument is for tests that run several turns on one thread.
- **Nodes come from the registry:** the graph reads `NODES[...]` when it is built. Tests `monkeypatch.setitem(NODES, ...)` and then build `MainGraph()`.
- **Startup check:** the module calls `load_settings()` (`settings.md`), so a missing `REMY_API_URL` or `BUSINESS_ID` stops the server at import.
- **No checkpointer in code.** The LangGraph API server persists state per thread. Keys a node does not write keep their value from the previous turn, which is how a pending question survives between messages. Nodes that could leave a stale value always rewrite their keys.
- **Async:** the `menu` and `customer` subgraphs have async nodes, so a run that reaches them needs `ainvoke` (the server does this).

## What a node can read from the run

Inside any node or router, `config["configurable"]["thread_id"]` is the LangGraph thread (a UUID) and `config["metadata"]["telegram_chat_id"]` is the chat id remy_api put in the thread metadata. Verified on a local LangGraph server with a probe graph (2026-11-29); `main_graph` itself does not read them yet.

## Adding a flow

1. New subgraph in `src/graphs/`, built like `menu_graph` or `customer_graph`. A single node that needs no subgraph, like `fallback`, is a plain node registered in `NODES`.
2. Add it as a node in `MainGraph`, a branch in `route_by_category` and in the conditional-edge map, and decide whether it ends through `repeat_pending`.
3. If it needs a new category: update `MessageCategory`, the categorizer prompt and the router (see `nodes/message_categorizer.md`). If it asks the customer a question, use `pending_question` and `next_flow`, and add its route to `FLOW_ROUTES`.

## Tests

`tests/test_main_graph_routing.py` covers the router and wiring, `tests/test_soft_reset.py` the reset and the replies after an order. `tests/test_menu_graph.py`, `tests/test_fallback.py`, `tests/test_customer_graph.py`, `tests/test_customer_flow_main.py` and `tests/test_repeat_pending.py` run whole graphs with `ainvoke`, a fake remy_api and fake LLMs, several turns on one thread with `InMemorySaver`.
