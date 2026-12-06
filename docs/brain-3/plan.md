# BRAIN-3: The agent can take an order. Plan

> **Status: PLAN ONLY. Nothing is implemented.** Slice 3.1 is detailed; slices 3.2 to 3.5 are sketches that need Diego's decisions first.
> **Execution rule:** one slice at a time, stop for Diego's review after each. Branch off `origin/main`, never on `main`. No commit, push or PR unless Diego asks.
> **One plan:** this file is shared by remy_api (silverside-fc) and remy_ai (featherduster-7c). The "remy_ai side" sections are for featherduster-7c to fill in. Do not create a second plan.
> Companion: `docs/brain-3/test-plan.md` (traffic lights).

**Goal:** a Telegram customer asks for the menu, orders dishes, changes the order, confirms or declines, and an order lands in remy_api's DB.

**Constraint:** the webapp dashboard already reads `GET /api/v1/orders`, `/customers`, `/businesses` (`business_id` filter, `limit` max 200, `Decimal` as strings, naive `created_at`). Do not change those shapes.

**Docs freshness (checked 2026-11-29, `uv run scripts/check_docs.py`):** 20 fresh, 0 stale, 5 skipped (no stamp: `connection.md`, both backlogs, `rules/README.md`, `rules/_template.md`). `origin/main` of remy_api is `f6f3b6b`. `connection.md` was checked by hand against `agent_client.py` and still matches.

**Rules:** only **R-1** is decided (`rules/R-1-inactive-menu-hides-dishes.md`, agreed 2026-11-29): the agent never shows or sells a dish whose menu is inactive, and deactivating a menu deactivates its dishes (cascade). Everything else under "Open decisions" is a question for Diego, not an assumption.

---

## Shared contract for slice 3.1 (read-only menu)

Verified in remy_api code (`src/api/routes/menus.py`, `dishes.py`, `_common.py`, `src/schemas/dish.py`).

| Need | Call | Notes |
|---|---|---|
| Active menus of a business | `GET /api/v1/menus?business_id=N&is_active=true` | Fields: `id`, `business_id`, `name`, `is_active`, `created_at`, `updated_at` |
| Dishes the business can sell | `GET /api/v1/dishes?business_id=N&is_available=true` | Also `menu_id=` to narrow. Fields: `id`, `menu_id`, `name`, `description` (nullable), `price`, `is_available`, `created_at`, `updated_at` |
| One dish | `GET /api/v1/dishes/{id}` | 404 `{"detail":"Dish 9 not found"}` |
| One business | `GET /api/v1/businesses/{id}` | 404 `{"detail":"Businesses 9 not found"}` (the model class name is used) |

Behavior the agent must expect:

- `price` is a JSON **string** (`"55.50"`), because it is a `Decimal`. Parse it, don't compare it as text.
- Lists are ordered by `id` ascending. `limit` default 50, max 200; `limit=201` or `offset=-1` gives **422**. There is **no total count**: page with `offset` until a page has fewer than `limit` rows.
- An unknown `business_id` or `menu_id` filter returns **200 `[]`**, not 404. An empty list does not prove the business exists. Use `GET /businesses/{id}` if the agent needs to know.
- Today `/dishes?business_id=` joins through `menus` but does **not** look at `menus.is_active`. **Task 2 (rule R-1) changes this**: with `is_available=true`, dishes of an inactive menu are excluded. The request, the fields and the response shape stay the same, so **nothing changes in the agent's tool contract**; the agent just stops seeing those dishes.
- No authentication on `/api/v1` (known, not part of 3.1).

### Does 3.1 need a remy_api change? Yes, since R-1.

The endpoints, filters, fields and pagination already fit the agent. What R-1 adds is correctness, in three parts (design in "R-1 design" below):

1. **Task 1:** tests that pin the unchanged part of the contract (no production code), plus an "agent contract" section in `projects/remy_api/menus-and-dishes.md`.
2. **Task 2:** read side and cascade. `GET /dishes?is_available=true` excludes dishes of an inactive menu, and deactivating a menu makes its dishes unavailable. Production change in `routes/dishes.py` and `routes/menus.py`.
3. **Task 3:** write side. Orders cannot sell a dish whose menu is inactive. Production change in `routes/orders.py`. It can ship as its own small slice.

**No Alembic migration and no schema change.** Both booleans already exist (`menus.is_active`, `dishes.is_available`). No backfill of existing rows (D1a-2): the read filter covers them.

### R-1 design: how a deactivated menu takes its dishes with it

The cascade can live in the data or in the query. Two options, and a recommendation.

