---
name: "source-command-followup"
description: "Look back at companies seen here — evaluated ones and discover cuts — and record what actually happened."
---

# source-command-followup

Use this skill when the user asks to run the migrated source command `followup`.

## Command Template

Talk to the person in `language.conversation`. **This is not a scoreboard.**

## 1. What is due
```
python3 system/scripts/followup.py due $ARGUMENTS
```

## 2. Find what happened — facts only
For each company due, search for what actually happened since: a round, an acquisition, a
shutdown, a pivot, or no news. Every outcome needs a **date and a source**; "no news found" is
an outcome too.

## 3. Ask — do not conclude
Put each outcome **next to the original reason** (the person's call and note, or the cut's
filter and reason) and ask whether it teaches them anything. **You do not write the lesson,
you do not say which criterion was misread, and you never grade the original call.** "We said
no-fit and they raised" is not automatically a miss — price, stage, ownership and fund fit are
legitimate reasons. Blank is a valid answer.

## 4. Record
```
python3 system/scripts/followup.py record <slug> --run <run> --outcome raised|acquired|shut-down|pivoted|no-news|other \
    --what "<what happened>" --date <YYYY-MM> --source <url> [--round "Series A"] [--lesson "<their words, verbatim>"]
python3 system/scripts/followup.py table
```
When a company raised, pass `--round`: `record` then says which stage of the thesis its next
deal falls in and prints the evaluate command for a fresh look. A new round is a new deal —
offer it; do not run it unasked. `record` asks the person's permission each time — it stores their look-back. The table is
counts only; there is deliberately no hit rate. If a lesson suggests changing the thesis, offer
`/thesis` — do not edit it.
