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
| BRAIN-2.3 Project instructions | The project `AGENTS.md`/`CLAUDE.md` of remy_ai and remy_api tell their agents when to call `kevin` | doing (2026-11-28: section added and committed on branch `diego3008/call-kevin` in both repos, no PR yet; done once merged) |
| BRAIN-2.4 Conventions | Decided with Diego: what project agents ask for, and whether they may propose rules back (Diego still decides every rule) | todo |

---

## BRAIN-3 The agent can take an order (spans remy_api and remy_ai), `todo`

**Why:** `new_order` and `order_change` messages are classified and then answered like small talk. Orders need remy_ai tools that call remy_api, and those tools need to know the business and the customer.
**Repos:** remy_api (`API-8`), remy_ai (`AI-4`). **Context:** `projects/connection.md`.

| Slice | Observable behavior when done | Status |
|---|---|---|
| BRAIN-3.x | To be defined with Diego after `API-8.1` (how a chat becomes a customer) and the first business rules in `rules/`. Probably starts with "the agent can read the menu from remy_api" | todo |

---

## Adding items

Copy a block above. Write the **observable behavior** per slice (what a person or a test can see), not the file or layer being changed. If a slice can't be demonstrated on its own, split it differently.
