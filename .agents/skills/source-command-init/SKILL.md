---
name: "source-command-init"
description: "Once — make this repository the person's own: who decides, which languages, and their thesis."
---

# source-command-init

Use this skill when the user asks to run the migrated source command `init`.

## Command Template

Walk the person through what decides how everything behaves. Talk in
`language.conversation` (if it is unset, use the language they write in). **Never decide on
their behalf.** Showing a value and having them say "keep it" is a decision; record it.

## 0. Where things stand
```
python3 system/scripts/setup.py status
```
Show it, briefly.

## 1. Who decides
Ask for the name to address them by and their role. Then:
```
python3 system/scripts/setup.py decider --name "<name>" --role "<role>"
```

## 2. Languages
Three separate settings, three readers:
- `conversation` — how you talk to them;
- `artifacts` — the company records and evidence claims they read on the pages;
- `briefs` — agent-to-agent notes (keep `en` unless they have a reason).

Source language is **not** a setting: sources are read as published.
```
python3 system/scripts/setup.py language --conversation <code> --artifacts <code> --briefs <code>
```
If they keep everything as is: `python3 system/scripts/setup.py keep`.

## 3. The thesis
Hand over to `/thesis` for the default thesis. The shipped `theses/default.json` holds **one
fund's hard filters and no criteria** — say that plainly. It is the part that is most
genuinely someone else's.

## 4. What this does not touch
`sourcing/sources.json` (the regional playbooks) is shared knowledge, not a preference. Edit it
when a source dies or moves, not during onboarding.

## 5. Hand off
One line on what is now theirs and what is still a shipped default, then offer `/start`.
