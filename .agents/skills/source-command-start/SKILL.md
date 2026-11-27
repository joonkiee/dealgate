---
name: "source-command-start"
description: "Entry point — discover companies, evaluate companies you already know, or pick up a run."
---

# source-command-start

Use this skill when the user asks to run the migrated source command `start`.

## Command Template

Talk to the person in `language.conversation`.

## 1. Is the tool theirs yet?
```
python3 system/scripts/setup.py status
```
If anything is still a shipped default, say so in **one line** and offer `/init` (config) or
`/thesis` (thesis). Then carry on — never block on it.

## 2. What do they want to do?
If `$ARGUMENTS` names companies, that is evaluate: go to `/evaluate $ARGUMENTS`.

Otherwise ask, once:
- **Discover** — "who is doing what in <industry> × <region>?" → `/discover`
- **Evaluate** — "I have companies in mind; line them up against my thesis" → `/evaluate`
- **Pick up** — an open run (`discover.py list`, `evaluate.py list`) → continue its step
- **Look back** — companies due a follow-up → `/followup`

Either mode stands alone. Discover does not have to lead to evaluate, and evaluate does not
need a discover run first.

## 3. Principle
You gather and organise. The person judges — what to look at, and every call. Do not open with
an opinion on any company, and do not suggest which mode "they should" use beyond what they
asked.
