---
name: "source-command-status"
description: "Show configuration state, theses, and recent discover/evaluate runs."
---

# source-command-status

Use this skill when the user asks to run the migrated source command `status`.

## Command Template

Talk to the person in `language.conversation`.

Without an argument:
```
python3 system/scripts/setup.py status
python3 system/scripts/discover.py list
python3 system/scripts/evaluate.py list
python3 system/scripts/followup.py due
```
Summarise in a few lines: what is still a shipped default, the latest runs and whether each
is open or closed, and how many companies are due a look-back. Do not editorialise about any
company.

With a run id: `discover.py check <run>` or `evaluate.py check <run>` (whichever mode it is),
then say where its page is and what is left (open run → which step; closed run → the page,
and for evaluate how many cells have a call from the person — count them from `decider.json`,
never characterise them).
