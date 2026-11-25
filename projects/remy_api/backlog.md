# remy_api backlog

Work on remy_api that we decided to leave for later, kept as **vertical slices**: each slice is a small, independently shippable behavior change (test → code → docs), not a layer.

**Ids:** `API-n`. **Status:** `todo` · `doing` · `done` · `shelved`. For test status use the traffic-light key in `docs/webhook-secret/test-plan.md` (⚪ not started, 🔴 failing, 🟡 weak evidence, 🟢 verified). Work that spans remy_api and remy_ai lives in `docs/backlog.md`.

**Priority rule:** get the core flow (Telegram → remy_api → remy_ai) working first, then harden. Items below are hardening unless marked otherwise.

Run one slice at a time and stop for review after each.

---

## API-1 Webhook secret (security hardening), `shelved`

**Why:** `POST /webhook/telegram` in remy_api accepts any request. Anyone with the URL can impersonate a user, trigger paid LLM runs, and make the bot send messages.
**Decided:** 2026-11-18. Option A: the live webhook is re-registered once by hand. Planned, then shelved to focus on a working flow.
**Repo:** remy_api (code), hippocamp (docs)
**Plan:** `docs/webhook-secret/plan.md` · **Test plan:** `docs/webhook-secret/test-plan.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-1.1 Config | The app refuses to start if `TELEGRAM_WEBHOOK_SECRET` breaks Telegram's rules (1–256 characters, `A-Za-z0-9_-`) | todo |
| API-1.2 Startup | `set_webhook` is called with `secret_token` when the URL changes | todo |
| API-1.3 Request | `POST /webhook/telegram` returns 403 without the right header, and the agent is never called | todo |
| API-1.4 Rollout | The secret is registered live, then enforcement is deployed. M-1 to M-4 are green. The "webhook secret" gap is removed from `projects/remy_api/telegram-and-agent.md` | todo |

**Order matters:** API-1.2 before API-1.3. Never deploy API-1.3 before the secret is registered with Telegram, or every real message gets 403.
**Depends on:** nothing. The assistant-ID fix (API-2) only touches `tests/test_config.py`, which API-1.1 extends.
**Resume with:** "start API-1.1", one slice at a time.

---

## API-2 Assistant ID default, `done`

**Why:** remy_api defaulted `LANGGRAPH_ASSISTANT_ID` to `agent`, but remy_ai registers the graph as `main_graph`. Without an override, no Telegram message got a reply. **This one blocks the working flow**, so it is not hardening.
**Repo:** remy_api, PR #4 merged 2026-11-18 (`f6f3b6b`)

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-2.1 Default | `Settings().LANGGRAPH_ASSISTANT_ID == "main_graph"`. Test added, 7 tests pass | done |
| API-2.2 Ship it | PR merged, and Diego's real `.env` already sets `LANGGRAPH_ASSISTANT_ID=main_graph` (confirmed by Diego 2026-11-18) | done |
| API-2.3 Docs | The "assistant ID mismatch" notes in hippocamp's `AGENTS.md` are updated | done |

---

## Items found while documenting `f6f3b6b` (2026-11-24)

All `todo`, none started. By the priority rule, API-8 comes first, because it blocks orders; the rest are hardening.

## API-3 Thread lookup uses the right type, `todo`

**Why:** `agent_client._get_thread_id(chat_id: int)` is annotated `int` but receives the `str` chat id, and the thread metadata stores a string. It works, but the annotation lies.
**Docs:** `projects/remy_api/telegram-and-agent.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-3.1 String chat id | A test with a fake LangGraph client shows `threads.search` and `threads.create` both receive `telegram_chat_id` as a string, and the annotation says `str` | todo |

## API-4 Replies survive bad Markdown, `todo`

**Why:** replies are sent with legacy `ParseMode.MARKDOWN`. LLM output with an unbalanced `*` or `_` makes `send_message` raise, the handler only logs it, and the customer gets nothing.

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-4.1 Plain-text fallback | When the bot rejects a reply for formatting, the same text is sent again without `parse_mode` (test with a fake bot that raises on the first call) | todo |

## API-5 The webhook answers Telegram quickly, `todo`

**Why:** `runs.wait` runs inside the webhook request, so a slow agent run can exceed Telegram's webhook timeout.

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-5.1 Respond first | `POST /webhook/telegram` returns 200 before the agent run finishes, and the reply is still sent afterwards (test with an agent that waits on an event) | todo |

## API-6 The customer hears back when the agent fails, `todo`

**Why:** when a run fails, `run_agent` returns `None` and nothing is sent, so the customer sees silence.

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-6.1 Fallback message | If the agent run raises, the customer receives a short apology message in Spanish (test with a failing fake client). The wording needs Diego's approval | todo |

## API-7 Conversations: make it real or remove it, `todo`

**Why:** the `conversations` table and routes are unused by the agent flow, and `chat_id` is a UUID although Telegram chat ids are integers.
**Docs:** `projects/remy_api/conversations.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-7.1 Decision | Diego decides: use it (and for what) or drop it. Slices are written after that | todo |

## API-8 A Telegram user becomes a customer, `todo` (spans remy_ai)

**Why:** a `Customer` needs a phone number, but a Telegram message carries only chat and user ids, and none of them reaches the agent. Orders cannot be tied to a customer until this is decided.
**Docs:** `projects/remy_api/customers.md`, `projects/remy_api/telegram-and-agent.md`. Mirror it in `docs/backlog.md` (Task 7 of the restructuring plan), since remy_ai is involved.

| Slice | Observable behavior when done | Status |
|---|---|---|
| API-8.1 Decision | Diego decides how a chat is identified (ask for the phone in chat, use the Telegram id, or something else). Slices are written after that | todo |

---

## Adding items

Copy a block above. Write the **observable behavior** per slice (what a person or a test can see), not the file or layer being changed. If a slice can't be demonstrated on its own, split it differently.
