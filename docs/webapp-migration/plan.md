# Webapp on remy_api: Slice BRAIN-4.1 Plan (dashboard reads orders from remy_api)

> **Update 2026-12-08:** this plan describes slices 4.1 and 4.3 as built. Since then the dashboard requires a sign-in (Better Auth, BRAIN-5), the business comes from the signed-in user instead of `REMY_BUSINESS_ID`, and sign-in uses remy_api's Postgres directly (`auth` schema).

> **Execution rule:** run ONE slice at a time and stop for Diego's review after each. This file plans BRAIN-4.1 only; the other slices (4.2 to 4.7) are in `docs/backlog.md` and get their own task section here when they start.

**Goal:** the webapp dashboard lists the orders of one business, fetched from remy_api, showing remy_api's statuses and channels correctly.

**Decisions this builds on** (Diego, 2026-11-29, see `BRAIN-4` in `docs/backlog.md`): remy_api owns the schema and every database operation, the webapp only calls its REST API; remy_api's terminology wins; **no login for now**, the business comes from a config value.

**Architecture:** a TanStack Start server function (`getDashboard`) runs on the webapp's server, reads `REMY_API_URL` and `REMY_BUSINESS_ID` from the environment, and calls remy_api (`GET /api/v1/businesses/{id}`, `/orders`, `/customers`). Calling from the server means no CORS and no remy_api URL in the browser bundle. The dashboard route moves out of the `_authenticated` layout (which checks the Supabase session) so it is reachable without login. The page computes its stats in the browser from the returned orders, as before, but the logic now lives in a pure, tested module.

## Where the work happens

| What | Repo / path |
|---|---|
| Code + tests | webapp, worktree `~/orca/workspaces/remy-restaurant-concierge/orca` (main repo `~/remy-restaurant-concierge`) |
| This plan, test plan, backlog | hippocamp (`~/orca/workspaces/remy_brain/hippocamp`) |
| remy_api | read only, no change in this slice (`origin/main` `f6f3b6b`) |

Branch in the webapp: `diego3008/dashboard-from-remy-api`, from `origin/main`. Never commit to `main`. The repo is connected to Lovable: commits pushed to the connected branch sync back to it, so **nothing is pushed in this slice**.

## What remy_api gives us (verified against `origin/main` `f6f3b6b`)

- `GET /api/v1/orders?business_id=&limit=&offset=`: newest first (`id desc`), **`limit` max 200**, no date filter. Each order has `customer_id`, `channel`, `fulfillment`, `status`, `delivery_address`, `total` (a **string**, "38.50"), `items[]` (`dish_id`, `quantity`, `unit_price`, no names), `created_at`.
- `GET /api/v1/customers?business_id=`: `id`, `name`, `phone`. Max 200 per page.
- `GET /api/v1/businesses/{id}`: `name`, `timezone`.
- `created_at` is a **naive** timestamp in JSON (no `Z`, no offset). Assumption for this slice: it is UTC. Slice 4.6 revisits time zones, and the assumption lives in one function so it can be fixed in one place.

## Global Constraints

