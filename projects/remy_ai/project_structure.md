---
project: remy_ai
covers: [langgraph.json, pyproject.toml, src/prompts.py, src/nodes/__init__.py, src/helpers/__init__.py, src/utils/__init__.py]
commit: 9f1eae5
taken: 2026-11-24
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
│   ├── prompts.py                (below)
│   ├── structured_outputs.py     -> nodes/message_categorizer.md
│   ├── graphs/
│   │   ├── main_graph.py                -> graphs/main_graph.md
│   │   └── business_inquiry_graph.py    -> graphs/business_inquiry_graph.md
│   ├── nodes/
│   │   ├── add_message_node.py          -> nodes/add_message_node.md
│   │   ├── message_categorizer.py       -> nodes/message_categorizer.md
│   │   ├── respond_node.py              -> nodes/respond_node.md
│   │   └── rag_answer_node.py           -> nodes/rag_answer_node.md
│   ├── helpers/
│   │   ├── message_history.py           -> helpers/message_history.md
│   │   └── url_querystring.py           -> helpers/url_querystring.md
│   ├── utils/rag_utils.py               -> utils/rag_utils.md
│   └── data/menu.json                   -> utils/rag_utils.md
└── tests/  test_main_graph_routing.py, test_rag_feature.py
```

All paths in the right-hand column are relative to `projects/remy_ai/`. `backlog.md` there lists the known gaps as work items.

## Prompts (`src/prompts.py`)

Module constants with a Name / Role / Goal layout. Customer-facing language is Spanish, and the agent answers in the customer's language.

| Constant | Used by |
|---|---|
| `MESSAGE_CATEGORIZER_PROMPT` | `message_categorizer` |
| `BUSINESS_INQUIRY_PROMPT` | `rag_answer_node` |
| `MESSAGE_WRITER_PROMPT` | **nothing**: the Remy persona exists but `respond_node` does not use it |

## Registries

Three plain dicts are the lookup layer, so code and tests fetch things by name:

- `NODES` (`src/nodes/__init__.py`): `add_message`, `respond`, `categorize`. The graph reads them when it is built, so tests can `monkeypatch.setitem(NODES, ...)` before constructing `MainGraph()`. `rag_answer_node` is not in it; the subgraph imports it directly.
- `helpers` (`src/helpers/__init__.py`): `url_query`, `build_recent_history`.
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
uv run pytest                # run from the repo root; tests import `src.*`
```

`.chroma/` is created on the first retrieval; delete it to force re-ingestion after editing `menu.json`. Never commit `.env`, `.chroma/` or `.langgraph_api/`.

## Not there yet

- The README mentions `src/models/` (models mirroring the API). The folder does not exist.
- No tools call remy_api, so the order categories are classified but not handled.
