# BRAIN-3: Test Plan (traffic lights)

Companion to `plan.md`. Update the **Status** column as each task is executed. Detailed for slice 3.1 only; later slices get cases when they are detailed.

## How the lights work

| Light | Meaning |
|---|---|
| ⚪ | Not started: the test doesn't exist yet. |
| 🔴 | Failing, or a blocker. Expected right after writing a test (TDD red); not allowed at a task's gate. |
| 🟡 | Passing, but the evidence is limited (SQLite only, fake client, or a manual check not yet done). Allowed at a task's gate only for cases that name the manual check backing them. |
| 🟢 | Passing with the strongest evidence available for that case. |

**Task gate:** ready for review when no case is 🔴 and every 🟡 names what will turn it 🟢.
**Release gate:** all automated cases 🟢 or 🟡 with a reason, `uv run pytest` fully green.
**Characterization note (Task 1):** these tests describe existing behavior, so they pass on first run. Each one must be shown to fail once by temporarily breaking the behavior it pins, otherwise it proves nothing.

## Slice 3.1: automated cases (remy_api, `uv run pytest tests/test_menu_read_contract.py`)

| ID | Task | Case | Expected | Evidence ceiling | Status |
|---|---|---|---|---|---|
| T-MENU-1 | 1 | `GET /dishes?business_id=A&is_available=true` with an available and an unavailable dish | Only the available dish | 🟢 | ⚪ |
| T-MENU-2 | 1 | Two businesses with dishes; filter by one | Only that business's dishes (no leak) | 🟢 | ⚪ |
| T-MENU-3 | 1 | Dish `price` in the JSON | A string, `"55.50"`, not a number | 🟢 | ⚪ |
| T-MENU-4 | 1 | Dish with no description | `description` is `null`, key present | 🟢 | ⚪ |
| T-MENU-5 | 1 | Unknown `business_id` on `/dishes` and `/menus` | 200 and `[]` | 🟢 | ⚪ |
| T-MENU-6 | 1 | `GET /dishes/{unknown}` | 404, `{"detail": "Dish N not found"}` | 🟢 | ⚪ |
| T-MENU-7 | 1 | Pagination: 3 dishes, `limit=2` then `offset=2`; `limit=201`; `offset=-1` | Pages of 2 then 1, ordered by id; 422 for the two bad values | 🟢 | ⚪ |
| T-MENU-8 | 1 | `GET /menus?business_id=&is_active=true` with an active and an inactive menu | Only the active menu | 🟢 | ⚪ |
| T-R1-1 | 2 | Read: dish stored `is_available=true` inside an **inactive** menu (row written through the `db` fixture) | Not returned by `GET /dishes?business_id=&is_available=true`; returned by `GET /dishes?business_id=` without the flag | 🟢 | ⚪ |
| T-R1-2 | 2 | Cascade: `PATCH /menus/{id}` `{"is_active": false}` on a menu with 3 available dishes | All 3 dishes read back `is_available=false`; dishes of another menu of the same business untouched | 🟢 | ⚪ |
| T-R1-3 | 2 | Cascade is narrow: `PATCH` menu with only `name`; `is_active=false` on an already inactive menu; `is_active=true` on an inactive menu | Dishes never change. Reactivating does **not** bring dishes back | 🟢 | ⚪ |
| T-R1-4 | 2 | Guard: `PATCH /dishes/{id}` `{"is_available": true}` on a dish of an inactive menu | 422 with `detail` `Menu {id} is inactive: a dish in it cannot be available`; dish unchanged. After reactivating the menu, the same PATCH returns 200 (the dashboard flow) | 🟢 | ⚪ |
| T-R1-5 | 2 | Guard: `POST /dishes` into an inactive menu with default `is_available` (true), and with `false` | 422 (same `detail`), then 201 | 🟢 | ⚪ |
| T-R1-6 | 2 | Guard: `PATCH /dishes/{id}` moving an available dish to an inactive menu; same move sent with `is_available=false` | 422 (same `detail`), then 200 | 🟢 | ⚪ |
| T-R1-10 | 2 | Dashboard flow end to end: deactivate menu, reactivate menu, check dishes, re-enable one dish, create a new dish | Dishes stay unavailable after reactivation; the re-enabled and the new dish appear in `GET /dishes?business_id=&is_available=true`; the others do not | 🟢 | ⚪ |
| T-R1-7 | 2 | Cascade leaves orders alone: an order with items of that menu, then the menu is deactivated | Order, items, `unit_price` and `total` unchanged | 🟢 | ⚪ |
| T-R1-8 | 2 | Shapes pinned: key sets of `DishRead` and `MenuRead`, and `OrderRead`, `CustomerRead`, `BusinessRead` (webapp) | Identical to today | 🟢 | ⚪ |
| T-R1-9 | 2 | Cascade and menu update are one transaction: `updated_at` of the dishes changes with the cascade | `updated_at` moves forward (Core `UPDATE` still fires `onupdate`) | 🟡 SQLite timestamps are coarse; M-3 on Postgres | ⚪ |
| T-ORD-1 | 3 | `POST /orders` with a dish whose menu is inactive (stored flag forced to `true`) | 422 `Dish N is not available`; no order created | 🟢 | ⚪ |
| T-ORD-2 | 3 | `POST /orders/{id}/items` with the same dish | 422; order total unchanged | 🟢 | ⚪ |
| T-ORD-3 | 3 | Existing checks stay: dish with `is_available=false`, dish of another business, unknown dish | 422, 422, 404 as today | 🟢 | ⚪ |
| T-ALL | each | Full suite incl. existing CRUD tests | All pass | 🟡 (SQLite only; Postgres via `TEST_DATABASE_URL` untested) | ⚪ |

