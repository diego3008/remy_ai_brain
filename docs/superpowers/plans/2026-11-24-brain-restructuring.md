# Brain Restructuring (piece 1) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split the 358-line `AGENTS.md` into per-project, commit-stamped docs, a `rules/` folder and per-project backlogs, with a script that reports which docs are stale.

**Architecture:** Markdown docs under `projects/` and `rules/`, each starting with front matter (`covers`, `commit`, `taken`). A single-file, stdlib-only Python script reads that front matter and runs `git diff --stat <commit>..origin/main -- <covers>` in the right repo. `AGENTS.md` shrinks to routing plus working method.

**Tech Stack:** Python 3.14 stdlib, `git`, pytest (run with `uv run --with pytest`), Markdown.

**Spec:** `docs/superpowers/specs/2026-11-24-brain-restructuring-design.md`

## Global Constraints

- Docs and code comments in English; customer-facing text quoted in Spanish where relevant.
- Stamps use each repo's `origin/main`: remy_ai `9f1eae5`, remy_api `f6f3b6b` (as of 2026-11-24; re-check with `git rev-parse --short origin/main` before stamping). `taken: 2026-11-24`.
- Repo defaults: remy_ai `~/orca/workspaces/remy_ai/featherduster`, remy_api `~/orca/workspaces/remy_api/silverside`; overridable with `REMY_AI_REPO` and `REMY_API_REPO`.
- Doc facts come from reading the code at the stamped commit (`git show <sha>:<path>`), not from the old `AGENTS.md` alone.
- No MCP server, no `.mcp.json`, no `pyproject.toml`, no code changes in remy_ai or remy_api, no invented business rules.
- Backlog ids: `API-n`, `AI-n`, `BRAIN-n`. Old `B-1` becomes `API-1`, `B-2` becomes `API-2`.
- Never commit `.env`, `.chroma/`, `.langgraph_api/`. Never handle real secrets.
- Commit steps are proposals: per `AGENTS.md`, run them only when Diego asks. Work stays on branch `brain-restructuring`.

## Review Focus

- A `covers` path that never existed at the stamped commit (a typo) must not report `fresh`; it reports `bad-covers`.
- A stamped commit that is unknown to the repo (force-push, shallow clone) reports `unknown-commit` and a non-zero exit, with no traceback.
- A missing repo path prints which environment variable to set and does not crash.
- A doc with malformed front matter (no closing `---`) is reported by file name and counted as an error, not a crash.
- `origin/main` older than a day prints a "run git fetch" hint, so a stale-looking result isn't trusted blindly.

---

### Task 1: Front matter parser

**Files:**
- Create: `scripts/check_docs.py`, `tests/conftest.py` (puts `scripts/` on `sys.path`), `tests/test_front_matter.py`

**Interfaces:**
- Produces: `parse_front_matter(text: str) -> dict[str, object]`. Returns `{}` when the text has no front matter. Raises `FrontMatterError(ValueError)` when the opening `---` has no closing `---`.
  Supported shapes only: `key: scalar` (string), `key: [a, b]` (list of strings, `[]` allowed), and a `key:` line followed by indented `sub: { paths: [a], commit: abc }` lines (dict of dicts; inline-mapping values are strings or lists). Anything else raises `FrontMatterError`. Trailing `# comments` are stripped.

