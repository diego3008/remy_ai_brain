---
project: remy_api
covers: [src/api/routes/conversations.py, src/models/conversations.py, src/schemas/conversation.py]
commit: f6f3b6b
taken: 2026-11-24
---

# Conversations

A table and CRUD for conversations that **the agent flow does not use.** Thread lookup goes through LangGraph metadata (`telegram-and-agent.md`), and LangGraph is the system of record for message history. Treat this resource as unfinished.

## Model (`Conversations`, table `conversations`)

Legacy: a plural class name, no `TimestampMixin`, no server-side defaults, no foreign keys.

| Column | Notes |
|---|---|
| `chat_id` | Typed as a **UUID**, but Telegram chat IDs are integers, so a real Telegram chat id cannot be stored here |
| `thread_id`, `parent_thread_id` | UUIDs, both required |
| `b_active`, `message_count` | Flag and counter |
| `created_at`, `updated_at` | Set by the route with `func.now()` |

## Endpoints (`/api/v1/conversations`)

Standard five from `routes-common.md`. List filters: `chat_id` (a UUID) and `b_active`. `ConversationCreate` requires `chat_id`, `thread_id` and `parent_thread_id`; `message_count` defaults to 0 and must be `>= 0`. `ConversationUpdate` cannot change `chat_id`.

## What to decide

Either make it real (a chat id type that fits Telegram, a link to businesses and customers, and a reason for the agent flow to use it) or remove it. Tracked as `API-7`.
