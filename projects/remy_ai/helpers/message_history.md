---
project: remy_ai
covers: [src/helpers/message_history.py]
commit: 9f1eae5
taken: 2026-11-24
---

# message_history

`build_recent_history(messages: list, summary: str | None = None) -> str` turns the end of a conversation into plain text for a prompt. Registered as `helpers["build_recent_history"]`.

## Behavior

- Takes the last 6 messages and drops every `SystemMessage`. Note that the slice happens first, so a system message inside the last 6 leaves you with fewer than 6 lines.
- Each remaining message becomes one line: `User: <content>` for a `HumanMessage`, `Agent: <content>` for anything else.
- With nothing left, it returns `"No previous messages."`.
- With a `summary`, it returns `"Conversation summary:\n<summary>\n\n<history>"`.

## Where it is used

Only by the categorizer, which passes `state.get("conversation_summary")` as the summary. That key is never set, so the summary branch is effectively unused today (see `nodes/message_categorizer.md`).

## Gotchas

- "Agent" is the label for every non-human message, including tool messages. There are none yet.
- The window of 6 is hard-coded.
- The latest user message is also in the window, and the categorizer prompt gets it a second time as "Latest message to categorize".
