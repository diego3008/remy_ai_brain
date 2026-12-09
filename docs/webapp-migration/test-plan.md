# Webapp on remy_api: Test Plan for BRAIN-4.1 (traffic lights)

Companion to `plan.md`. Key to the lights: `docs/webhook-secret/test-plan.md` (⚪ not started, 🔴 failing or blocked, 🟡 passing with limited evidence, 🟢 passing with the strongest evidence available). A slice is ready for review only when none of its cases are 🔴 and every 🟡 names the check that will turn it 🟢.

## Automated cases (webapp, `npx vitest run`)

| ID | Case | Expected | Evidence ceiling | Status |
|---|---|---|---|---|
| T-LBL-1 | Every order status value | Has a Spanish label | 🟢 | 🟢 |
| T-LBL-2 | Every channel value | Has a Spanish label (Telegram, WhatsApp, Teléfono) | 🟢 | 🟢 |
| T-STAT-1 | Cancelled order | Excluded from sales and averages | 🟢 | 🟢 |
| T-STAT-2 | `pending`, `confirmed`, `preparing` orders | Counted as open; `ready`, `completed`, `cancelled` are not | 🟢 | 🟢 |
| T-STAT-3 | Telegram, WhatsApp and phone orders | Each counted in its own channel | 🟢 | 🟢 |
| T-STAT-4 | Orders today and earlier | Today's sales and count only include today | 🟡 until M-1 (time zone) | 🟡 |
| T-STAT-5 | 14-day chart | 14 buckets, sales land on the right day, empty days are 0 | 🟡 until M-1 (time zone) | 🟡 |
| T-API-1 | Base URL with and without trailing slash | Requests go to `<base>/api/v1/...` with `business_id`, `limit=200`, `offset` | 🟡 until M-1 | 🟡 |
| T-API-2 | Orders and customers returned | Order carries customer name and phone from `customer_id` | 🟡 until M-1 | 🟡 |
| T-API-3 | Customer not in remy_api's answer | Order kept, customer name is null | 🟢 | 🟢 |
| T-API-4 | Order with items (2 + 1) | Item count is 3; `total` string "38.50" becomes 38.5 | 🟢 | 🟢 |
| T-API-5 | `created_at` without offset | Read as UTC | 🟡 until M-1 (assumption) | 🟡 |
| T-API-6 | Oldest order of page 1 is outside the window | No page 2 requested; older orders dropped | 🟢 | 🟢 |
| T-API-7 | Whole page inside the window | Next page requested until a short page or an old order | 🟢 | 🟢 |
| T-API-8 | 5 full pages all inside the window | Stops at 5 and returns `truncated: true` | 🟢 | 🟢 |
| T-API-9 | `REMY_API_URL` or `REMY_BUSINESS_ID` missing or not a number | Error names the variable; no request made | 🟢 | 🟢 |
| T-API-10 | remy_api answers 404 for the business | Error mentions the business id and the status | 🟡 until M-1 | 🟡 |
| T-API-11 | `fetch` rejects (remy_api down) | Error says remy_api is unreachable and names the request, never remy_api's address | 🟢 | 🟢 |
| T-UI-1 | Telegram `pending` order | Table shows "Telegram", "Pendiente", customer name, "2 productos" | 🟢 (also seen in a browser, M-0) | 🟢 |
| T-UI-2 | Order without a customer name | Shows a dash | 🟢 | 🟢 |
| T-API-12 | remy_api answers with a body the webapp does not understand | Error says the answer was unexpected | 🟢 | 🟢 |
| T-UI-3 | Delivery order, 1 item, empty list | "Entrega: <address>", "1 producto", empty-state message | 🟢 | 🟢 |
| T-ALL | Whole suite, `tsc --noEmit`, `vite build` | All pass (existing routing test included). 33 tests | 🟢 | 🟢 |

## Manual and integration cases

