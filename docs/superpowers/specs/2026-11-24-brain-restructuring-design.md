# Brain restructuring: design (piece 1 of 4)

Date: 2026-11-24 · Branch: `brain-restructuring` · Status: awaiting approval

## Intent and why

Hippocamp ("the brain") is the entry project for Remy AI. Today everything lives in one 358-line `AGENTS.md` that is loaded into every session and is a snapshot that drifts from the code.

> **Update 2026-11-25:** the MCP server was dropped. Pieces 2 to 4 are now a global read-only subagent, `kevin`, in `~/.claude/agents/` (see `BRAIN-2` in `docs/backlog.md`). Where this doc says "MCP server" or "server", read "subagent".

The end goal is an MCP server in hippocamp. The Claude working inside remy_ai or remy_api asks hippocamp for context ("what is the business rule for X?", "does the other project already have something for this?") while Diego builds a feature. This document covers only the first piece, the content the server will later serve.

Full sequence, one piece at a time, each with its own design:

1. **This doc:** per-project docs, business rules folder, a staleness check, a slimmer `AGENTS.md`.
2. Hippocamp MCP server (one server only; the projects register it as a client via `.mcp.json`).
3. Wiring remy_ai and remy_api to it.
4. Communication conventions (what project agents ask for, and whether they may write rules back).

## Goals

- `AGENTS.md` shrinks to about 80 lines: role, project table, how to act, working method, and the freshness protocol. It points at the docs below and no longer holds structure trees.
- One folder per project with a `project_structure.md` index and detailed docs below it.
- A `rules/` folder as the single home for business rules, each linked to where it is implemented in each project.
- Every doc carries a commit stamp, and a script reports which docs are stale.
- One backlog per project (`projects/<name>/backlog.md`) for work that touches only that project. `docs/backlog.md` stays as the hippocamp backlog for cross-project and brain work and links to the project ones. Same format as today, with ids prefixed per backlog (`API-n`, `AI-n`, `BRAIN-n`). `B-1` becomes `API-1` and `B-2` becomes `API-2`, with references in `AGENTS.md` and `docs/webhook-secret/` updated.

## Non-goals

- No MCP server, `.mcp.json` or per-project servers in this piece.
- No invented business rules. `rules/` ships with a template and no rules.
- No code changes in remy_ai or remy_api.
- Documenting `~/remyai_webapp` (still listed as a known gap).

## Anti-goals (a failure even if it technically works)

- Docs that restate the code line by line and go stale on the first refactor.
- A rule written down that Diego has not decided.
- A staleness check that cries wolf so often it gets ignored.

## Constraints

- Docs and code comments in English; customer-facing text quoted in Spanish where relevant.
- Never handle real secrets. Never commit `.env`, `.chroma/`, `.langgraph_api/`.
- Work on a branch off `origin/main`. Commit and push only when asked.
- Doc facts must come from reading the code at the stamped commit, not from the old `AGENTS.md` alone, since it is a snapshot.

## Approaches considered

**Staleness (Diego chose C):**
- A. Snapshot docs, updated by hand: simple but drifts.
- B. Pointers only, docs stay in each repo: accurate, but nothing lives in hippocamp.
- **C. Docs here, stamped with a commit, checked against `git log`: chosen.**

**Layout:**
- Mirror code everywhere: precise, but about 25 near-identical files for remy_api.
- Group by concern everywhere: fewer files, coarser staleness.
- **Mix: chosen as my recommendation.** remy_ai mirrors the code (graphs, nodes, helpers, utils). remy_api is grouped by area. Diego did not object when the MCP discussion followed.

## Layout

```text
AGENTS.md
projects/
├── connection.md                    # how the two projects talk: assistant ID, thread metadata, Order.thread_id, planned tools
├── remy_ai/
│   ├── project_structure.md         # index: stack, tree, which doc covers what, commands
│   ├── backlog.md                   # AI-n items (no code stamp; not derived from code)
│   ├── graphs/   main_graph.md, business_inquiry_graph.md
│   ├── nodes/    one per node (add_message, categorizer, respond, rag_answer)
│   ├── helpers/  message_history.md, url_querystring.md
│   └── utils/    rag_utils.md
└── remy_api/
    ├── project_structure.md
    ├── backlog.md                   # API-n items; B-1 and B-2 migrate here
    ├── telegram-and-agent.md        # webhook, lifespan, agent_client
    ├── config-and-db.md
    ├── routes-common.md             # _common.py helpers and endpoint shape
    ├── businesses.md, menus-and-dishes.md, customers.md, orders.md, conversations.md
    └── erd.md                       # moved from docs/remy_api-erd.md
rules/
├── README.md                        # what a rule is, how to add one
├── _template.md
└── R-<n>-<slug>.md                  # none yet
scripts/check_docs.py
docs/                                # backlog.md (cross-project + BRAIN-n), plans, specs stay here
```

