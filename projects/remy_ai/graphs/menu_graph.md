---
project: remy_ai
covers: [src/graphs/menu_graph.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# menu_graph

The second subgraph. It answers questions about the menu, a dish, its price or whether it is available, from remy_api's live data instead of from RAG. Added in BRAIN-3.1 (`docs/brain-3/plan.md`).

## Flow

```text
START -> fetch_menu -> answer_menu -> END
```

| Node | What it does | Doc |
|---|---|---|
| `fetch_menu` | Reads the active menus and the available dishes of the configured business from remy_api | `nodes/fetch_menu_node.md` |
| `answer_menu` | Asks the LLM to answer from that list only | `nodes/answer_menu_node.md` |

`MenuGraph` follows the graph-as-class pattern and reads both nodes from `NODES`. The module exports `menu_graph = MenuGraph().graph`.

## How a message gets here

`route_by_category` in `main_graph.py` sends `menu_inquiry` and `new_order` to the `menu` node, which is this subgraph. Why `menu_inquiry` is its own category (Diego): `business_inquiry` is RAG over information that rarely changes and has no numbers (hours, location, service). Menu, dishes, prices and availability change and involve numbers, so they do not go through RAG.

## State

`MenuState` (`src/state.py`): `messages`, `current_message`, `current_flow`, `menu`, `menu_error`. The nodes do not write `current_flow`. The keys are shared with `MainState`, so they flow in and out when the subgraph is added as a node. `menu` and `menu_error` are rewritten on every run, so a menu from an earlier turn is never reused.

## Gotchas

- **Both nodes are `async`.** Run the graph with `ainvoke`; `invoke` raises because there is no sync version of the nodes. The LangGraph server already runs graphs asynchronously.
- **`new_order` only shows the menu.** There is no order creation yet (slice 3.3). Diego confirmed `new_order` goes here (2026-11-29), over a relay through the hippocamp session that said it should stay on `respond`. See `docs/brain-3/plan.md`, section "Flow".
- Not registered in `langgraph.json`; only `main_graph` is served.
