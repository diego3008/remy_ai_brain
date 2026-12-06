---
project: remy_ai
covers: [langgraph.json, pyproject.toml, src/prompts.py, src/nodes/__init__.py, src/helpers/__init__.py, src/utils/__init__.py, src/settings.py]
commit: 629aac1
taken: 2026-12-04
---

# remy_ai: project structure

remy_ai is the agent ("the brain") of remy.ai, an agentic receptionist for restaurants. It is a LangGraph app: it takes a conversation, decides what the customer wants, and writes the reply. It never talks to Telegram; remy_api does that and calls this project over HTTP (see `projects/connection.md`).

Repo: `~/remy_ai` (Orca worktree `~/orca/workspaces/remy_ai/featherduster`), default branch `main`.

## Stack

| Area | Tooling |
|---|---|
| Language / packaging | Python ≥3.14, uv |
| Agent framework | LangGraph (`langgraph`, `langgraph-prebuilt`, `langgraph-checkpoint`) |
| Serving | LangGraph API / CLI (`langgraph-cli`, `langgraph-api`, `langgraph-runtime-inmem`) through `langgraph.json` |
| LLM | LangChain + `langchain-openai`, `ChatOpenAI(model="gpt-6-luna")` |
| Structured output | Pydantic v2 + `llm.with_structured_output(...)` |
| Calling remy_api | `httpx` (async), Pydantic models in `src/models/` |
| RAG | ChromaDB (`PersistentClient` at `./.chroma`), `sentence-transformers` (`BAAI/bge-m3`), `RecursiveCharacterTextSplitter` (500/50) |
| Observability | LangSmith |
| Tests | pytest, with `monkeypatch` and `unittest.mock.MagicMock` |

`langgraph.json` registers one graph, `main_graph` (`./src/graphs/main_graph.py:main_graph`), and loads `.env`. The key `main_graph` is the assistant ID remy_api must use.

## Tree and where each piece is documented

```text
remy_ai/
├── langgraph.json, pyproject.toml, main.py (placeholder, not the entry point)
├── src/
│   ├── state.py                  -> graphs/main_graph.md
│   ├── settings.py               -> settings.md
│   ├── prompts.py                (below)
│   ├── structured_outputs.py     -> nodes/message_categorizer.md
│   ├── graphs/
│   │   ├── main_graph.py                -> graphs/main_graph.md
│   │   ├── business_inquiry_graph.py    -> graphs/business_inquiry_graph.md
│   │   ├── menu_graph.py                -> graphs/menu_graph.md
│   │   └── customer_graph.py            -> graphs/customer_graph.md
│   ├── models/
│   │   ├── menu.py                      -> models/menu.md
│   │   └── customer.py                  -> models/customer.md
│   ├── nodes/
│   │   ├── add_message_node.py          -> nodes/add_message_node.md
│   │   ├── message_categorizer.py       -> nodes/message_categorizer.md
│   │   ├── respond_node.py              -> nodes/respond_node.md
│   │   ├── rag_answer_node.py           -> nodes/rag_answer_node.md
│   │   ├── fetch_menu_node.py           -> nodes/fetch_menu_node.md
│   │   ├── answer_menu_node.py          -> nodes/answer_menu_node.md
│   │   ├── fallback_node.py             -> nodes/fallback_node.md
│   │   ├── order_unavailable_node.py    -> nodes/order_unavailable_node.md
│   │   ├── soft_reset_node.py           -> nodes/soft_reset.md
│   │   ├── compact_context.py           -> nodes/compact_context.md
│   │   ├── customer_nodes.py            -> nodes/customer_nodes.md
│   │   └── repeat_pending_node.py       -> nodes/repeat_pending_node.md
│   ├── helpers/
│   │   ├── message_history.py           -> helpers/message_history.md
│   │   ├── url_querystring.py           -> helpers/url_querystring.md
│   │   ├── remy_api_client.py           -> helpers/remy_api_client.md
│   │   └── phone.py                     -> helpers/phone.md
│   ├── utils/rag_utils.py               -> utils/rag_utils.md
│   └── data/menu.json                   -> utils/rag_utils.md
└── tests/  test_main_graph_routing.py, test_rag_feature.py, test_menu_graph.py, test_menu_nodes.py,
            test_fallback.py, test_remy_api_client.py, test_settings.py, test_compact_context.py,
            test_respond_node.py, test_phone.py, test_customers_client.py, test_customer_graph.py,
            test_customer_flow_main.py, test_repeat_pending.py, test_soft_reset.py; conftest.py (env defaults, fake remy_api
            over httpx.MockTransport), fakes.py (fake remy_api with menus, dishes and customers, recording fake LLM, row builders)
```