## Doc format

Every file under `projects/` starts with front matter:

```yaml
---
project: remy_ai
covers: [src/nodes/rag_answer_node.py]
commit: 9f1eae5          # commit of the project's origin/main the doc was verified against
taken: 2026-11-24
---
```

Body: what it is for, how it behaves, how it connects to other pieces, gotchas. Prefer the why and the conventions over what a quick look at the file would tell.

## Rule format

```yaml
---
id: R-1
title: Delivery orders need an address
status: draft          # draft | agreed | implemented
decided: 2026-11-24    # date Diego agreed, empty while draft
applies_to: [remy_api, remy_ai]
implemented_in:
  remy_api: { paths: [src/api/routes/orders.py], commit: f6f3b6b }
  remy_ai:  { paths: [], commit: }     # empty paths = not implemented yet
---
```

Body: the rule in plain words, why it exists, example customer wording in Spanish where useful. A gap is an `agreed` rule whose `applies_to` project has empty `paths`.

## Staleness script

`scripts/check_docs.py`, a single stdlib-only file run with `uv run scripts/check_docs.py`. It needs no `pyproject.toml` yet, since the MCP piece will add one and reuse the logic.

- Reads the front matter of every doc and rule.
- Finds each project's repo from defaults in the script (the Orca worktree paths), overridable with `REMY_AI_REPO` and `REMY_API_REPO`. It does not parse `AGENTS.md`.
- Does not run `git fetch`. It compares against the local `origin/main` and prints a hint to fetch if that ref is older than a day.
- For each doc runs `git diff --stat <commit>..origin/main -- <covers>` and reports `fresh` or `stale (n files changed)`.
- Exits non-zero if anything is stale. Prints a clear message when a repo path is missing, instead of crashing.

## New `AGENTS.md` freshness protocol

At the start of a task in either project, run the script, say which docs are stale, and re-read the code for those before relying on them. After changing code, update the doc and its stamp in the same session.

## Decisions I made (Diego can override)

- Top-level folders are `projects/` and `rules/`; `docs/` keeps plans, backlog and specs.
- Rule ids are `R-<n>`, matching the backlog's `B-<n>` style.
- Stamps point at each repo's `origin/main`, not a feature branch.
- The script is stdlib-only with no `pyproject.toml` until the MCP piece.
- The ERD moves to `projects/remy_api/erd.md` and gains front matter.
- `connection.md` is the one doc that covers both projects.
- Backlog files have no `commit` stamp, so the staleness script skips them. Plans stay in `docs/<topic>/` because one plan can span both projects.
- The remaining items in `docs/backlog.md` are re-homed by scope: single-project items move to that project's backlog, the rest stay.

## Left to the builder

- Exact doc granularity inside `utils/` and `helpers/` if a file turns out too thin to deserve its own doc.
- The wording of each doc, within the format above.
- How the script finds repo paths, as long as it can be overridden.

## Done when

- `uv run scripts/check_docs.py` reports every doc fresh against current `origin/main` of both repos.
- A cold reader can use `AGENTS.md`, then `project_structure.md`, to find the doc for any module.
- `rules/` has a template and a README, and no invented rules.
- Each project has a backlog, `docs/backlog.md` links to them, and no old `B-n` id is left dangling in `AGENTS.md` or `docs/webhook-secret/`.
- The old facts in `AGENTS.md` are all either moved into a doc or deliberately dropped.

## Notes for later pieces

- **Piece 2 (MCP server), overlap check:** when a project agent proposes a solution, the server should return three sources for the sibling project, and Claude judges the fit. *Built*: project docs plus a live code search. *Decided*: rules whose `implemented_in` points at code. *Planned*: the sibling's backlog. The backlog alone is not enough, since it can be out of date.
