# Hippocamp backlog

Cross-project work and work on the brain itself, kept as **vertical slices**: each slice is a small, independently shippable behavior change (test → code → docs), not a layer.

Work that touches only one project lives in that project's backlog:

- remy_ai: `projects/remy_ai/backlog.md` (`AI-n`)
- remy_api: `projects/remy_api/backlog.md` (`API-n`)

**Ids:** `BRAIN-n` here. **Status:** `todo` · `doing` · `done` · `shelved`. For test status use the traffic-light key in `docs/webhook-secret/test-plan.md` (⚪ not started, 🔴 failing, 🟡 weak evidence, 🟢 verified).

**Priority rule:** get the core flow (Telegram → remy_api → remy_ai) working first, then harden.

Run one slice at a time and stop for review after each.

---

## BRAIN-1 Brain restructuring (piece 1 of 4), `doing`

**Why:** the single `AGENTS.md` was a 358-line snapshot that drifted from the code and was loaded in every session. The brain now keeps per-project docs stamped with a commit, a rules folder and per-project backlogs, so context is read on demand and stale docs can be detected.
**Repo:** hippocamp
**Design:** `docs/superpowers/specs/2026-11-24-brain-restructuring-design.md` · **Plan:** `docs/superpowers/plans/2026-11-24-brain-restructuring.md`

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-1.1 Staleness check | `uv run scripts/check_docs.py` says which stamped docs are fresh or stale against each project's `origin/main`, and exits non-zero if any is not fresh | done |
| BRAIN-1.2 Rules folder | `rules/` has a template and a README, and no invented rules | done |
| BRAIN-1.3 remy_ai docs | Every `src/` file in remy_ai has a doc, and all report fresh | done |
| BRAIN-1.4 remy_api docs | Every `src/` file in remy_api has a doc, the ERD lives with them, and the old `B-1`/`B-2` ids are now `API-1`/`API-2` | done |
| BRAIN-1.5 New `AGENTS.md` | `AGENTS.md` is about 100 lines and routes to the docs; no fact was dropped except on purpose | done |
| BRAIN-1.6 Merged | The `brain-restructuring` branch is reviewed and merged through a PR | todo |

---

## BRAIN-2 Global `kevin` subagent (pieces 2 to 4), `doing`

**Why:** the Claude working inside remy_ai, remy_api or remyai_webapp should ask the brain for context, such as "what is the business rule for X?" or "is there already something in the other project?", while Diego builds a feature.
**Decision (2026-11-25):** no MCP server. A read-only subagent in the global `~/.claude/agents/` folder is visible from every project on Diego's machine and reads hippocamp directly. This replaces the MCP plan, `.mcp.json` wiring and the `pyproject.toml` it would have needed.
**Design notes:** `docs/superpowers/specs/2026-11-24-brain-restructuring-design.md`, "Notes for later pieces" (the overlap check: docs + live code search + rules, then backlog as plans only, still applies).

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-2.1 Subagent exists | From a session in remy_ai or remy_api, asking for `kevin` returns a cited answer about a feature and says when a doc is stale | done (2026-11-26: asked what remy_ai does with `Order.thread_id`, it answered that remy_ai never touches it and cited `agent_client.py`, `order.py`, `orders.py`, and reported docs 20 fresh; citations re-checked by hand) |
| BRAIN-2.2 Sibling overlap check | Asked "does remy_api already have X?" from remy_ai, it answers from sibling docs, live code search and rules, naming the source of each finding | done (2026-11-26: asked "can remy_ai's agent read menus?", it found `GET /menus` and `GET /dishes`, no caller in remy_ai, no rule, and the backlog items; endpoints and the empty remy_ai grep re-checked by hand) |
| BRAIN-2.3 Project instructions | The project `AGENTS.md` of remy_ai and remy_api tell their agents when to call `kevin` | doing (2026-11-28: section added and committed on branch `diego3008/call-kevin` in both repos, no PR yet; done once merged) |
| BRAIN-2.4 Conventions | Decided with Diego: what project agents ask for, and whether they may propose rules back (Diego still decides every rule) | todo |

