---
project: remy_ai
covers: [src/nodes/customer_nodes.py]
commit: 1f5f7d8
taken: 2026-11-30
---

# customer_nodes

The four nodes of `graphs/customer_graph.md`, plus the name reader. Registered in `NODES` as `customer_read_answer`, `customer_ask_next_question`, `customer_repeat_question` and `customer_find_or_create`.

## The pending question

`pending_question` is one dict: `{"key", "text", "attempts"}`.

| `key` | Meaning | How the reply is read |
|---|---|---|
| `customer_name` | The agent asked who the order is for | An LLM reads a name (`name_extractor()`, structured output `ExtractedName`); null means "no name". A name up to 120 characters is accepted |
| `customer_phone` | The agent asked for the phone | `normalize_phone` (`helpers/phone.md`) with `DEFAULT_COUNTRY_CODE` |
| `customer_save` | Saving failed and the agent asked "¿Lo intentamos de nuevo?" | Any reply means yes; nothing is read |

`attempts` counts the replies that did not fit. A new question starts at 0.

## Behavior

1. **`read_answer`:** no pending question gives `answer_ok = None`. Otherwise it reads the latest message as above, stores a good name or phone in `customer_draft`, and writes `answer_ok` true or false. If the name reader raises, it logs and counts the reply as not fitting.
2. **`ask_next_question`:** asks the name when the draft has none, otherwise the phone. Writes `pending_question` (attempts 0), `next_flow = "customer"`, `current_flow = "customer"`, and always writes `customer_draft`.
3. **`repeat_question`:** attempts + 1. Up to `MAX_RETRIES = 3` it sends the "did not understand" message and keeps asking; the 4th failure gives up.
4. **Giving up:** sends `GIVE_UP_MESSAGE`, clears `pending_question`, `next_flow` and `current_flow`, **keeps the draft**. A later order asks only for what is missing, or saves straight away if the draft is complete.
5. **`find_or_create_customer`:** `GET /customers?business_id=&phone=`. One row: use that customer and reply "Ese número ya estaba registrado…" (the stored name is never shown and never changed; no `PATCH`). None: `POST`; a 409 means someone registered that phone in between, so it reads again. On success it sets `customer_id` and clears the draft, `pending_question`, `next_flow` and `current_flow`.
6. **A failed save** (`RemyApiError`: 5xx, timeout, 404, 422) logs the cause, keeps the draft, sets `pending_question` to `customer_save` and replies "no pude guardar tus datos". The same 3-retry limit applies, then it gives up.

## Fixed messages

All in `src/prompts.py`, no LLM: `ASK_NAME_MESSAGE`, `ASK_PHONE_MESSAGE`, `NAME_NOT_UNDERSTOOD_MESSAGE`, `INVALID_PHONE_MESSAGE`, `CUSTOMER_CREATED_MESSAGE` (takes `{name}`; "Gracias, {name}, ya quedaste registrado.", with no closing question because orders cannot be taken yet), `PHONE_ALREADY_REGISTERED_MESSAGE`, `SAVE_FAILED_MESSAGE`, `GIVE_UP_MESSAGE`. **Diego approved the wording on 2026-11-30.**

## Gotchas

- A relative who gives a saved phone orders as the stored customer; an order has no field for who it is for (a remy_api change in the order slice).
- The name reader is the only LLM call; its quality is a manual check (M-AI checks in `docs/brain-3/test-plan.md`).
- Only the latest message is read. "Soy Ana, mi teléfono es 8112345678" gives the name; the phone is asked next.