`evals/order_false_claims.json` holds real-model cases and their recorded runs (data only, no runner).

All paths in the right-hand column are relative to `projects/remy_ai/`. `backlog.md` there lists the known gaps as work items.

## Prompts (`src/prompts.py`)

Module constants with a Name / Role / Goal layout. Customer-facing language is Spanish, and the agent answers in the customer's language.

| Constant | Used by |
|---|---|
| `MESSAGE_CATEGORIZER_PROMPT` | `message_categorizer` |
| `BUSINESS_INQUIRY_PROMPT` | `rag_answer_node` |
| `MENU_ANSWER_PROMPT` | `answer_menu_node` |
| `FALLBACK_MESSAGE` (a fixed reply, not a prompt) | `fallback_node` |
| `ORDER_UNAVAILABLE_MESSAGE`, `ORDER_REGISTERED_MESSAGE` (fixed replies) | `order_unavailable_node` |
| `RESPOND_PROMPT`, `RESPOND_AFTER_ORDER_PROMPT` | `respond_node` |
| `MESSAGE_WRITER_PROMPT` | **nothing**: the Remy persona exists but `respond_node` does not use it |

## Registries

Three plain dicts are the lookup layer, so code and tests fetch things by name:

- `NODES` (`src/nodes/__init__.py`): `add_message`, `respond`, `categorize`, `soft_reset`, `should_compact`, `order_unavailable`, `fetch_menu`, `answer_menu`, `fallback`, `repeat_pending`, and the four `customer_*` nodes. The graphs read them when they are built, so tests can `monkeypatch.setitem(NODES, ...)` before constructing `MainGraph()`. `rag_answer_node` is not in it; the subgraph imports it directly.
- `helpers` (`src/helpers/__init__.py`): `url_query`, `build_recent_history`, `remy_api_get_all`, `remy_api_post`.
- `utils` (`src/utils/__init__.py`): eight RAG functions (not `load_menu_documents` or `ensure_collection_populated`).

Register new nodes in `NODES`.

## Conventions

- **Graph-as-class:** a class whose `__init__` builds a `StateGraph` and keeps `self.graph = workflow.compile()`. The module exports a compiled instance.
- **Nodes are plain functions** `(state) -> dict` returning a partial state update. The categorizer breaks this (it mutates and returns the state); do not copy it.
- **LCEL chains:** `PromptTemplate | llm`, or `PromptTemplate | llm.with_structured_output(Model)`.
- **No checkpointer in code.** Thread memory comes from the LangGraph API server that runs the graph.
- **Tests never call the LLM or retrieval.** Patch the name in the module that uses it, for example `monkeypatch.setattr(rag_node_module, "ChatOpenAI", FakeLLM)`. Chroma collections are `MagicMock`s. Tests are written TDD style (red, green, refactor).

## Commands

```bash
uv sync                      # install deps
uv run langgraph dev         # local LangGraph API server (Studio + HTTP API); needs .env with OPENAI_API_KEY
uv run pytest                # run from the repo root; pyproject sets pythonpath so tests import `src.*`
```

Environment (`.env`, loaded by `langgraph.json`): `OPENAI_API_KEY`, `REMY_API_URL` and `BUSINESS_ID`, and optionally `DEFAULT_COUNTRY_CODE` (`settings.md`). The graph refuses to start without `REMY_API_URL` and `BUSINESS_ID`.

`.chroma/` is created on the first retrieval; delete it to force re-ingestion after editing `menu.json`. Never commit `.env`, `.chroma/` or `.langgraph_api/`.

## Not there yet

- `src/models/` has the menu, dish and customer models. Order and conversation models come with the order slices.
- remy_ai reads the menu and creates customers. It creates **no conversation record** (the thread is the conversation, `API-7` is open) and **no order**, so `order_change`, `confirmation` and `order_inquiry` get a fixed reply and nothing sets `order_completed` or `last_order`. See `docs/brain-3/plan.md` and AI-4 in `backlog.md`.
- Off-topic detection is only as good as the classifier's `unrelated` category; it has no automated test with a real model (M-AI-1 in `docs/brain-3/test-plan.md`).
