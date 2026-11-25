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

**Why:** `new_order`, `order_change`, `confirmation` and `decline` are classified and then answered like small talk, because remy_ai has no tools that call remy_api. The same gap means menu and price questions cannot be answered: `menu.json` has no dishes.
**Repo:** remy_ai and remy_api, so it also needs an entry in `docs/backlog.md` (added in Task 7 of the restructuring plan). Slices are not defined yet; start by agreeing the first behavior, probably "the agent can read the menu from remy_api".

| Slice | Observable behavior when done | Status |
|---|---|---|
| AI-4.x | To be defined with Diego before any work starts | todo |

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