| | (a) Write the flag | (b) Derive at query time |
|---|---|---|
| How | `PATCH /menus/{id}` with `is_active=false` also runs `UPDATE dishes SET is_available=false WHERE menu_id=:id` in the same transaction | Never write dishes. "Effectively available" = `dish.is_available AND menu.is_active`, computed in every query |
| Data stays honest | Yes. `dish.is_available` is true only if the dish can be sold. Matches "data must always be up to date" | No. `dish.is_available` alone says `true` for a dish nobody can buy. Anyone reading the column (a SQL query, the webapp later, a report) is misled |
| Reactivating the menu | Dishes stay unavailable. The system cannot know which were available before, so the restaurant re-enables them one by one. This is the cost | Dishes come back exactly as they were |
| Response shape | `DishRead` unchanged | `DishRead.is_available` would have to become the derived value (a meaning change) or lie |
| Where it can drift | Direct SQL edits, a race | Nowhere, but every future query must remember the join |

**Decided (D1a): (a), plus a read-side safety net.** The reasoning below is kept for the record.

- Diego's rule says dishes are deactivated *with* the menu and that data must be up to date. That is (a); (b) leaves the column lying.
- Keep the invariant **`dish.is_available = true` implies its menu is active**. Cascade writes it on deactivation, and three guards keep it true afterwards: creating a dish, moving a dish to another menu, and setting `is_available=true` on a dish all return **422** if the resulting menu is inactive. 422 matches how the API already rejects `Dish N is not available`.
- `GET /dishes` with `is_available=true` also requires `Menu.is_active` in the join. Cheap, and it protects against rows that predate the cascade or were edited directly.
- The cost of (a), accepted by Diego: reactivation does not restore dishes. Staff re-enable them one by one in the dashboard. A bulk "re-enable all dishes of this menu" endpoint is a possible follow-up, not planned.
- Dishes are never deleted by the cascade, so the existing rule holds ("dishes referenced by order items RESTRICT, mark `is_available=false` instead"), and existing orders and their `unit_price` snapshots are untouched.

**Webapp:** it reads orders, customers and businesses only. None of their shapes change, and neither do `DishRead` or `MenuRead`.

**Concurrency:** the cascade runs in the same transaction and commit as the menu update (`commit_or_409`). A dish PATCH racing with a menu deactivation could leave one available dish; the read-side filter and the order check (Task 3) cover that window.

### How the agent learns WHICH business it serves

Today remy_ai gets only the message text (`run_agent` sends `input={"messages": [...]}` and nothing else). remy_ai's session proposes; this is what each option costs in remy_api.

| Option | remy_api cost | Notes |
|---|---|---|
| A. remy_ai setting (`BUSINESS_ID` in its env) | None | Single business per deployment. Fine for 3.1. Same idea as the webapp's `REMY_BUSINESS_ID`. |
| B. remy_api passes `config={"configurable": {"business_id": N}}` to `runs.wait` | New setting in `src/config.py` + a change in `agent_client.py` + a test with a fake client. Small. | remy_ai reads it from the run config. Needs agreement on the key name and type (`business_id`, int). The setting only works while one bot maps to one business. |
| C. Thread metadata at thread creation | `agent_client._get_thread_id` change | Existing threads were created without it, so they'd need an update. Worse than B. |
| D. Look the business up by bot or phone | New column or filter on `businesses`, plus a migration | Only needed for several businesses per bot. Not now. |

**Decided by Diego (D9): option A for 3.1.** remy_ai reads the business from its own setting. B stays as a note for 3.2 (see "Note for slice 3.2").

