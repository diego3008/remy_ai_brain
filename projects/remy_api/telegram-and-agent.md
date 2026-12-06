---
project: remy_api
covers: [main.py, src/api/__init__.py, src/api/telegram.py, src/api/agent_client.py, src/models/incoming_message.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Telegram gateway and agent client

How a Telegram message becomes an agent run and a reply. This is the core flow of the product; the other half of it lives in remy_ai (`projects/connection.md`).

## The path of one message

```text
Telegram -> POST /webhook/telegram -> Update.de_json -> IncomingMessage -> run_agent -> bot.send_message
```

`telegram_webhook` (`src/api/telegram.py`):

1. Parses the JSON body into a `telegram.Update` using the bot held in `request.app.state.ptb`.
2. Ignores anything that is not a text message (stickers, photos, edits).
3. Builds an `IncomingMessage` (`src/models/incoming_message.py`): `platform="telegram"`, `chat_id` and `user_id` as **strings**, `username`, `content`, and `metadata` with `message_id` and `update_id`.
4. Calls `run_agent(msg)`. If it returns text, sends it with `parse_mode=ParseMode.MARKDOWN`.
5. The whole handler is wrapped in `try/except`, logs the exception, and **always returns 200**, because Telegram retries on any other status.

`IncomingMessage` is deliberately platform-agnostic ("the agent never deals with raw Telegram objects"). `AgentResponse` (`text: str`) is defined next to it but not used.

## The agent client (`src/api/agent_client.py`)

- `get_agent_client()` is an `@lru_cache` singleton `langgraph_sdk` client built from `LANGGRAPH_API_URL` and `LANGGRAPH_API_KEY` (empty key becomes `None`).
- **One LangGraph thread per Telegram chat.** `_get_thread_id` searches threads with metadata `{"telegram_chat_id": <chat_id>}` (`limit=1`) and creates one with that metadata if none exists. LangGraph is the system of record; remy_api keeps no table for it, and no message history.
- `run_agent` calls `client.runs.wait(thread_id, LANGGRAPH_ASSISTANT_ID, input={"messages": [{"role": "user", "content": msg.content}]})`. The default assistant ID is `main_graph`, which must match the graph key in remy_ai's `langgraph.json`.
- `_extract_reply` walks the result's `messages` backwards and returns the last one with `type == "ai"` and non-empty content (stringified if the content is not a string).

**The agent only receives the message text.** `chat_id`, `user_id`, `username` and `metadata` are not passed in the run input, so remy_ai does not know which business or customer it is talking to. The planned order tools will need that (see `orders.md`).

## Startup (`main.py`)

- `SETTINGS = get_settings()` runs at import time, so a missing env var stops the app before it serves anything.
- `lifespan` builds a python-telegram-bot `Application` with `.updater(None)` (webhook mode, no polling) and stores it in `app.state.ptb`.
- **The webhook is only re-registered when the URL changed.** It compares `get_webhook_info().url` with `{WEBHOOK_URL}/webhook/telegram`; if different, it calls `set_webhook(allowed_updates=ALL_TYPES, drop_pending_updates=True)`. A `RetryAfter` (Telegram flood control) is logged and swallowed. This exists because `fastapi dev` reloads re-run the lifespan; the history is in the repo's `docs/webhook-fix-notes.md`.
- Then `async with ptb: start ... yield ... stop`, and finally `await get_engine().dispose()`.
- Routers: `telegram_router` (`/webhook`) and `api_router` (`/api/v1`), plus `GET /health`.
- `WEBHOOK_URL` must be a public HTTPS URL (for example a tunnel) for Telegram to reach the app.

## Known gaps

All are tracked in `projects/remy_api/backlog.md`.

- **The webhook secret is not enforced** (`API-1`). `TELEGRAM_WEBHOOK_SECRET` is a required setting but is never passed to `set_webhook` or checked against `X-Telegram-Bot-Api-Secret-Token`, so anyone who knows the URL can post to it.
- **The reply is lost if the agent fails or Telegram rejects the text** (`API-4`, `API-6`). A failed run makes `run_agent` return `None`, and nothing is sent. Legacy `MARKDOWN` also rejects text with unbalanced `*` or `_`; `send_message` raises and the `except` only logs it.
- **`runs.wait` runs inside the webhook request** (`API-5`), so a slow agent run can exceed Telegram's webhook timeout.
- `_get_thread_id` is annotated `chat_id: int` but receives the string `IncomingMessage.chat_id`, and the stored metadata is a string (`API-3`).
