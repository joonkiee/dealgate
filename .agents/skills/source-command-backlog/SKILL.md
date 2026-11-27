---
name: "source-command-backlog"
description: "Append a system-improvement idea to the backlog (never applied mid-run)."
---

# source-command-backlog

Use this skill when the user asks to run the migrated source command `backlog`.

## Command Template

Improvement feedback is separate from running the tool. It is NOT applied during a run — it
queues for maintenance time between runs.

Append `$ARGUMENTS` as a new unchecked item under the "## New items" heading in the
project-root `backlog.md`, prefixed with today's date. Confirm in `language.conversation`
that it is queued, not applied. If `$ARGUMENTS` is empty, show the current backlog instead.