---

## BRAIN-3 The agent can take an order (spans remy_api and remy_ai), `todo`

**Why:** `new_order` and `order_change` messages are classified and then answered like small talk. Orders need remy_ai tools that call remy_api, and those tools need to know the business and the customer.
**Repos:** remy_api (`API-8`), remy_ai (`AI-4`). **Context:** `projects/connection.md`.

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-3.x | To be defined with Diego after `API-8.1` (how a chat becomes a customer) and the first business rules in `rules/`. Probably starts with "the agent can read the menu from remy_api" | todo |

---

## BRAIN-4 The webapp runs on remy_api's database (spans remy_api and the webapp), `todo`

**Why:** the webapp (`~/remy-restaurant-concierge`, built with Lovable; the customer-facing homepage and the place where restaurants see the orders remy_ai takes) talks straight to Supabase for auth, authorization (RLS) and data. Orders, businesses and the rest now live in remy_api's Postgres, so the webapp has to read them from there.
**Repos:** the webapp (new, not yet documented under `projects/`), remy_api (endpoints it needs). **Inspected:** 2026-11-29 at webapp commit `e783c3f`.
**Decisions (Diego, 2026-11-29):**
1. **remy_api owns the schema** and every database operation. The webapp never connects to Postgres: it calls remy_api's REST API from its server side.
2. **Users and roles** live in Clerk (2026-12-05, replacing the plan to store them in remy_api's database). Per-restaurant API keys are not carried over for now.
3. **remy_api's model and terminology win.** Nothing from Lovable's model is kept: `business` instead of `restaurant`, remy_api's order statuses (`pending`, `confirmed`, ...), channels (`telegram`, `whatsapp`, `phone`), `order_items` joined to `dishes`, customers as a table.
4. **Supabase goes away completely**, including the generated files under `src/integrations/supabase/`, `supabase/`, `drizzle/`, the `SUPABASE_*` env values and the Lovable block in the webapp's `AGENTS.md`. Deleted inside the slice that replaces what each file does, never ahead of it.

**Decided (Diego, 2026-11-29):** no login for now. The dashboard shows the business given by a config value (`REMY_BUSINESS_ID`), for development only; do not expose the webapp publicly while remy_api's `/api/v1` has no auth either.

**Decided (Diego, 2026-12-05):**
- Login is no longer postponed: Clerk is the auth service (BRAIN-5). The Supabase login stays only for the old admin page until BRAIN-5 replaces it.
- No agent authentication yet: per-restaurant API keys are removed, agent calls to remy_api are unauthenticated, and remy_api stays private.
- Users and roles follow `rules/R-3-user-roles-and-business.md`.
- One slice at a time, stopping for review.

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-4.1 Dashboard reads orders from remy_api | The webapp dashboard lists the orders of one business fetched from remy_api (`GET /api/v1/orders?business_id=`), with remy_api's statuses and channels shown correctly (a Telegram order says "Telegram", a `pending` order is counted as open). Needs `REMY_API_URL` and `REMY_BUSINESS_ID` in the webapp. **No login for now (Diego, 2026-11-29): the business comes from the config value.** Plan: `docs/webapp-migration/plan.md`. 2026-11-29: built on branch `diego3008/dashboard-from-remy-api` in the webapp (commit `7ddccda`, pushed on `diego3008/clerk-auth`, not merged), 33 tests, M-0 green against a fake remy_api; waiting for Diego's review and M-1 against real data | doing |
| BRAIN-4.2 Order detail shows real items | Each order shows its items with dish names and prices from `order_items`, and the delivery address when it is a delivery. 2026-12-05: built on the same webapp branch as 4.1 (commit `fc929e0`, pushed on `diego3008/clerk-auth`, not merged), 37 tests, checked over HTTP against a fake remy_api; not seen in a browser or with real orders; no remy_api change | doing |
| BRAIN-4.3 Status change goes through remy_api | Changing an order's status in the dashboard calls `PATCH /api/v1/orders/{id}` and persists. Allowed changes: `rules/R-4-staff-order-status-changes.md`. 2026-12-05: built on the same webapp branch as 4.1 and 4.2 (commit `652b27b`, pushed on `diego3008/clerk-auth`, not merged), 56 tests against a fake `fetch`; the button-to-remy_api path has not been run in a browser (M-2) | doing |
| BRAIN-4.4 Businesses come from remy_api | Replaced by BRAIN-5.2 | done as part of 5.2 |
| BRAIN-4.5 Supabase removed | After BRAIN-5 replaces the login: `grep -ri supabase` finds nothing in the webapp, the order-intake route `/api/public/orders` is gone (remy_ai creates orders through remy_api), the app builds and its tests pass | todo |
| BRAIN-4.6 Stats in the business's time zone and in MXN | "Today" and the 14-day chart follow the business's `timezone` (America/Monterrey) and money shows as MXN, whatever the browser's settings | todo |
| BRAIN-4.7 Repo hygiene | `.env` is untracked and ignored, `eslint .` has no errors, the webapp has its own `AGENTS.md` without the Lovable block, and its docs are added under `projects/` and covered by `scripts/check_docs.py` | todo |
| BRAIN-4.8 Staff manage menus and dishes | In the dashboard a staff member can activate or deactivate a menu, re-enable a dish and create a new dish through remy_api (`PATCH /menus/{id}`, `PATCH` and `POST /dishes`), and sees remy_api's 422 when the rule R-1 refuses (for example enabling a dish in an inactive menu). Reason: reactivating a menu does not bring its dishes back (`rules/R-1-inactive-menu-hides-dishes.md`, Diego 2026-11-29). Depends on remy_api's BRAIN-3.1 guards | todo |

**Not decided yet:** how a staff member adds a manual order (remy_api needs a customer and dishes, the Lovable form took free text), and whether the webapp stays on a Cloudflare Worker target. Both get a slice once Diego decides.

---

## BRAIN-5 Users and roles with Clerk, `doing`

**Why:** the Lovable webapp keeps admins and staff in Supabase. Diego chose Clerk as the auth service (2026-12-05). Rule: `rules/R-3-user-roles-and-business.md`.
**Decided (Diego, 2026-12-05):** one Clerk organization per business; users stored in Clerk; no public sign-up; no existing users to import; only a business's first user can invite staff; no API keys for now.

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-5.1 Sign in with Clerk | `/dashboard` requires a Clerk sign-in and shows the signed-in user's business | doing: built on webapp branch `diego3008/clerk-auth` (commit `b0be8e9`, pushed on `diego3008/clerk-auth`, not merged), 65 tests, signed-out redirect checked over HTTP, sign-in confirmed by Diego; the rest of M-3 is open |
| BRAIN-5.2 Admin creates a business | The admin signs in to `/admin`, sees remy_api's businesses, creates one (name, phone; WhatsApp and address dropped, Diego 2026-12-05) and invites its first user (replaces BRAIN-4.4) | doing: built on webapp branch `diego3008/clerk-auth` (commits `2314702` and `99782dc`, pushed on `diego3008/clerk-auth`, not merged), 79 tests; the admin can open and change any business's dashboard, replacing `REMY_BUSINESS_ID` (M-5); listing checked read-only against real data; creating and inviting wait for Diego (M-4) |
| BRAIN-5.3 Business invites staff | A business's first user invites colleagues; nobody ends up in two businesses | todo |
| BRAIN-5.4 Supabase removed | Replaces BRAIN-4.5 | todo |

**Not decided:** whether remy_api should verify Clerk tokens, and when (its `/api/v1` is still open).

---

## Adding items

Copy a block above. Write the **observable behavior** per slice (what a person or a test can see), not the file or layer being changed. If a slice can't be demonstrated on its own, split it differently.
