---
project: remy_ai
covers: [src/utils/rag_utils.py, src/data/menu.json]
commit: 9f1eae5
taken: 2026-11-24
---

# rag_utils

Everything behind retrieval: a ChromaDB collection filled from `src/data/menu.json`, queried by `rag_answer_node` through the `search_restaurant_info` tool.

## Constants

| Name | Value |
|---|---|
| `CHROMA_PERSIST_DIR` | `<project root>/.chroma` (untracked) |
| `MENU_DATA_PATH` | `src/data/menu.json` |
| `DEFAULT_COLLECTION_NAME` | `"menu"` |
| `EMBEDDING_MODEL_NAME` | `BAAI/bge-m3` (SentenceTransformer) |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | 500 / 50, via `RecursiveCharacterTextSplitter` |
| `n_results` | 4 chunks per query |

## The retrieval path

`retrieve_context(query_text, collection_name="menu", n_results=4) -> str` does all of this on every call:

1. `get_chroma_client()`: a `PersistentClient` on `.chroma`.
2. `get_or_create_collection(client, name)`: attaches the embedding function.
3. `ensure_collection_populated(collection)`: if `collection.count() == 0`, loads `menu.json` through `load_menu_documents` and `add_documents`. Otherwise it does nothing.
4. `query_collection(collection, query_text, n_results)`: top matching chunks.
5. `build_context(documents)`: chunks joined by blank lines, or `"No relevant context found."`.

`add_documents` splits each document into chunks and stores them with ids `<id>_chunk_<j>`, repeating the document's metadata on each chunk.

## The knowledge base (`src/data/menu.json`)

Spanish. Two top-level keys:

- `restaurant`: `name`, `idioma`, `tipo_de_comida`, `direccion`, `telefono`, `sitio_web`, `metodos_de_pago`, `entrega`. It becomes one document, `Información del restaurante`, with a `key: value` line per field.
- `faqs`: 11 entries of `{id, tema, pregunta, respuesta}` (themes include schedule, delivery, takeaway, payments, parking, allergens, reservations, kids menu, alcohol policy). Each becomes one document, `pregunta` then `respuesta`.

**Despite the file name, there is no dish list or price table.** Questions about specific dishes or prices cannot be answered from it.

## Gotchas

- **Edits to `menu.json` do not show up** once `.chroma` has content, because ingestion only runs on an empty collection. Delete `.chroma/` to force re-ingestion.
- **The embedding model is built on every call**, since `get_or_create_collection` calls `get_embedding_function()` each time, and the client is re-created too. Every business inquiry pays that cost.
- `load_menu_documents` and `ensure_collection_populated` are not in the `utils` registry (`src/utils/__init__.py`); the other eight functions are. Import those two from the module.
- `.chroma/` is created on the first retrieval and is never committed.

## Tests

`tests/test_rag_feature.py` uses `MagicMock` collections, so no Chroma or embedding model runs. It covers chunking, `build_context`, `query_collection`, chunk ids, `load_menu_documents`, populate-only-when-empty, and `retrieve_context` with and without ingestion.
