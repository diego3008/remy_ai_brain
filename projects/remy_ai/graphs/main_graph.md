---
project: remy_ai
covers: [src/graphs/main_graph.py, src/state.py]
commit: 9f1eae5
taken: 2026-11-24
---

# main_graph

The entry graph of remy_ai. `langgraph.json` registers it under the key `main_graph`, and remy_api calls it by that assistant ID (see `projects/connection.md`).

## Flow

```text
START -> add_message -> categorize --route_by_category--> business_inquiry (subgraph) -> END
                                                      └─> respond -> END
```

`route_by_category(state)` returns `"business_inquiry"` only when `state["message_category"] == "business_inquiry"`. **Every other value goes to `respond`**, including `None` and the empty string. That covers seven of the eight categories today (`new_order`, `order_change`, `confirmation`, `decline`, `customer_complaint`, `customer_feedback`, `greeting`), so they get a generic LLM reply and no real handling.

## State

`MainState` (`src/state.py`) is a `TypedDict`:

| Key | Meaning |
|---|---|
| `messages` | Conversation, with the `add_messages` reducer (appends and dedupes by id) |
| `current_message` | The latest user message. Typed `str`, but `add_message` stores the message **object** |
| `message_category` | Set by `categorize`, read by the router |
| `current_flow` | Which flow answered; only `business_inquiry` sets it today |
| `retrieved_context` | RAG text the answer was built from |
| `response` | Declared but never written or read |

`BusinessInquiryState` is the subset `messages`, `current_message`, `current_flow`, `retrieved_context`. Because the subgraph is added directly as a node, the keys the two states share flow through it unchanged.

## How it is built

- **Graph-as-class:** `MainGraph.__init__` builds a `StateGraph(MainState)` and stores `self.graph = workflow.compile()`. The module exports `main_graph = MainGraph().graph`, which is what `langgraph.json` points at.
- **Nodes come from the registry:** the graph reads `NODES["add_message"]`, `NODES["categorize"]` and `NODES["respond"]` when it is built. Tests `monkeypatch.setitem(NODES, ...)` and then build `MainGraph()`.
- **No checkpointer in code.** The LangGraph API server that runs the graph persists state per thread. Keys a node does not write keep their value from the previous turn of that thread.

## Adding a flow

1. New subgraph in `src/graphs/`, built the same way as `business_inquiry_graph`.
2. Add it as a node in `MainGraph` and a branch in `route_by_category` and in the conditional-edge map.
3. If it needs a new category: update `MessageCategory`, the categorizer prompt and the router (see `nodes/message_categorizer.md`).

## Tests

`tests/test_main_graph_routing.py` covers the router, the wiring, and end-to-end runs with faked nodes and a fake LLM.