## Manual cases (human-run)

| ID | Task | Check | Pass criteria | Status |
|---|---|---|---|---|
| M-1 | 1 | With the real DB and a seeded business, `curl "$API/api/v1/dishes?business_id=N&is_available=true"` | Returns the dishes with string prices | ⚪ |
| M-3 | 2 | On Postgres (`TEST_DATABASE_URL` or the dev DB): deactivate a menu, then `GET /dishes?business_id=&is_available=true` and read `updated_at` | Its dishes are gone from the list and `updated_at` moved | ⚪ |

## remy_ai cases, slice 3.1 (`uv run pytest`, repo root of remy_ai)

All use a fake remy_api (`httpx.MockTransport`) and a fake `ChatOpenAI`; nothing real is called. Async nodes are run with `asyncio.run`. "Step" is the build step in `plan.md`, Task A.

| ID | Step | Case | Expected | Evidence ceiling | Status |
|---|---|---|---|---|---|
| T-AI-1 | 1-2 | Settings: `BUSINESS_ID` missing, `""`, `"abc"`, `"0"`, `"-3"`; `REMY_API_URL` missing or `""`; then valid values | Each bad value raises an error that names the variable; valid gives `business_id` as an `int` and the URL without a trailing slash | 🟢 | 🟢 |
| T-AI-2 | 1-2 | URLs the fake receives | Menus: `/api/v1/menus?business_id=7&is_active=True`. Dishes: `/api/v1/dishes?business_id=7&is_available=True&limit=200&offset=0`. `None` filters are left out (built with `build_url_with_model`) | 🟢 | 🟢 |
| T-AI-3 | 3 | `price` `"55.50"` in the fake's JSON | `Decimal("55.50")` in `menu`; the prompt shows `55.50` | 🟢 | 🟢 |
| T-AI-4 | 3 | Paging: fake serves 200 dishes then 37; then exactly 200 then `[]`; then a source that never ends | 237 dishes in 2 calls (`offset` 0, 200); 200 dishes in 2 calls; stops at the 25-page cap and keeps what it has | 🟢 | 🟢 |
| T-AI-5 | 3 | Empty: menus `[]` and dishes `[]` | `menu == []`, `menu_error == ""`; the answer prompt says nothing is available | 🟢 | 🟢 |
| T-AI-6 | 3 | Failures: fake returns 500, times out, returns non-JSON, returns a dish without `name` | No exception leaves the node; `menu == []` and `menu_error` is set; the answer prompt says the menu cannot be checked and lists no dish | 🟢 | 🟢 |
| T-AI-7 | 3 | R-1, no filtering of our own: fake returns only active data, plus one dish whose `menu_id` is not in the menu list | Every dish returned is shown; the odd dish is kept under a generic heading, not dropped | 🟢 | 🟢 |
| T-AI-8 | 4 | R-1 wording: prompt built for a customer asking for a dish that is not in the list | The prompt holds only the fake's dishes and the rule "if it is not in the list, say it is not available now" | 🟡 only the prompt is checked; the model's reply is M-AI-2 | 🟡 |
| T-AI-9 | 4 | `answer_menu` with the fake LLM | Returns `messages=[answer]`, `current_flow="menu"`; the question comes from `current_message`; the prompt says orders cannot be placed yet and the model is not asked to place one | 🟢 | 🟢 |
| T-AI-10 | 5 | Router: `menu_inquiry`, `new_order` | `"menu"`; `business_inquiry` still `"business_inquiry"`; `order_change`, `confirmation`, `decline`, `greeting`, `customer_complaint`, `customer_feedback` give `"respond"` (unchanged); `""`, `None`, `"banana"` give `"fallback"` | 🟢 | 🟢 |
| T-AI-11 | 5 | Wiring: compiled main graph | Node `menu` exists; edges `categorize → menu` and `menu → __end__`; the old edges stay | 🟢 | 🟢 |
| T-AI-12 | 5 | End to end: fake categorize returns `menu_inquiry`, then `new_order`; fake remy_api; fake LLM; `ainvoke` | Reply is the fake LLM's; the LLM prompt holds the fake's dishes; remy_api got 2 calls (menus, dishes); `respond` and the RAG node did not run | 🟢 | 🟢 |
| T-AI-13 | 5 | Two turns on one thread, remy_api data changes between them (a dish disappears) | The second reply's prompt has the new list: `menu` is never reused from the first turn | 🟢 | 🟢 |
| T-AI-15 | 5b | `fallback_node` | Returns exactly `FALLBACK_MESSAGE` as an `AIMessage` and `current_flow="fallback"`; the LLM class and the remy_api client are patched to raise if touched | 🟢 | 🟢 |
| T-AI-16 | 5b | `FALLBACK_MESSAGE` text | Equals "Lo siento, con eso no puedo ayudarte. Pero sí puedo ayudarte con tu pedido de comida." | 🟢 wording approved by Diego | 🟢 |
| T-AI-17 | 5b | End to end: fake categorizer returns `"banana"`, then `""`, then `None` | Reply is the fixed text; `respond`, RAG and `menu` did not run; remy_api got 0 calls; LLM got 0 calls | 🟢 | 🟢 |
| T-AI-18 | 5b | Categorizer failure: the LLM chain raises, and a structured output with an invalid category | `message_category` is `None`, the run does not crash, the fallback answers | 🟢 | 🟢 |
| T-AI-19 | 5b | Wiring: compiled main graph | Node `fallback` exists; edges `categorize → fallback` and `fallback → __end__` | 🟢 | 🟢 |
| T-AI-14 | 5 | Category and prompt: `MessageCategory.menu_inquiry` and `.unrelated` exist; `MESSAGE_CATEGORIZER_PROMPT` names both; router sends `unrelated` to `fallback`; `unrelated` end to end reaches the fixed reply; existing RAG and routing tests | Present; all existing tests still pass | 🟡 the prompt wording is only text-checked; classification is M-AI-1 | 🟡 |