- [ ] **Step 1: Write failing tests in `tests/test_front_matter.py`:** `test_scalars_and_list` (`commit: 9f1eae5`, `covers: [src/a.py, src/b.py]` parse to a string and a two-item list), `test_empty_list`, `test_nested_inline_mapping` (the `implemented_in` block from the spec's rule format yields `{"remy_api": {"paths": [...], "commit": "f6f3b6b"}, "remy_ai": {"paths": [], "commit": ""}}`), `test_comment_stripped`, `test_no_front_matter_returns_empty`, `test_unclosed_front_matter_raises`.
- [ ] **Step 2: Run** `uv run --with pytest python -m pytest tests/test_front_matter.py -v`. Expected: FAIL (module or function missing).
- [ ] **Step 3: Implement `parse_front_matter` and `FrontMatterError` in `scripts/check_docs.py`.** Line-based parser; no YAML dependency.
- [ ] **Step 4: Run the same command.** Expected: 6 passed.
- [ ] **Step 5: Commit** `scripts/check_docs.py tests/` as "Add front matter parser for doc stamps".

### Task 2: Stamp check against git

**Files:**
- Modify: `scripts/check_docs.py`
- Test: `tests/test_check_stamp.py` (builds throwaway git repos in `tmp_path`; uses a local `origin/main` ref created with `git update-ref refs/remotes/origin/main HEAD`)

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `check_stamp(repo: Path, commit: str, covers: list[str], ref: str = "origin/main") -> StampResult`. `StampResult` is a frozen dataclass `(status: str, changed: int, detail: str)` where `status` is one of `fresh`, `stale`, `unknown-commit`, `bad-covers`, `missing-repo`. `changed` is the number of files that differ between `commit` and `ref` under `covers`.
  Rules: repo path absent or not a git repo gives `missing-repo`; `git cat-file -e <commit>^{commit}` fails gives `unknown-commit`; any `covers` path with no entry in `git ls-tree -r <commit> --name-only -- <path>` gives `bad-covers` (detail names the path); otherwise `stale` if `git diff --name-only <commit>..<ref> -- <covers>` is non-empty, else `fresh`.

- [ ] **Step 1: Write failing tests:** `test_fresh_when_nothing_changed`, `test_stale_counts_changed_files` (commit a change to a covered file, expect `stale` with `changed == 1`), `test_change_outside_covers_stays_fresh`, `test_unknown_commit`, `test_bad_covers_path_never_existed`, `test_missing_repo`, `test_deleted_covered_file_is_stale`.
- [ ] **Step 2: Run** `uv run --with pytest python -m pytest tests/test_check_stamp.py -v`. Expected: FAIL.
- [ ] **Step 3: Implement `StampResult` and `check_stamp`** with `subprocess.run(["git", "-C", str(repo), ...])`, `check=False`, and no shell.
- [ ] **Step 4: Run** the same command. Expected: 7 passed.
- [ ] **Step 5: Commit** as "Add git stamp check".

### Task 3: CLI over `projects/` and `rules/`

**Files:**
- Modify: `scripts/check_docs.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: `parse_front_matter`, `FrontMatterError`, `check_stamp`, `StampResult`.
- Produces: `main(argv: list[str] | None = None, root: Path | None = None) -> int` and an `if __name__ == "__main__": raise SystemExit(main())` guard. `root` defaults to the repo root (parent of `scripts/`).
  Behavior: walks `projects/**/*.md` and `rules/R-*.md`.
  - A file with `project` and `commit` is checked with `check_stamp`; the repo comes from `REMY_AI_REPO` or `REMY_API_REPO`, falling back to the Global Constraints defaults.
  - A rule file (`rules/R-*.md`) is checked once per `implemented_in` entry whose `paths` is non-empty, using that entry's `commit` and the repo of its key. A rule with no such entry prints `skipped (no stamp): <path>`.
  - Any other file with no `commit` (backlogs, `connection.md`, `_template.md`, READMEs) prints `skipped (no stamp): <path>`.
  - Output is one line per file: `fresh|stale (n files)|unknown-commit|bad-covers|missing-repo|error: <path>`; the last line is a summary count.
  - Exit code 0 only when every checked doc is `fresh`. A `FrontMatterError` prints `error: <path>: <message>` and counts as a failure.
  - `missing-repo` also prints which environment variable to set.
  - When `<ref>` is older than 24 hours, prints once `hint: run git fetch in <repo>`.

- [ ] **Step 1: Write failing tests** using a `tmp_path` root with a throwaway git repo set through the environment variables: `test_all_fresh_exit_0`, `test_stale_doc_exit_1_and_names_file`, `test_doc_without_commit_is_skipped`, `test_malformed_front_matter_reports_file_and_exit_1`, `test_missing_repo_names_env_var`, `test_rule_with_empty_paths_not_checked`, `test_rule_with_implemented_paths_goes_stale`, `test_fetch_hint_when_ref_older_than_a_day` (back-date the commit with `GIT_COMMITTER_DATE`).
- [ ] **Step 2: Run** `uv run --with pytest python -m pytest tests -v`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement `main`** (plus any small helpers) in `scripts/check_docs.py`.
- [ ] **Step 4: Run** the same command. Expected: all tests from Tasks 1 to 3 pass.
- [ ] **Step 5: Commit** as "Add check_docs CLI".

### Task 4: `rules/` folder

**Files:**
- Create: `rules/README.md`, `rules/_template.md`
- Test: `tests/test_rules_template.py`

**Interfaces:**
- Consumes: `parse_front_matter`.
- Produces: the rule format from the spec. `_template.md` front matter has `id: R-0`, `title`, `status: draft`, `decided:` (empty), `applies_to: [remy_api, remy_ai]`, and an `implemented_in` block with `remy_api` and `remy_ai` entries, each with `paths: []` and an empty `commit`. It has no `project` or `commit` key at the top level, so the script skips it.

- [ ] **Step 1: Write failing test `test_template_parses_to_spec_shape`** (asserts the keys above and `implemented_in["remy_ai"]["paths"] == []`) and `test_readme_documents_statuses` (README text contains `draft`, `agreed`, `implemented`).
- [ ] **Step 2: Run** `uv run --with pytest python -m pytest tests/test_rules_template.py -v`. Expected: FAIL.
- [ ] **Step 3: Write both files.** README covers: what a rule is, who decides (Diego), the three statuses, how a gap is defined (an `agreed` rule whose `applies_to` project has empty `paths`), and the file name pattern `R-<n>-<slug>.md`. Add no real rules.
- [ ] **Step 4: Run** `uv run --with pytest python -m pytest tests -v` and `uv run scripts/check_docs.py`. Expected: all pass; the script prints the template as skipped.
- [ ] **Step 5: Commit** as "Add rules folder with template".

### Task 5: remy_ai docs and backlog

**Files:**
- Create under `projects/remy_ai/`: `project_structure.md`, `backlog.md`, `graphs/main_graph.md`, `graphs/business_inquiry_graph.md`, `nodes/add_message_node.md`, `nodes/message_categorizer.md`, `nodes/respond_node.md`, `nodes/rag_answer_node.md`, `helpers/message_history.md`, `helpers/url_querystring.md`, `utils/rag_utils.md`

**Interfaces:**
- Consumes: the doc format from the spec (front matter `project: remy_ai`, `covers`, `commit: 9f1eae5`, `taken: 2026-11-24`).
- Produces: one doc per source module. `project_structure.md` covers `[langgraph.json, pyproject.toml, src/state.py, src/prompts.py, src/structured_outputs.py]` and indexes every other doc in a table (module, doc path). The graph docs also cover `src/state.py` where relevant, and `nodes/__init__.py` and `helpers/__init__.py` belong to the registry paragraph in `project_structure.md`. Each doc says what the module is for, how it behaves, how it connects, and gotchas. `backlog.md` has no stamp and starts with `AI-1`: the remy_ai gaps from the old `AGENTS.md` (the `respond_node` ignoring its prompt, hard-coded model name, Chroma re-creation per call, no remy_api tools), each as a `todo` item with observable slices, in the format of `docs/backlog.md`.

- [ ] **Step 1: Re-check the stamp:** `git -C ~/orca/workspaces/remy_ai/featherduster rev-parse --short origin/main` equals `9f1eae5`; otherwise use the new value everywhere in this task.
- [ ] **Step 2: Read each module** with `git show 9f1eae5:<path>` and write its doc, with `covers` set to exactly the paths it describes.
- [ ] **Step 3: Write `project_structure.md` and `backlog.md`.**
- [ ] **Step 4: Verify.** `uv run scripts/check_docs.py` shows every remy_ai doc `fresh` and exits 0 for them. Then run
  `git -C ~/orca/workspaces/remy_ai/featherduster ls-tree -r 9f1eae5 --name-only -- src | grep -v __init__ | while read f; do grep -rqF "$f" projects/remy_ai || echo "UNCOVERED $f"; done`
  Expected: no `UNCOVERED` lines.
- [ ] **Step 5: Commit** as "Document remy_ai structure and backlog".

### Task 6: remy_api docs, ERD move and backlog

**Files:**
- Create under `projects/remy_api/`: `project_structure.md`, `backlog.md`, `telegram-and-agent.md`, `config-and-db.md`, `routes-common.md`, `businesses.md`, `menus-and-dishes.md`, `customers.md`, `orders.md`, `conversations.md`
- Move: `docs/remy_api-erd.md` to `projects/remy_api/erd.md` with `git mv`, then add front matter covering `src/models/`.

**Interfaces:**
- Consumes: the doc format; stamp `commit: f6f3b6b`, `project: remy_api`.
- Produces: area docs as laid out in the spec, covering these paths:
  - `telegram-and-agent.md`: `main.py`, `src/api/telegram.py`, `src/api/agent_client.py`, `src/models/incoming_message.py`.
  - `config-and-db.md`: `src/config.py`, `src/db.py`, `alembic/env.py`, `alembic.ini`.
  - `routes-common.md`: `src/api/routes/_common.py`, `src/api/routes/__init__.py`, `src/schemas/base.py`.
  - Resource docs: each route, model and schema file of that resource. `menus-and-dishes.md` covers both.
  - `backlog.md` migrates `B-1` to `API-1` and `B-2` to `API-2`, slice ids included (`B-1.1` to `API-1.1`, and so on), contents otherwise unchanged. It also carries the remy_api gaps from the old `AGENTS.md` as `todo` items from `API-3`.
  - `docs/backlog.md` loses those two blocks in Task 7.

- [ ] **Step 1: Re-check the stamp** against `git -C ~/orca/workspaces/remy_api/silverside rev-parse --short origin/main`.
- [ ] **Step 2: Move the ERD** and add its front matter, then update its header snapshot line to use the stamp.
- [ ] **Step 3: Read and write each doc** from `git show f6f3b6b:<path>`.
- [ ] **Step 4: Write `project_structure.md` and `backlog.md`.**
- [ ] **Step 5: Verify.** `uv run scripts/check_docs.py` shows every remy_api doc `fresh`. The coverage check from Task 5 Step 4, run against `remy_api` (`src` plus `main.py`, excluding `__init__.py` files that `routes-common.md` or `project_structure.md` mention by name), prints no `UNCOVERED` lines.
- [ ] **Step 6: Commit** as "Document remy_api structure, move ERD, migrate backlog ids".

### Task 7: `connection.md`, hippocamp backlog and the new `AGENTS.md`

**Files:**
- Create: `projects/connection.md`
- Modify: `docs/backlog.md`, `AGENTS.md`
- Modify (if they contain the old ids): `docs/webhook-secret/plan.md`, `docs/webhook-secret/test-plan.md`

**Interfaces:**
- Consumes: Tasks 5 and 6 doc paths and backlog ids.
- Produces:
  - `connection.md` has **no** `commit` key, so the script skips it (a deliberate call). It holds the diagram, the LangGraph-SDK-only link, one thread per Telegram chat, the assistant ID sync (`main_graph`), `Order.thread_id`, and the planned remy_api tools. Under a line `Check manually when either side changes: src/api/agent_client.py (remy_api), langgraph.json (remy_ai)`.
  - `docs/backlog.md` becomes the hippocamp backlog. It has links to the two project backlogs, drops the `B-1` and `B-2` blocks (now `API-1` and `API-2`), and gets `BRAIN-1` (this restructuring, `doing`, one slice per task of this plan) plus `BRAIN-2` for the MCP server (`todo`, with a pointer to the spec's later pieces).
  - `AGENTS.md` is rewritten to about 80 lines: role, "how to help", project table (with the doc folders), the one-paragraph architecture, the working method (backlog and vertical slices, updated for per-project backlogs and the new id scheme), the freshness protocol (run `uv run scripts/check_docs.py` at the start of a task, name stale docs, re-read their code, update doc and stamp after changes), the rules folder, and "How to act on tasks". The structure trees, tech tables and per-module details are gone, each already living in a doc. The known-gaps list becomes pointers to `AI-n` and `API-n` items, and keeps the `remyai_webapp` line.
  - Every `B-1`/`B-2` reference outside `docs/superpowers/` is gone.

- [ ] **Step 1: Write `connection.md`** from the old `AGENTS.md` section "How the two projects connect".
- [ ] **Step 2: Rewrite `docs/backlog.md`.**
- [ ] **Step 3: Rewrite `AGENTS.md`.** Before deleting a fact, confirm it exists in a `projects/` doc (spec: "moved into a doc or deliberately dropped"). List any deliberate drop in the commit message body.
- [ ] **Step 4: Update the old-id references:** `grep -rnE "\bB-[0-9]" AGENTS.md docs projects --include='*.md' | grep -v docs/superpowers` must print nothing.
- [ ] **Step 5: Verify the whole piece.** `uv run --with pytest python -m pytest tests -v` is green, `uv run scripts/check_docs.py` exits 0, and `wc -l AGENTS.md` is at most about 100.
- [ ] **Step 6: Commit** as "Slim AGENTS.md, add connection doc and BRAIN backlog".

---

## Self-review notes

- Spec coverage: layout (Tasks 4 to 7), doc and rule format (Tasks 1, 4, 5, 6), staleness script and its freshness rules (Tasks 1 to 3), slim `AGENTS.md` and freshness protocol (Task 7), per-project backlogs and id migration (Tasks 5 to 7), ERD move (Task 6), "done when" checks (each task's verify step plus Task 7 Step 5).
- Calls beyond the spec: rules are checked per `implemented_in` entry; `connection.md` is manual (unstamped); `bad-covers` status added; `BRAIN-1` and `BRAIN-2` seeded in the hippocamp backlog.
