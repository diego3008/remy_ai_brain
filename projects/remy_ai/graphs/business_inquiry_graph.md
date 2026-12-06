---
project: remy_ai
covers: [src/graphs/business_inquiry_graph.py]
commit: be39129
taken: 2026-11-29
---

# business_inquiry_graph

The first subgraph (`graphs/menu_graph.md` is the second). It answers questions about the restaurant that rarely change and have no numbers (hours, payment methods, delivery, parking, allergens, and so on) from a knowledge base instead of from the model's memory. Questions about dishes, prices and availability go to `menu_inquiry` instead.

## Flow

```text
START -> business_inquiry (rag_answer_node) -> END
```

One node, named `business_inquiry`, wired to `rag_answer_node`. See `nodes/rag_answer_node.md` for what it does and `utils/rag_utils.md` for retrieval.

## Why a subgraph for one node

It is the template for new flows. Orders, complaints and the rest are meant to be added the same way: their own `StateGraph` over their own state `TypedDict`, compiled once at import time, then added to `MainGraph` as a node plus a routing branch.

## Details

- **State:** `BusinessInquiryState` (documented in `graphs/main_graph.md`). The subgraph is added to the main graph directly with `add_node("business_inquiry", business_inquiry_graph)`, so no mapping code is needed: shared keys flow in and out.
- **Same pattern as the main graph:** a class whose `__init__` builds and compiles, and a module-level instance (`business_inquiry_graph = BusinessInquiryGraph().graph`) that the main graph imports.
- **Not registered in `langgraph.json`.** Only `main_graph` is served. remy_api cannot call this subgraph directly.