### remy_ai manual cases

| ID | Check | Pass criteria | Status |
|---|---|---|---|
| M-AI-1 | Real model, about 15 sample Spanish messages through the categorizer: menu and price ("¿qué tienen?", "¿cuánto cuesta la hamburguesa?", "¿tienen hamburguesas?"), hours and location, an order ("quiero una hamburguesa"), off-topic ("¿quién ganó el partido?", "¿cuál es la capital de Francia?") | Menu, price and availability questions give `menu_inquiry`; hours and location give `business_inquiry`; an order request gives `new_order`; Diego reads the misses. Off-topic messages give `unrelated`; also check it is not picked for real customer messages (a greeting, a complaint, a vague "ok") | 🟢 2026-11-29: 15 of 15 as expected with the real model, one message at a time with no history (4 menu, 3 hours/location/delivery, 1 order, greeting, complaint, feedback, 4 off-topic). "ok" alone gave `confirmation`, not `unrelated`. Not tested: messages inside a longer conversation |
| M-AI-2 | `uv run langgraph dev` against a remy_api dev DB with a seeded business, after remy_api Task 2: ask "¿qué tienen de comer?", deactivate a menu, ask again, then ask for a dish of that menu by name | Active dishes listed with prices; after deactivation its dishes are gone; the named dish gets "not available now" | 🟡 2026-11-29, first half only. Real graph, real API, real model, business 1 seeded with menu 1 `[PRUEBA] Hamburguesas` and dishes 1-3 (`[PRUEBA] Clásica` 120.00, `[PRUEBA] Doble queso` 150.50, `[PRUEBA] Papas a la francesa` 45.00): the menu list and a price question were answered from that data, and "¿Tienen hot cakes?" got "Lo siento, los hot cakes no están disponibles ahora." Not done: deactivate the menu and check its dishes disappear, which needs remy_api Task 2. The test data is kept on purpose for later checks |
| M-AI-3 | Stop remy_api and ask for the menu | The customer is told the menu cannot be checked now; no dish is invented | 🟡 2026-11-29: simulated by pointing `REMY_API_URL` at an address nothing listens on, not by stopping the real service. Reply: "No puedo consultar el menú ahora mismo. ¿Podrías intentarlo de nuevo en un momento?", no dish invented |