- Statuses are exactly `pending`, `confirmed`, `preparing`, `ready`, `completed`, `cancelled`; channels `telegram`, `whatsapp`, `phone`; fulfillment `delivery`, `pickup`. Every one has a Spanish label (customer-facing text is Spanish).
- "Open orders" are `pending`, `confirmed` and `preparing`. Cancelled orders do not count in sales.
- The window is the last 30 days, at most 5 pages of 200 orders. If the cap cuts the window short the page says so, never silently.
- A missing or invalid `REMY_API_URL` / `REMY_BUSINESS_ID`, an unreachable remy_api, or a non-2xx answer shows an error that names the cause. It never renders an empty dashboard as if there were no orders.
- No new dependency. No change to the `src/integrations/supabase/` files. Nothing outside the dashboard flow is removed in this slice.
- Tests never call a real remy_api: fake `fetch`.
- Commit messages in English, ending with `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Run `npx vitest run`, `npx tsc --noEmit` and `npx vite build` before claiming done. `eslint` already fails on formatting repo-wide (slice 4.7); files touched here must add no new error types.

## Deliberately dropped from the dashboard in this slice

- **Status change** (needs `PATCH /orders/{id}`, slice 4.3): the status is shown read-only.
- **"Agregar pedido"** (remy_api needs a customer and dishes, the Lovable form took free text; undecided): the button is removed.
- **Product names** (slice 4.2): the table shows "N productos".

## Review Focus

1. A Telegram order must show as "Telegram", not "Manual", and count in the channel card.
2. A `pending` order must be counted as open and show a label (the old dropdown rendered it blank).
3. A customer missing from remy_api's answer must not break the table.
4. The window must not silently drop orders: stop paging only when the oldest order fetched is outside the window or there are no more rows.
5. A failing remy_api must be visible as an error.

## File Structure

| File | Responsibility |
|---|---|
| `src/lib/remy-api.server.ts` (create) | Server-only. Reads config, calls remy_api, pages, joins customers, returns `DashboardData`. Exposes `fetchDashboard(config, fetchImpl, now)` for tests |
| `src/lib/dashboard.functions.ts` (create) | `getDashboard` server function, a thin wrapper around `fetchDashboard` |
| `src/lib/dashboard-stats.ts` (create) | Pure `computeStats(orders, now)` |
| `src/lib/order-labels.ts` (create) | Status, channel and fulfillment values from remy_api, and their Spanish labels |
| `src/lib/dashboard-types.ts` (create) | `DashboardOrder`, `DashboardData`, `DashboardResult` |
| `src/lib/money.ts` (create), `src/lib/session.ts` (modify) | `money` moved out of `session.ts`, which imports the Supabase client; `session.ts` re-exports it |
| `src/components/remy/OrdersTable.tsx` (create) | Presentational table with status and channel badges |
| `src/routes/dashboard.tsx` (create, replaces `_authenticated/dashboard.tsx`) | Route using the pieces above. `ssr: "data-only"`: the loader runs on the server, the page renders in the browser, so times use the viewer's clock and there is no hydration mismatch |
| `src/components/remy/AppShell.tsx` (modify) | Optional sign-out button (hidden on the dashboard, no session there) |
| `src/routes/_authenticated/admin.tsx` (modify) | Drop the `restaurant` search param from the "Panel" link |
| `src/lib/remy-api.server.test.ts`, `dashboard-stats.test.ts`, `order-labels.test.ts`, `src/components/remy/OrdersTable.test.tsx` (create) | One file per piece |
| `.env.example` (create) | Documents `REMY_API_URL` and `REMY_BUSINESS_ID` |

---

### Task 1: Dashboard shows remy_api orders (BRAIN-4.1)

- [x] **Step 1: Branch.** `git status` clean, then `git switch -c diego3008/dashboard-from-remy-api origin/main` in the `orca` worktree.
- [x] **Step 2: Labels (T-LBL).** Write `order-labels.test.ts`: every status and channel value has a non-empty Spanish label. Run, see it fail, create `order-labels.ts`.
- [x] **Step 3: Stats (T-STAT).** Write `dashboard-stats.test.ts` with fixed `now`: cancelled excluded from sales, open = pending + confirmed + preparing, telegram/whatsapp/phone counted, today's sales and orders, 30-day total and average, 14 day buckets. Run, see fail, extract `computeStats` from the old `useMemo`.
- [x] **Step 4: Fetching (T-API).** Write `remy-api.server.test.ts` with a fake `fetch` that serves fixtures per URL: URL building and trailing slash, customer join, items counted by quantity, `total` string to number, naive timestamp read as UTC, paging stops when the oldest order is outside the window, 5 page cap flagged as `truncated`, missing config errors name the variable, non-2xx and network failure errors. Run, see fail, implement `fetchDashboard`, then the `getDashboard` wrapper.
- [x] **Step 5: Table (T-UI).** Write `OrdersTable.test.tsx`: a Telegram `pending` order renders "Telegram", "Pendiente", the customer's name and "2 productos"; an order without customer name renders a dash. Run, see fail, create `OrdersTable.tsx`.
- [x] **Step 6: Route.** Move the dashboard to `src/routes/dashboard.tsx`, load through `getDashboard`, show errors and the truncation notice, use `computeStats`, `OrdersTable`, and `AppShell` without sign-out. Fix the admin link. Let `vite build` regenerate `routeTree.gen.ts`; do not edit it by hand.
- [x] **Step 7: Run** `npx vitest run`, `npx tsc --noEmit`, `npx vite build`. All green.
- [x] **Step 8: Evidence against a fake remy_api (M-0).** Serve fixtures from a small local script (scratchpad, not committed), start the dev server with `REMY_API_URL` pointing at it, request `/dashboard` and check the server-rendered HTML contains the Telegram order. Record in the test plan.
- [x] **Step 9: Docs.** `.env.example`; update the `BRAIN-4.1` row in `docs/backlog.md`.
- [x] **Step 10: Commit** in the webapp, one commit for the slice, **when Diego asks**. Never push (the branch has no upstream on purpose).
- [ ] **Step 11 (Diego): M-1** run remy_api locally with real data, set the two variables in the webapp's local env, open `/dashboard`.

### Task 3: Staff change an order's status (BRAIN-4.3)

Decided by Diego 2026-12-05: `rules/R-4-staff-order-status-changes.md`. No remy_api change.

- [x] `STAFF_TRANSITIONS` in `order-labels.ts`; `changeOrderStatus` reads the order, checks it is the configured business's and that the change is allowed, then patches.
- [x] `updateOrderStatus` server function; buttons per status in `OrdersTable`, with a confirmation before cancelling; the dashboard reloads after each attempt.
- [x] Tests first, seen failing, then 56 passing; `tsc --noEmit` and `vite build` ok.
- [ ] **(Diego) M-2:** with real data, confirm an order on `/dashboard`, reload and see it stayed `Confirmado`; cancel another and check the confirmation dialog.

## Self-review

- **Coverage:** every Review Focus line has a case in `test-plan.md`.
- **Proportion:** one slice, one task. No remy_api change. The removed features are listed above, not hidden.
- **Open assumption:** naive timestamps are UTC. Confirm with the first real order (M-1), where a Telegram message sent at a known local time shows the expected hour.
