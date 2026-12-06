# Business rules

A rule is a decision about how the restaurant works that the code must respect, for example
"a delivery order needs an address". This folder is the single home for them. remy_ai and
remy_api both read from here, so a rule is never written down twice.

**Diego decides the rules.** A rule is only written when he has made the decision, usually in the
conversation where it came up. Nothing here is invented ahead of time.

## Adding a rule

1. Copy `_template.md` to `R-<n>-<slug>.md`, for example `R-1-delivery-address.md`. Use the next free number.
2. Fill in the front matter and the four sections.
3. Set `status` as described below.

## Statuses

| Status | Meaning |
|---|---|
| `draft` | Being discussed. Not binding. `decided` stays empty. |
| `agreed` | Diego decided it. The code should follow it, whether or not it does yet. Set `decided` to the date. |
| `implemented` | Every project in `applies_to` enforces it, and `implemented_in` says where. |

## Where it is implemented

`implemented_in` has one entry per project, with the `paths` that enforce the rule and the `commit`
of that project's `origin/main` the paths were checked at.

- Empty `paths` means the project does not implement the rule yet.
- A **gap** is an `agreed` rule whose `applies_to` project has empty `paths`. That is the list of work still owed.
- `uv run scripts/check_docs.py` checks every entry that has paths, and reports it as stale when those
  files changed after the stamped commit. A stale entry means: re-read the code, then update the rule and its commit.

`_template.md` has no top-level `project` or `commit`, so the script skips it, along with this README.