## Known risks

| Light | Risk | Note |
|---|---|---|
| 🟡 | Tests run on SQLite only | Filters and ordering are portable SQL, so the risk is low. M-1 on Postgres covers it. |
| 🟡 | Local `origin/main` was fetched on 2026-11-29 and equals `f6f3b6b`; the remy_ai side was not fetched | Re-check before building. |
| 🔴 | No auth on `/api/v1` (D8) | Not a 3.1 blocker (menus are not sensitive), but it blocks 3.3. |
| 🟡 | Race: a dish PATCH during a menu deactivation can leave one available dish | Not tested (needs concurrent transactions). Covered by the read filter (T-R1-1) and the order check (T-ORD-1/2). |
| 🟡 | Reactivating a menu does not restore its dishes | Decided (D1a). Staff re-enable dishes in the dashboard (BRAIN-4.8); pinned by T-R1-3 and T-R1-10. |
| 🟡 | Task 2 adds new 422 cases on dish writes | Only the dashboard reads orders, customers and businesses today. If a future webapp screen edits dishes, it must handle them. |

## Execution log

| Date | Task | Changes | Notes |
|---|---|---|---|
| 2026-11-29 | (plan) | Plan and test plan written, nothing run | No code changed |
| 2026-11-29 | (plan) | D1a-2 decided (no backfill) and D1b decided (leave existing orders): M-4 dropped as not planned | Nothing run, no code changed. No 3.1 decision remains open |
| 2026-11-29 | (plan) | D1a decided (design a): dashboard contract and 422 bodies added to the plan; T-R1-4/5/6 name the `detail`, T-R1-10 added (dashboard flow) | Nothing run, no code changed. D1a-2 and D1b still open |
| 2026-11-29 | (plan) | D9 decided (option A): Task 4, T-AGENT-1 and M-2 removed from 3.1; option B kept as a note for 3.2 | Nothing run, no code changed |
| 2026-11-29 | (plan, remy_ai) | remy_ai side of 3.1 written (Task A, T-AI-1..14, M-AI-1..3, questions Q-AI-1..4) | Nothing run, no code changed. Only `check_docs.py`, `git fetch origin` in remy_ai (no change to files) and local reads were done |
| 2026-11-29 | Task A (remy_ai) | Real-model checks: M-AI-1 🟢, M-AI-3 🟡 (simulated), M-AI-2 🟡 (first half done; the deactivation half waits for remy_api Task 2). `.env` got `REMY_API_URL` (same value as `WEBHOOK_URL`) | `OPENAI_API_KEY`, `BUSINESS_ID=1` set. About 20 paid model calls. Nothing written to remy_api |
| 2026-11-30 | Customer flow (remy_ai, `1f5f7d8`) | Real-model checks with the real OpenAI model and a FAKE remy_api (nothing written to the real one): categorizer with "¿A nombre de quién hago el pedido?" pending 7/7 as designed; name reading 8/8; a six-turn conversation: new order, menu interruption (answer plus the repeated question in one message), "Soy Carlos, hola" read as the name, invalid phone repeated, valid phone creates the customer as +528112345678, next order goes to the menu | About 40 paid model calls. Wording still awaits Diego; a real customer in the real remy_api not created |
| 2026-11-29 | Task A (remy_ai) | `unrelated` category added (`fe3bcc7`); fallback wording, `new_order` and price confirmed by Diego. Docs written and stamped | `uv run pytest`: 94 passed. Still manual: M-AI-1..3 |
| 2026-11-29 | Task A (remy_ai) | Built on branch `diego3008/brain-3-menu-read` (off `origin/main` `9f1eae5`): menu subgraph, fallback node, settings, HTTP helper, `menu_inquiry` category. Tests written first (red on import), then green | `uv run pytest`: 92 passed (23 existing + 69 new). Not committed. Real-model cases M-AI-1..3 not run. T-AI-8, T-AI-14, T-AI-16 are 🟡 (see their rows) |
| 2026-11-29 | (plan) | Plan updated for rule R-1: Task 2 (read, cascade, guards) and Task 3 (orders) are real tasks; T-MENU-9/10 replaced by T-R1-1..9 and T-ORD-1..3 | Nothing run, no code changed |
