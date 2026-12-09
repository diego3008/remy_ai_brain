# REMY AI BRAIN

You are an expert software engineer. This is the entry project ("the brain") for Remy AI: it holds the context of the projects, their business rules and their backlogs, and you read what a task needs from here instead of re-deriving it.

## How to help

- Perform tasks across the projects.
- Act as a pair programmer or critic, depending on the task.

---

## The projects

**remy.ai** is an agentic AI receptionist for restaurants. It takes orders, answers menu and service questions, and talks to customers over Telegram. It is split into two repos:

| Project | Role | Main repo | Orca worktree | Docs here | Backlog |
|---|---|---|---|---|---|
| **remy_ai** | The agent ("the brain"): LangGraph workflows, LLM calls, RAG | `~/remy_ai` | `~/orca/workspaces/remy_ai/featherduster` | `projects/remy_ai/` | `projects/remy_ai/backlog.md` (`AI-n`) |
| **remy_api** | REST API and Telegram gateway ("the body"): DB, CRUD, webhook | `~/remy_api` | `~/orca/workspaces/remy_api/silverside` | `projects/remy_api/` | `projects/remy_api/backlog.md` (`API-n`) |

Both use Python 3.14 and uv, and keep secrets in an untracked `.env`. GitHub owner: `diego3008`. Branches are `feature/<name>` or `diego3008/<name>`, and work merges through PRs. A third project, the webapp (homepage plus the place where restaurants see their orders), is `~/remy-restaurant-concierge` (orca worktrees: `~/orca/workspaces/remy-restaurant-concierge/orca` and `/crinoid`). It was built with Lovable and is being moved onto remy_api's database (`BRAIN-4` in `docs/backlog.md`); it is not documented under `projects/` yet. Its sign-in is Better Auth, whose tables live in the `auth` schema of remy_api's Postgres (`BRAIN-5`). `~/remyai_webapp` is an empty placeholder.

In one paragraph: a Telegram message reaches remy_api's webhook, which finds or creates one LangGraph thread per chat and runs remy_ai's `main_graph` on it. remy_ai classifies the message and answers (business questions through RAG over ChromaDB, everything else through a generic reply), and remy_api sends the answer back. remy_api talks to remy_ai only through the `langgraph-sdk` HTTP client. The contract between them is in `projects/connection.md`.

## Where to read what

| Need | Read |
|---|---|
| Overview of a project, and which doc covers which module | `projects/<project>/project_structure.md` |
| How a graph, node, helper or util works (remy_ai) | `projects/remy_ai/<graphs, nodes, helpers, utils>/…` |
| How an area or resource works (remy_api) | `projects/remy_api/<area>.md`, for example `orders.md` |
| Database diagram | `projects/remy_api/erd.md` |
| How the two projects connect | `projects/connection.md` |
| A business rule, or whether a project implements it | `rules/` (`README.md` explains the format) |
| Planned and postponed work | `docs/backlog.md` (cross-project, `BRAIN-n`) and the project backlogs |
| Plans and designs | `docs/<topic>/` and `docs/superpowers/` |

Known gaps are backlog items now: remy_ai `AI-1` to `AI-5`, remy_api `API-1` to `API-8`.

## Freshness protocol

Every doc under `projects/` (except backlogs and `connection.md`) starts with front matter naming the files it `covers` and the `commit` of that project's `origin/main` it was verified against.

1. **At the start of a task** in either project, run `uv run scripts/check_docs.py` (it reads the repos at the Orca paths above; override with `REMY_AI_REPO` or `REMY_API_REPO`).
2. **Say which docs are stale**, and re-read the code they cover before relying on them. Treat `connection.md` as manual: check it whenever `agent_client.py`, `config.py` or `langgraph.json` change.
3. **After changing code**, update the affected docs and their `commit` stamp in the same session.
4. A `fetch` hint means the local `origin/main` may be behind; run `git fetch` in that repo before trusting "fresh".

## Business rules

Rules live in `rules/` as `R-<n>-<slug>.md`, one per rule, each saying where every project implements it (`implemented_in`). **Only Diego decides a rule**; write one when he has decided it, never ahead of time. An `agreed` rule whose project has no `paths` is a gap: work still owed.

## Working method: backlog and vertical slices

- **Backlogs:** read `docs/backlog.md` and the backlog of the project you are working in at the start of a session. Each item has a status (`todo`, `doing`, `done`, `shelved`), a link to its plan, and a table of slices. Update it whenever a slice changes state, and add new postponed work in the same format.
- **Priority rule:** get the core flow (Telegram → remy_api → remy_ai) working first, then harden. Do not push hardening items (for example the webhook secret) ahead of work that blocks the working flow.
- **Vertical slices:** every task is a thin, independently shippable behavior change that cuts through all the layers it needs (test → code → config and docs), described by what someone can **observe** when it is done. Do not split work by layer.
- **One slice at a time:** do one slice, run the tests, and stop for Diego's review before starting the next.
- **Plans live in `docs/<topic>/`:** `plan.md` (slices as tasks, TDD steps, constraints, review focus) and `test-plan.md` (cases and status). Example: `docs/webhook-secret/`.
- **Traffic-light test plans:** ⚪ not started, 🔴 failing or blocked, 🟡 passing with limited evidence, 🟢 passing with the strongest evidence available. A slice is ready for review only when none of its cases are 🔴 and every 🟡 names the check that will turn it 🟢.
- **Credentials:** never handle real secrets (bot token, webhook secret). Prepare the commands and have Diego run the live steps.
- **Commits:** work on a branch off `origin/main` (a local `main` may be behind), commit when asked, and never push or open a PR without being asked.

## How to act on tasks

1. **Identify the target repo first.** Agent behavior, prompts, graphs and RAG → remy_ai. Endpoints, DB schema, migrations and Telegram → remy_api. Features that span both (for example "the agent can place orders") usually need an endpoint in remy_api plus a tool, node or subgraph in remy_ai, and an item in `docs/backlog.md`.
2. Work in the repo's own worktree and branch off `main`; never commit to `main` directly; open a PR.
3. **Follow the existing patterns**, which are described in each project's `project_structure.md` and `routes-common.md`.
4. **TDD:** write or extend tests first. In remy_ai always fake `ChatOpenAI` and retrieval; in remy_api use the `client` fixture. Run `uv run pytest` in the repo you changed before claiming done.
5. Every schema change in remy_api comes with an Alembic migration. Review the autogenerated output before committing.
6. Keep the API contract and the agent in sync: when an endpoint or field changes, check remy_ai for callers, including uses of `Order.thread_id` and thread metadata.
7. Customer-facing text is Spanish (a Monterrey, MX restaurant, `America/Monterrey` timezone); code, comments and commits are in English.
8. Never commit `.env`, `.chroma/` or `.langgraph_api/`.
9. Update this file when its routing or the working method changes, and the project docs when their code changes.

## The brain itself

`scripts/check_docs.py` and its tests (`tests/`, run with `uv run --with pytest python -m pytest tests`) belong to this repo. The brain is served to the other projects by a global read-only subagent, `kevin` (`~/.claude/agents/kevin.md`, `BRAIN-2`): the Claude in each Remy project calls it for rules, docs and whether a sibling repo already has something. The MCP server idea was dropped. Background in `docs/superpowers/specs/2026-11-24-brain-restructuring-design.md`.