| ID | Who | Check | Pass criteria | Status |
|---|---|---|---|---|
| M-0 | agent | Dev server against a fake remy_api serving fixtures; request `/dashboard` | The page lists the Telegram order with its Spanish labels; with the fake stopped, an error message instead | 🟢 (fake data; the real one is M-1) |
| M-1 | Diego | Real remy_api with real data, `REMY_API_URL` and `REMY_BUSINESS_ID` set locally | `/dashboard` lists the real orders; a Telegram order shows "Telegram"; the hour of a known order is right (settles the UTC assumption); the business name is in the title | ⚪ |
| M-2 | Diego | BRAIN-4.3: change and cancel real orders from `/dashboard` | The new status persists after reload; cancelling asks first | ⚪ |
| M-3 | Diego | BRAIN-5.1: sign in on the webapp with Better Auth, then sign out | `/dashboard` shows the user's restaurant and its orders; status buttons work; after signing out `/dashboard` asks to sign in | ⚪ (the 2026-12-05 sign-in was with Clerk, since removed) |
| M-4 | Diego | BRAIN-5.2: sign in as admin, create a restaurant and add a user with a spare email | `/admin` lists the restaurant and the user; that person signs in, sees only that restaurant's dashboard, and is sent away from `/admin` | ⚪ |
| M-5 | Diego | From `/admin`, open **Ver panel** on two restaurants and change an order status; as staff, edit `?business=` to another id | The admin sees each business's own orders and the change persists; staff never see the other business (they get their own restaurant, or the picker) | ⚪ |
| M-6 | Diego | BRAIN-5.2: add an existing user's email to a second restaurant, then sign in as them | The password is unchanged; the dashboard asks which restaurant and can switch between them | ⚪ |

## Known risks outside this slice

| Light | Risk | Note |
|---|---|---|
| 🟡 | remy_api timestamps are naive, so the hour shown depends on an assumption | Settled by M-1, handled properly in slice 4.6 |
| 🟡 | Manual orders are off the dashboard until a decision | Listed in `plan.md` |
| 🟡 | R-4 is enforced only by the webapp, and not atomically | remy_api accepts any status change |
| 🟡 | remy_api `/api/v1` has no auth: the webapp's sign-in does not protect it | Keep remy_api private. BRAIN-5 "Not decided" |
| 🟡 | `eslint .` already fails on formatting repo-wide | Slice 4.7. The files of this slice are Prettier-formatted and lint clean |
| 🟢 | The admin page's "Panel" button and the header logo led to the wrong places | Resolved: **Ver panel** opens each restaurant's own business, and `/app` redirects by role (webapp PR #2) |
| 🟡 | The chart animation did not finish in headless Chrome, so the first screenshot showed no bars; with the animation off the bar was there. Not a data bug, but not seen animating in a real browser | Check at M-1 |

## Execution log

| Date | Task | Changes | Notes |
|---|---|---|---|
| 2026-11-29 | 4.1 | All automated cases written first and seen failing (modules missing), then passing: 33 tests. Three mutations (page cap 5→6, `pending` not open, cancelled counted in sales) each made a test fail, then were reverted | `tsc --noEmit` clean, `vite build` ok, eslint clean on the new files |
| 2026-11-29 | 4.1 | M-0 🟢 | Fake remy_api on port 8099 and `vite dev`: the server called `/businesses/7`, `/orders`, `/customers` once each; the page (headless Chrome screenshot) showed the Telegram pending order, the WhatsApp delivery order with its address, the cancelled phone order outside the sales figures, and "1 · 1 · 0" by channel. With the fake stopped the page showed "remy_api is unreachable (GET /businesses/7)" and remy_api's address was not in the HTML. The dev server read the two variables from `.env.local`. The client bundle has no server code (the only match for `REMY_API_URL` is the help text naming it) |
| 2026-12-08 | 5.1, 5.2 | Better Auth replaced Clerk (webapp PR #2, `de31f86`); M-3 reset, M-6 added | Not tried on a deployed build |
