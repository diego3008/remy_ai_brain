# How remy_api and remy_ai connect

The one doc that covers both projects. It has no commit stamp, so `scripts/check_docs.py` skips it.

**Check it by hand when either side changes:** `src/api/agent_client.py` and `src/config.py` (remy_api), and `langgraph.json` (remy_ai). Last verified 2026-11-24 against remy_api `f6f3b6b` and remy_ai `9f1eae5`.

## The path of one message

```text
Telegram user
    │  message
    ▼
Telegram Bot API ──POST /webhook/telegram──►  remy_api (FastAPI)
                                                 │ 1. normalize Update -> IncomingMessage
                                                 │ 2. find or create the LangGraph thread by metadata {telegram_chat_id}
                                                 │ 3. client.runs.wait(thread, assistant_id, {"messages": [user msg]})
                                                 ▼
                                        remy_ai (LangGraph API server, `langgraph dev`)
                                                 │ main_graph: add_message -> categorize -> (business_inquiry | respond)
                                                 │ business_inquiry subgraph -> RAG over ChromaDB (menu.json)
                                                 ▼
                                        final state.messages -> last "ai" message
                                                 │
remy_api ◄───────────────────────────────────────┘
    │ bot.send_message(chat_id, text, parse_mode=MARKDOWN)
    ▼
Telegram user
```

Details of each half: `projects/remy_api/telegram-and-agent.md` and `projects/remy_ai/graphs/main_graph.md`.

## The contract

| Point | Agreement | Where it lives |
|---|---|---|
| Transport | remy_api talks to remy_ai **only** through the `langgraph-sdk` HTTP client (`LANGGRAPH_API_URL`, optional `LANGGRAPH_API_KEY`) | remy_api `src/api/agent_client.py` |
| Assistant ID | remy_api's `LANGGRAPH_ASSISTANT_ID` (default `main_graph`) must equal the graph key in remy_ai's `langgraph.json`. No `.env` may override it with an old value such as `agent` | remy_api `src/config.py`, remy_ai `langgraph.json` |
| Memory | One LangGraph thread per Telegram chat, found by thread metadata `{"telegram_chat_id": "<chat id as a string>"}`. The LangGraph checkpointer holds the history; remy_api stores none | remy_api `agent_client._get_thread_id` |
| Input | The run input is `{"messages": [{"role": "user", "content": <text>}]}`. **Only the text.** | remy_api `run_agent` |
| Output | The last message with `type == "ai"` and non-empty content in the final state | remy_api `_extract_reply` |
| Order link | `Order.thread_id` is a plain string (no foreign key) pointing at the LangGraph thread that produced the order, and `GET /api/v1/orders?thread_id=` filters on it | remy_api `src/models/order.py` |

## The webapp is a second caller of remy_api (`BRAIN-4`, `BRAIN-5`)

The webapp (`~/remy-restaurant-concierge`) calls remy_api's REST API from its own server side (`src/lib/remy-api.server.ts`), never from the browser. The dashboard reads `GET /api/v1/businesses/{id}`, `/orders`, `/customers` and `/dishes` (the lists filtered by `business_id`, 200 at a time) and changes a status with `GET` and `PATCH /orders/{id}`. The admin page lists, reads and creates businesses, and deletes one only to undo a failed restaurant creation. It needs `REMY_API_URL`; the business comes from the signed-in user. `/api/v1` has no authentication, so remy_api stays private.

**The one direct database use is sign-in.** Better Auth in the webapp connects to remy_api's Postgres (`AUTH_DATABASE_URL`) and reads and writes the `auth` schema. remy_api owns those tables through Alembic (`a3f9d2c81b47`, `b7d4e91f6a20`) and has no models or endpoints for them. A change to them must be checked against the webapp's `src/lib/auth.server.ts`, `access.server.ts` and `restaurants.server.ts`. Whether this is a permanent exception to `BRAIN-4` decision 1 is not decided.

**When remy_api changes** an order, customer or business field, an enum value (`OrderStatus`, `Channel`, `Fulfillment`) or the pagination limit, check `src/lib/remy-api.server.ts` and `src/lib/order-labels.ts` in the webapp: the webapp validates remy_api's answers and shows an error when the shape changes. remy_api timestamps have no offset and the webapp reads them as UTC (`BRAIN-4.6` settles this).

## What the agent does not know yet

remy_ai receives the customer's text and nothing else: not the Telegram chat id, the user, the business, or any customer record. It also has no tools, so the order categories (`new_order`, `order_change`, `confirmation`, `decline`) are classified and then answered like small talk.

## Planned direction

remy_ai gets **tools that call remy_api's REST endpoints** (`/api/v1/...`) to read menus and dishes and to create customers and orders. Two pieces are already in place on the remy_ai side: `src/helpers/url_querystring.py` (builds a URL with query parameters from a model, for the list filters), and a `@tool` pattern in `rag_answer_node`. Before any order tool works, two things need a decision:

1. How the agent learns the business and the customer (`API-8` in `projects/remy_api/backlog.md`, and `BRAIN-3` in `docs/backlog.md`).
2. What the business rules are (`rules/`, for example whether an order status may go back from `completed` to `pending`).

Whenever an endpoint or field changes, search remy_ai for callers, including uses of `Order.thread_id` and the thread metadata.