**How remy_ai calls us (FYI from featherduster-7c's design):** no LangGraph ToolNodes. Each capability is a subgraph in its own file, routed from `main_graph` by `message_category`, and its nodes call the REST endpoints with a plain HTTP client. The contract above is unchanged.

---

## remy_api side: Task 1 (slice 3.1): pin the menu-read contract

**Files:**
- Create: `tests/test_menu_read_contract.py`
- Modify (hippocamp): `projects/remy_api/menus-and-dishes.md` (agent contract section, re-stamp)

**Interfaces:** consumes the `client` fixture from `tests/conftest.py` and the helpers pattern of `tests/test_crud.py`. Produces no production code.

- [ ] **Step 1: Branch.** `git fetch origin && git switch -c diego3008/brain-3-menu-contract origin/main` (clean tree first).
- [ ] **Step 2: Write the tests** (cases in `test-plan.md`, T-MENU-1 to T-MENU-8). The inactive-menu behavior is **not** pinned here: R-1 changes it in Task 2.
- [ ] **Step 3: Run** `uv run pytest tests/test_menu_read_contract.py -v`. Expected: all PASS immediately, because they describe existing behavior. This is a characterization step, not red-green. For each case, break the behavior temporarily once (for example remove the `is_available` filter) and confirm the test goes red, so the test is proven to bite.
- [ ] **Step 4: Run** `uv run pytest -v`. All green.
- [ ] **Step 5: Update the hippocamp doc** and its stamp.
- [ ] **Stop for Diego's review.**

## remy_api side: Task 2 (slice 3.1, rule R-1): read side and cascade

**Files:**
- Modify: `src/api/routes/dishes.py` (read filter, create/update guards), `src/api/routes/menus.py` (cascade in `update_menu`)
- Test: `tests/test_menu_inactive_rule.py` (create)
- Test support: `tests/conftest.py`. Some cases need a dish that is `is_available=true` inside an inactive menu, which the guards make impossible through the API. Split the engine/sessionmaker out of `client` into a `db` fixture that `client` depends on, so a test can write that row directly. `client` behaves exactly as before.

**Interfaces:** no new endpoint, no schema change, no migration. Optional helper in `_common.py` or `dishes.py` for the guard (decide at build time; keep the module layout).

- [ ] **Step 1: Write the failing tests** (T-R1-1 to T-R1-9 in `test-plan.md`). Expected red: read filter, cascade and all three guards.
- [ ] **Step 2: Read filter.** In `list_dishes`, when `is_available is True`, join `Menu` and require `Menu.is_active`. The existing `business_id` join and `is_available=false`/omitted behavior are unchanged.
- [ ] **Step 3: Cascade.** In `update_menu`, if the menu was active and the payload sets `is_active=false`, run a Core `UPDATE dishes SET is_available=false WHERE menu_id=:id` before the single `commit_or_409`. Menu edits that don't turn the flag off, a repeat of `false`, and `is_active=true` must leave dishes alone.
- [ ] **Step 4: Guards.** `create_dish`, and `update_dish` (including a `menu_id` move), return 422 when the resulting `is_available` is true and the resulting menu is inactive. Compute from the dish's new state: a payload that moves the dish into an inactive menu with `is_available=false` is allowed.
- [ ] **Step 5: Run** `uv run pytest -v`. All green, including the existing CRUD tests and the T-MENU cases from Task 1.
- [ ] **Step 6: Docs:** update `projects/remy_api/menus-and-dishes.md` with an "agent and dashboard contract" section: the cascade, the guards, that reactivation does not restore dishes, the dashboard endpoints and the 422 bodies listed under "Dashboard contract" below. Once built, set `implemented_in.remy_api` on `rules/R-1-...md`. Those are hippocamp edits made by Diego or by the hippocamp session, not here.
- [ ] **Stop for Diego's review.**

### Dashboard contract (webapp slice BRAIN-4.8): endpoints that must keep working

Staff re-enable dishes or create new ones from the dashboard after a menu comes back. These endpoints exist today; Task 2 only adds the guards, and none of them changes shape.

| Staff action | Call | Result |
|---|---|---|
| List menus of the business | `GET /api/v1/menus?business_id=N` | `MenuRead[]` |
| Deactivate or reactivate a menu | `PATCH /api/v1/menus/{id}` `{"is_active": bool}` | 200 `MenuRead`. `false` also sets its dishes unavailable. `true` leaves dishes as they are |
| List a menu's dishes (any state) | `GET /api/v1/dishes?menu_id=N` | `DishRead[]`, including unavailable ones |
| Re-enable or disable a dish | `PATCH /api/v1/dishes/{id}` `{"is_available": bool}` | 200 `DishRead`, or **422** if `true` while its menu is inactive |
| Create a dish | `POST /api/v1/dishes` | 201 `DishRead`, or **422** if `is_available` is true (the default) and the menu is inactive. Send `"is_available": false` to create it disabled |
| Move a dish to another menu | `PATCH /api/v1/dishes/{id}` `{"menu_id": N}` | 200, or **422** if the dish ends up available in an inactive menu |

422 bodies the dashboard will see (all `{"detail": "<text>"}`; exact wording is fixed in the Task 2 tests and copied into `menus-and-dishes.md`):

| When | Status | `detail` (proposed) |
|---|---|---|
| Dish would be available in an inactive menu (create, `is_available=true`, or move) | 422 | `Menu {id} is inactive: a dish in it cannot be available` |
| Unknown `menu_id` on create or move | 404 | `Menu {id} not found` (already today) |
| Unknown dish or menu id | 404 | `Dish {id} not found` / `Menu {id} not found` (already today) |
| `is_available` or `is_active` sent as `null` | 422 | `'is_available' cannot be null` (already today, from `apply_updates`) |
| Wrong type or field rules (for example a negative price) | 422 | FastAPI's validation list: `{"detail": [{"loc": [...], "msg": "...", "type": "..."}]}` (already today) |
| Order item with a dish of an inactive menu (Task 3, not the dashboard) | 422 | `Dish {id} is not available` |

Note for the dashboard: reactivating a menu returns 200 and its dishes stay unavailable. The UI should say so and offer the per-dish toggle.

## remy_api side: Task 3 (slice 3.1c, rule R-1): the write side, "not offered, not sold"

Can ship separately from Task 2. Today `_build_item` checks that the dish exists, belongs to the business and is `is_available`. Under the invariant the last check already rejects dishes of a menu deactivated through the API, but not legacy rows or a race, so the check is made explicit.

**Files:** modify `src/api/routes/orders.py` (`_build_item`); test in `tests/test_menu_inactive_rule.py` or `tests/test_crud.py`, following the existing order tests.

- [ ] **Step 1: Failing tests** (T-ORD-1 to T-ORD-3): `POST /orders` with an item whose dish sits in an inactive menu, and `POST /orders/{id}/items` with the same dish, both give **422** and create nothing. The stored flag is forced to `true` through the `db` fixture, so the test proves the menu check and not the dish flag.
- [ ] **Step 2: Implement.** `_build_item` also selects `Menu.is_active` in its existing join and raises 422 (`Dish N is not available`, same message as today) when the menu is inactive. 422 keeps the status the API already uses for an unavailable dish.
- [ ] **Step 3: Run** `uv run pytest -v`. All green.
- [ ] **Stop for Diego's review.**

Existing orders (D1b, decided): an order that already has an item whose dish later becomes unavailable is left alone. Nothing in the plan touches existing orders; they keep their items and `unit_price` snapshots.

## Note for slice 3.2 (not a 3.1 task): option B

3.1 uses option A (decided, D9), so **remy_api makes no change to `agent_client.py` or `config.py` in 3.1**. If 3.2 needs customer context, option B is the candidate: `run_agent` would call `client.runs.wait(..., config={"configurable": {"business_id": N}})` from a new int setting in `Settings`, validated at startup, with a fake-client test. Decide it when 3.2 is detailed.

---

## remy_ai side: slice 3.1, the agent reads the menu

> Written 2026-11-29 from the remy_ai worktree (`featherduster`, branch `diego3008/call-kevin`, local HEAD `49d3db5`; docs are stamped `9f1eae5`, the last commit that touched the documented files). **Plan only, nothing built.** Docs freshness: `check_docs.py` says 20 fresh, 0 stale. `origin/main` of remy_ai is still `9f1eae5`.
> Decisions this plan follows (all recorded above): option A for the business (D9), no `ToolNode`, one subgraph per capability, R-1 filtering stays in remy_api.

### What changes for a customer

Today a menu or price question goes to `business_inquiry`, which answers from `src/data/menu.json`. That file has no dishes (AI-4), so the agent cannot say what is for sale. After 3.1, the agent answers menu questions from remy_api's live data. In 3.1 it only reads; it still creates nothing. A message that matches no declared category gets a fixed "I can't help with that, I can help with your food order" reply instead of an LLM answer.

### Flow

```text
START → add_message → categorize ─┬─ business_inquiry (subgraph, RAG) → END   hours, location, service
                                  ├─ menu             (subgraph, NEW) → END   menu_inquiry, new_order
                                  ├─ respond                          → END   order_change, confirmation, decline,
                                  │                                           greeting, customer_complaint, customer_feedback
                                  └─ fallback         (node, NEW)     → END   unknown value, "", None, failed to classify

menu subgraph:  START → fetch_menu → answer_menu → END
```

`fetch_menu` calls remy_api and writes `menu` (or `menu_error`). `answer_menu` asks the LLM to answer from that list only. `order_change`, `confirmation` and `decline` stay on `respond`: there is no order to change or confirm until 3.3. `fallback` is a plain node with a fixed message and no LLM call.

> **Decided and confirmed by Diego, answering in the remy_ai session (2026-11-29): `new_order` goes to `menu`** and shows what is available. A later relay through hippocamp-10 said "new_order stays on respond and the menu is shown only when the customer asks". The two differ. Diego kept the direct answer.

### The one design choice: how a menu question reaches the new subgraph

> **Decided (Q-AI-1): option 1, new category `menu_inquiry`.** Reason: `business_inquiry` is RAG over information that rarely changes and has no numbers (hours, location, service). Menu, dishes, prices and availability change and involve numbers, so they get their own category and subgraph, not RAG.

The router only sees `message_category`, and menu questions are `business_inquiry` today (the categorizer prompt lists "prices, location, available dishes" under it).

| | Option 1: new category `menu_inquiry` (recommended) | Option 2: no new category |
|---|---|---|
| How | Add `menu_inquiry` to `MessageCategory` and the categorizer prompt; router sends it, and `new_order`, to `menu` | Put `fetch_menu` before `rag_answer` inside `business_inquiry_graph`; route only `new_order` to `menu` |
| Fits the architecture | Yes. One subgraph per capability, routed by category: "Adding a flow", step 3 in `projects/remy_ai/graphs/main_graph.md` | Mixes two capabilities in one subgraph |
| Cost | Classifier boundary between `business_inquiry` and `menu_inquiry` can blur (manual case M-AI-1). Touches `MESSAGE_CATEGORIZER_PROMPT`, which AI-5.3 also plans to edit | Every inquiry, even "¿a qué hora abren?", makes 2 to 3 remy_api calls, and a remy_api outage degrades answers that never needed it |

**Recommendation and decision: option 1.** `menu_inquiry` means the customer asks to see the menu, or asks whether a dish is available or what it costs. `business_inquiry` keeps hours, location, service and general information.

### The fallback node (new requirement)

When the message matches no declared category, `fallback` replies with a fixed Spanish message and makes no LLM or remy_api call.

| Point | Plan |
|---|---|
| What counts as "no match" | `message_category` is a value outside `MessageCategory`, `""`, `None`, or the categorizer failed to classify. The categorizer's LLM call is wrapped so an exception (or an invalid structured output) leaves `message_category` as `None` and is logged, instead of crashing the run |
| Declared categories | Keep their routes. `greeting`, `customer_complaint`, `customer_feedback`, `order_change`, `confirmation`, `decline` stay on `respond`, as today |
| (a) An explicit "other/unrelated" category? | **DECIDED by Diego (2026-11-29): yes, `unrelated`.** An LLM classifier almost never returns an invalid value, so without it the fallback would fire only on empty input or an outage. `unrelated` means nothing to do with the restaurant, its food or the order; the prompt says to use it only when no other category fits. It changes the classifier boundary, so M-AI-1 checks it with the real model |
| (b) Reply | `FALLBACK_MESSAGE` in `src/prompts.py`: "Lo siento, con eso no puedo ayudarte. Pero sí puedo ayudarte con tu pedido de comida." **Approved by Diego (2026-11-29).** |
| (c) Shape | A plain node `fallback_node` in `NODES` plus a router branch and an edge to `END`. No subgraph file (the "Adding a flow" steps in `main_graph.md` are for flows with several nodes), no `ToolNode` |
| State | It returns `{"messages": [AIMessage(FALLBACK_MESSAGE)], "current_flow": "fallback"}` |

### Files

```text
src/
├── settings.py                       NEW  REMY_API_URL, BUSINESS_ID read from env, validated at startup
├── models/                           NEW  (AGENTS.md "models based in the API"; README says it should exist)
│   └── menu.py                            MenuRead, DishRead, MenuFilters, DishFilters (Pydantic v2)
├── helpers/
│   ├── remy_api_client.py            NEW  async GET helper: build URL, send, raise typed error
│   └── __init__.py                   +    helpers["remy_api_get"]
├── nodes/
│   ├── fetch_menu_node.py            NEW  async; returns {"menu": [...]} or {"menu_error": "..."}
│   ├── answer_menu_node.py           NEW  builds the prompt from `menu`, calls the LLM
│   ├── fallback_node.py              NEW  fixed reply, no LLM, no remy_api
│   ├── message_categorizer.py        +    an exception while classifying leaves message_category as None
│   └── __init__.py                   +    NODES["fetch_menu"], NODES["answer_menu"], NODES["fallback"]
├── graphs/
│   ├── menu_graph.py                 NEW  MenuGraph (graph-as-class), exports menu_graph
│   └── main_graph.py                 +    node "menu", router branches, edge menu → END
├── state.py                          +    MenuState; MainState gains menu, menu_error
├── structured_outputs.py             +    MessageCategory.menu_inquiry
└── prompts.py                        +    MENU_ANSWER_PROMPT, FALLBACK_MESSAGE; menu_inquiry line in MESSAGE_CATEGORIZER_PROMPT
tests/  conftest.py (NEW), test_settings.py, test_remy_api_client.py, test_menu_nodes.py,
        test_menu_graph.py, test_fallback.py (all NEW); test_main_graph_routing.py (extended)
pyproject.toml  +  httpx declared explicitly (0.28.1 is already installed through langgraph-sdk)
```

Router change (same `if` style, only branches added):

```diff
 def route_by_category(state: MainState) -> str:
-    if state.get("message_category") == "business_inquiry":
-        return "business_inquiry"
-    return "respond"
+    category = state.get("message_category")
+    if category == "business_inquiry":
+        return "business_inquiry"
+    if category in ("menu_inquiry", "new_order"):
+        return "menu"
+    if category in RESPOND_CATEGORIES:  # order_change, confirmation, decline, greeting, customer_complaint, customer_feedback
+        return "respond"
+    return "fallback"                   # unknown value, "", None
```

```diff
-            {"business_inquiry": "business_inquiry", "respond": "respond"},
+            {"business_inquiry": "business_inquiry", "menu": "menu", "respond": "respond", "fallback": "fallback"},
```

### State keys added

| Key | Type | Written by | Meaning |
|---|---|---|---|
| `menu` | `list[dict]` | `fetch_menu` | `[{"menu": "Brunch", "dishes": [{"id", "name", "description", "price"}]}]`, `price` as `Decimal` |
| `menu_error` | `str` | `fetch_menu` | Set when remy_api failed; `""` otherwise |
| `current_flow` | existing | `answer_menu` | `"menu"` |

Both flow through the subgraph because `MenuState` and `MainState` share the key names, as with `business_inquiry`. The thread keeps keys a node does not write, so `fetch_menu` **always writes both keys**, even on failure, so a stale menu from an earlier turn is never reused.

### HTTP client and settings

- `src/settings.py`: `REMY_API_URL` (non-empty, no trailing slash) and `BUSINESS_ID` (integer > 0), read from the environment (`langgraph.json` already loads `.env`). Validation runs when `main_graph.py` is imported, which is when `langgraph dev` starts, and the error names the variable. `tests/conftest.py` sets safe defaults so imports work. No real secret is involved; neither value is secret.
- `src/helpers/remy_api_client.py`: `async def get_json(path, filters)` builds the URL with the existing `build_url_with_model(url, model)` (`helpers["url_query"]`), sends it with an `httpx.AsyncClient` (fixed 10 s timeout) and returns the parsed list. A non-2xx status, a timeout or invalid JSON raises one `RemyApiError`. A module-level `get_client()` creates the client, so tests patch it with `monkeypatch.setattr` and an `httpx.MockTransport`, the same "patch the name in the module that uses it" pattern the RAG tests use.
- `fetch_menu` calls `GET /api/v1/menus?business_id=N&is_active=true` (for menu names) and `GET /api/v1/dishes?business_id=N&is_available=true&limit=200&offset=0`, paging with `offset` until a page has fewer than 200 rows, with a cap of 25 pages. Dishes are grouped by `menu_id`; a dish whose menu is not in the menu list is **kept** under a generic heading, not dropped (no filtering of our own, R-1).
- `build_url_with_model` turns `True` into `is_available=True`. Pydantic's bool parser accepts `True` (checked), and FastAPI uses it, so no change to the helper. Test T-AI-2 pins the exact URL.
- `answer_menu` shows prices as received (`55.50`), with no currency symbol. **Decided and confirmed by Diego in the remy_ai session (Q-AI-3).** A relay through hippocamp-10 asked for pesos in es-MX format (`$55.50`, `$1,250.00`) through a small tested helper. Not chosen; it would be one helper and one test.

### What the agent says (prompt rules, not business rules)

`MENU_ANSWER_PROMPT` tells the model: answer only from the list; if the customer asks for a dish that is not in the list, say it is not available now (R-1, second example); do not claim to have placed or changed an order, and say orders cannot be placed yet only if the customer asks to order; if `menu_error` is set, say the menu cannot be checked right now and invent nothing; if the list is empty, say nothing is available right now.

### R-1 in remy_ai

- **Reads:** nothing to filter. The call stays `GET /dishes?business_id=N&is_available=true`.
- **Writes (3.3 and later):** `POST /orders` and `POST /orders/{id}/items` answer 422 `Dish N is not available`. The agent tells the customer the dish isn't available now and creates nothing. No order writes exist in 3.1.
- **What 3.1 can prove:** only that remy_ai shows what remy_api returns and invents nothing. That remy_api hides dishes of an inactive menu is proven by remy_api's T-R1-1, not here. A fake remy_api in remy_ai tests cannot prove R-1.

### Contract needed from remy_api

Nothing beyond "Shared contract for slice 3.1". Two confirmations, no code: (1) `is_available=True` (capital T) is read as true, which Pydantic does; (2) the `limit=200` page and a final short page, as in T-MENU-7. Task 2 does not have to be built first; with the fake, 3.1 is testable on its own, and the real end-to-end check (M-AI-2) waits for Task 2.

### Task A (remy_ai 3.1): build order, TDD

One slice, stop for Diego's review at the end. Branch off `origin/main` (`git fetch` first), never on `main`; no commit, push or PR unless Diego asks. Cases are in `test-plan.md` (T-AI-1 to T-AI-14).

- [x] **Step 1:** `tests/conftest.py` (env defaults, a `fake_remy_api` fixture over `httpx.MockTransport` that records requests, a `FakeLLM` that records its prompt). Red tests T-AI-1, T-AI-2.
- [x] **Step 2:** `src/settings.py`, `src/models/menu.py`, `src/helpers/remy_api_client.py`. Green T-AI-1 to T-AI-4.
- [x] **Step 3:** `fetch_menu_node.py`. Tests T-AI-3 to T-AI-7 first. Green.
- [x] **Step 4:** `answer_menu_node.py`, `MENU_ANSWER_PROMPT`. Tests T-AI-8, T-AI-9 first. Green.
- [x] **Step 5:** `MenuState`, `menu_graph.py`, `main_graph.py` branches, `menu_inquiry` category. Tests T-AI-10 to T-AI-13 first. Green.
- [x] **Step 5b:** fallback: `fallback_node.py`, `FALLBACK_MESSAGE`, the categorizer's exception guard, the `fallback` router branch. Tests T-AI-15 to T-AI-19 first. Green.
- [x] **Step 6:** `uv run pytest`. Everything green, including the existing RAG and routing tests (T-AI-14).
- [x] **Step 7 (done 2026-11-29, stamps `be39129` and `fe3bcc7`):** hippocamp docs: new pages for the menu graph, the two nodes, `settings`, `remy_api_client`; update `main_graph.md`, `project_structure.md`, `url_querystring.md` ("Nothing calls it yet" changes), `connection.md`, `projects/remy_ai/backlog.md` (AI-4.1), re-stamp. Set `implemented_in.remy_ai` on `rules/R-1-...md` only when the order write path exists (3.3). Those are hippocamp edits for Diego or the hippocamp session.
- [ ] **Stop for Diego's review.**

### Later slices, remy_ai side (sketch)

| Slice | remy_ai adds | Needs |
|---|---|---|
| 3.2 Customer | `identify_customer` subgraph or node, `customer_id` in state, `GET`/`POST /customers` through the same client | **API-8.1**. Also option B (run config), because the graph has no chat id today; see the research questions in the remy_ai worktree, `.agents/artifacts/create-customer-conversation/`. Conversations (`API-7`) cannot hold a Telegram chat id today (`chat_id` must be a UUID) |
| 3.3 Create order | `order_graph`: collect items, confirm, `POST /orders` with the run's `thread_id`; 422 handling | 3.2, D3 to D6, D8 |
| 3.4 Change order | add, remove, change quantity | 3.3, D3 |
| 3.5 Confirm or cancel | `PATCH /orders/{id}` status | D3 |

`remy_api_client.py` gains `post_json` and `patch_json` when 3.3 needs them; 3.1 builds only the GET.

### Questions for Diego (remy_ai side; none decided)

| ID | Question | Blocks |
|---|---|---|
| Q-AI-1 | **DECIDED:** new category `menu_inquiry` (option 1) | done |
| Q-AI-2 | **DECIDED and confirmed by Diego (2026-11-29):** `new_order` and `menu_inquiry` go to `menu`; `new_order` shows the menu. A relay said the opposite; Diego kept this | done |
| Q-AI-3 | **DECIDED and confirmed by Diego (2026-11-29):** price shown as remy_api sends it, `55.50`. The `$55.50` format asked for in a relay is not built | done |
| Q-AI-4 | **DECIDED:** declare `httpx`, write the new nodes as `async` (tests use `asyncio.run`) | done |
| Q-AI-5 | **DECIDED (2026-11-29):** add an explicit `unrelated` category. Built in commit `fe3bcc7` | done |
| Q-AI-6 | **APPROVED (2026-11-29):** "Lo siento, con eso no puedo ayudarte. Pero sí puedo ayudarte con tu pedido de comida." | done |

---

## Later slices (sketch only, not detailed, not started)

What each needs from remy_api. "Exists" means verified in code today.

| Slice | Agent does | remy_api has | remy_api may need | Blocked by |
|---|---|---|---|---|
| 3.2 Customer | Identify who is ordering | `GET /customers?business_id=&phone=`, `POST /customers` (409 on a duplicate phone per business), phone is required, `String(20)`, E.164 by comment | Depends on API-8.1 (below) | **API-8.1 (Diego)** |
| 3.3 Create order | Build an order from the chat | `POST /orders` with `business_id`, `customer_id`, `channel=telegram`, `fulfillment`, `thread_id` (string, max 128, no FK), `items[{dish_id, quantity, notes}]`. Snapshots the price, recalculates the total, defaults the delivery address from the customer on create | The agent needs its `thread_id` (inference: LangGraph exposes it in the run config; not verified). Possibly a guard against duplicate open orders per thread (rule question) | 3.2 |
| 3.4 Change order | Add, remove, change quantity | `POST/PATCH/DELETE /orders/{id}/items`, each recalculates the total. Item PATCH changes only `quantity` and `notes` (a dish swap is delete + add) | Nothing required. Item edits are allowed on **any** status, including `completed` and `cancelled` | 3.3, rule D3 |
| 3.5 Confirm / cancel | Move the order to `confirmed` or `cancelled` | `PATCH /orders/{id}` with `status` | A state machine, if Diego wants one | rule D3 |

**Status transitions the API enforces today: none** (verified: `update_order` only checks the delivery address). Any status can go to any other, including `completed -> pending`. Statuses: `pending`, `confirmed`, `preparing`, `ready`, `completed`, `cancelled`; `POST` defaults to `pending`.

Also true today: an order can be created with zero items (total 0), and the agent and the dashboard are indistinguishable because `/api/v1` has no auth, so "the agent may only do X" cannot be enforced in remy_api.

### API-8.1: how a Telegram chat becomes a Customer (Diego decides)

A `Customer` needs a phone. A Telegram message carries only `chat_id` and `user_id`. It blocks 3.2 and later, not 3.1.

| Option | What the customer sees | Cost in remy_api |
|---|---|---|
| 1. The agent asks for the phone in chat | Types their number | Lowest. `GET /customers?phone=` then `POST` already exist. A race gives a 409, then the agent re-reads. Phones are free text up to 20 characters, so `+52 81...` and `81...` would create two customers; normalizing or validating E.164 is a rule to decide. The number is unverified. |
| 2. Telegram "share contact" button | Taps one button | Medium. `src/api/telegram.py` ignores non-text updates today, so it must handle `message.contact`, send a reply keyboard, and pass the phone to the agent. The number is verified by Telegram. |
| 3. Identify by Telegram id, phone optional | Nothing extra | Highest. Migration (nullable `phone`, new `telegram_user_id`, unique per business), schema and route changes. Touches the `Customer` shape the webapp reads. Delivery and contact by phone would be missing. |
| 4. Hybrid: Telegram id now, phone later | Asked only when needed | Option 3 plus the logic for when to ask. |

---

## Open decisions for Diego (none decided; do not assume)

| ID | Question | Blocks |
|---|---|---|
| D1 | **DECIDED 2026-11-29 (rule R-1):** the agent never shows or sells dishes of an inactive menu; deactivating a menu deactivates its dishes. Implemented by Tasks 2 and 3. | done, not built |
| D1a | **DECIDED 2026-11-29: design (a).** Deactivating a menu writes `is_available=false` on its dishes, plus the read-side filter. Reactivating a menu does **not** restore its dishes; staff re-enable them or create new ones from the webapp dashboard (webapp slice BRAIN-4.8, noted in R-1) | done, not built |
| D1a-2 | **DECIDED 2026-11-29: no backfill for now.** The read filter hides legacy rows from the agent without touching data. Diego may later run a SELECT for inactive menus that still have available dishes; if it returns rows, revisit (a data-only Alembic migration was the candidate: `UPDATE dishes SET is_available=false WHERE menu_id IN (SELECT id FROM menus WHERE is_active=false)`). Not planned | done |
| D1b | **DECIDED 2026-11-29: leave existing orders alone.** Diego expects it won't happen; no rule needed. Nothing in Tasks 2 and 3 touches existing orders or items | done |
| D2 | API-8.1: option 1, 2, 3 or 4 above | 3.2+ |
| D3 | Allowed status transitions, who may cancel, and whether items may change after `confirmed`. Customer cancellation is decided (`rules/R-2-cancel-before-preparing.md`), and so are staff changes (`rules/R-4-staff-order-status-changes.md`) | 3.4, 3.5 |
| D4 | Does `b_active = false` stop a business from taking orders? | 3.3 |
| D5 | Stock, order minimum, delivery fee, zone or hours: do any exist? | 3.3 |
| D6 | One open order per chat thread, or several? | 3.3 |
| D7 | Phone format: enforce E.164? | 3.2 |
| D8 | **Decided 2026-12-05: no agent auth yet.** Agent calls to `/api/v1` stay unauthenticated and remy_api stays private | decided |
| D9 | **DECIDED:** option A for 3.1 (remy_ai setting). B is a note for 3.2 | done |

## Self-review

- **3.1 now needs production changes on remy_api because of R-1:** Task 2 (read filter, cascade, three guards in `dishes.py` and `menus.py`) and Task 3 (`orders.py`). No migration, no schema change and no data step (D1a-2: no backfill). Task 1 is still tests and a doc section only.
- **Unchanged for the webapp and the agent:** every response shape (`OrderRead`, `CustomerRead`, `BusinessRead`, `DishRead`, `MenuRead`) and the agent's call `GET /dishes?business_id=&is_available=true`. New 422 cases appear only on writes (dish create/update into an inactive menu, order items with such a dish).
- Every claim about code was read in `src/api/routes/{menus,dishes,orders,_common}.py`, `src/schemas/{dish,order,customer}.py`, `src/models/{menu,dish,customer,enums}.py` and `src/api/agent_client.py`. Two points are inference and are marked: Decimal rendering as a string (stated in the webapp brief and checked by T-MENU-3), and LangGraph exposing `thread_id` in the run config.
- No rule was invented. Anything that sounds like one is in the decisions table.
