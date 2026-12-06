# remy_ai backlog

Work on remy_ai that we decided to leave for later, kept as **vertical slices**: each slice is a small, independently shippable behavior change (test → code → docs), not a layer.

**Ids:** `AI-n`. **Status:** `todo` · `doing` · `done` · `shelved`. Work that spans remy_ai and remy_api lives in `docs/backlog.md`.

**Priority rule:** get the core flow (Telegram → remy_api → remy_ai) working first, then harden. Run one slice at a time and stop for review after each. Items below were found while documenting the code at `9f1eae5` (2026-11-24).

---

## AI-1 Remy persona on every reply, `todo`

**Why:** `respond_node` calls the model on the raw conversation. `MESSAGE_WRITER_PROMPT` (the Remy persona) is defined and never used, so greetings, complaints and every other non-inquiry reply come from a bare model.
**Docs:** `projects/remy_ai/nodes/respond_node.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-1.1 Persona | The messages `respond_node` sends to the LLM start with a system message built from `MESSAGE_WRITER_PROMPT` (test with a fake LLM that records its input) | todo |

---

## AI-2 One place for the model name, `todo`

**Why:** `gpt-6-luna` is hard-coded in `message_categorizer`, `respond_node` and `rag_answer_node`.

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-2.1 Single setting | Changing one setting changes the model all three nodes ask for (test with a fake `ChatOpenAI` that records `model`) | todo |

---

## AI-3 Reuse the Chroma client and embedding model, `todo`

**Why:** `retrieve_context` builds the Chroma client and the `bge-m3` embedding function on every call, so each business inquiry pays that cost.
**Docs:** `projects/remy_ai/utils/rag_utils.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-3.1 Cache | Two consecutive `retrieve_context` calls construct the embedding function and the client once (test counts constructor calls) | todo |

---

## AI-4 Order categories get handled (spans remy_api), `todo`

**Why:** `new_order`, `order_change`, `confirmation` and `decline` were classified and then answered like small talk, because remy_ai had no code that calls remy_api. AI-4.1 reads the menu, AI-4.2 creates the customer, and AI-4.3 stops the agent from claiming order actions. Nothing creates a conversation or order yet. `menu.json` has no dishes, so the RAG path cannot answer menu questions (menu questions now go to `menu_inquiry`).
**Repo:** remy_ai and remy_api, so it also needs an entry in `docs/backlog.md` (added in Task 7 of the restructuring plan). The plan for the whole order flow is `docs/brain-3/plan.md`; AI-4.1 is its first slice (BRAIN-3.1).

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-4.1 Menu read | A customer who asks for the menu, a dish or a price gets an answer built from remy_api's live list (a fake remy_api in tests); a message that matches no category gets a fixed "I can't help with that" reply. Off-topic messages (`unrelated`) get the same reply. Built and tested on branch `diego3008/brain-3-menu-read` (commits `be39129`, `fe3bcc7`), **not merged**. Wording, `new_order` behavior and price format approved by Diego. Open: the real-model checks M-AI-1 to M-AI-3 | doing |
| AI-4.2 Customer capture | A customer making their first order is asked for their name and phone, and gets a customer record in remy_api (an existing phone is reused, its stored name unchanged; a failed save retries; after 3 unclear replies the agent stops asking). While it waits for an answer, a menu question, a business question or a complaint is answered and the pending question is asked again in the same message. Built and tested (fake remy_api and fake LLMs) on branch `diego3008/brain-3-menu-read` (commits up to `1f5f7d8`), PR #1, **not merged**. Real-model checks passed on 2026-11-30 (categorizer with a pending question 7/7, name reading 8/8, a whole conversation against a fake remy_api). Wording approved by Diego (2026-11-30). Open: one real customer in remy_api has not been created | doing |
| AI-4.3 Order guard and soft reset | A customer who confirms, changes, cancels or asks about an order gets a fixed reply (no model), so the agent no longer claims orders it cannot handle. On the first message after `order_completed`, the conversation is cleared and `customer_id` and `last_order` are kept. Built, tested and checked with the real model on PR #1 (up to `629aac1`), **not merged**. The reset has no trigger until the order flow exists | doing |
| AI-4.x | Order create, change and confirm slices (3.3 to 3.5), to be defined with Diego | todo |

**What the order flow must do when it is built** (left by AI-4.3):

- Set `order_completed = True` and `last_order` (what and when, as text) in the turn that completes an order. A subgraph needs both keys in its state.
- Replace or clear `last_order` when a new order starts; today it never expires, so the replies would keep saying the old order is registered.
- Take `order_change`, `confirmation` and `order_inquiry` back from `order_unavailable`. Today "¿qué pedí?" after an order does not say what was ordered.
- Update `RESPOND_PROMPT`, `RESPOND_AFTER_ORDER_PROMPT` and `MENU_ANSWER_PROMPT`, which say orders cannot be handled.
- Let the customer cancel only as `rules/R-2-cancel-before-preparing.md` says. This needs the order's id in the state, which `last_order` (text) does not carry.

---

## AI-5 Categorizer cleanup, `todo`

**Why:** the categorizer breaks the node conventions and has dead or stale parts: it mutates and returns the whole state, it has an unreachable second empty check, it reads a `conversation_summary` key that no node writes, its prompt still has appointment wording, and the message object goes into the prompt instead of its text.
**Docs:** `projects/remy_ai/nodes/message_categorizer.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-5.1 Partial update | The categorizer returns `{"message_category": ...}` and leaves the rest of the state untouched (test checks the returned dict) | todo |
| AI-5.2 Plain text in the prompt | The `{message}` the classifier prompt receives is the message text, not its repr (test with a fake LLM recording the prompt) | todo |
| AI-5.3 Prompt wording | `MESSAGE_CATEGORIZER_PROMPT` no longer mentions appointments, and the `business_inquiry` line is plain | todo |

---

## Adding items

Copy a block above. Write the **observable behavior** per slice (what a person or a test can see), not the file or layer being changed. If a slice can't be demonstrated on its own, split it differently.
