---
name: "source-command-discover"
description: "Discover mode — find which companies are doing what in an industry × geography, and render the landscape."
---

# source-command-discover

Use this skill when the user asks to run the migrated source command `discover`.

## Command Template

Talk to the person in `language.conversation`. Briefs to the sourcer in `language.briefs`.

## 1. Thesis and scope (always first)
```
python3 system/scripts/thesis.py show
python3 system/scripts/sourcing.py menu
```
- Repeat any `!!` / `NOT DECIDED` line from the thesis in **one line**, offer `/thesis`, and
  continue. Never block on it.
- Ask: **which industries and which regions should this run cover?** Industries are chosen
  fresh every run — the last run is shown for reference, not as a default. If `$ARGUMENTS`
  names a scope, treat it as a proposal and confirm once.
- In Southeast Asia, pick a country. "SEA" as one unit returns six Singapore holdcos.
- Sweep all six lanes (the default). Use `--depth quick` (three lanes) only when the person asks for a faster run. A problem statement ("hospital records
  in Indonesia are still on paper") may stand in for, or sit beside, an industry label.
- Hunt coordinates are **off** unless the person switches them on for this run: by default
  nothing narrows the sweep.

## 2. Open the run
```
python3 system/scripts/discover.py new --industry "<industries>" --geo "<regions>" [--problem "..."] [--thesis <name>]
python3 system/scripts/discover.py paths <run>
```
`new` prints the run's lanes. Tell the person in one line which lanes you are about to sweep.

## 3. Sweep — one sourcer per lane, in parallel, blind to each other
For each lane, get its brief and launch a **deal-sourcer** with it:
```
python3 system/scripts/sourcing.py lane <run> <lane>
```
Give each sourcer: the run id, **its lane brief only**, the thesis's hard filters (which are
ON, which are NOT DECIDED, the stage `allowed` and `flag` lists), and its output path
`<run>/work/lane-<lane>.json`. **Do not pass one lane's finds to another**, and do not hand them
the regional playbook's character or "key signals" — the lanes exist so that no single frame
decides what gets found. Then merge in code:
```
python3 system/scripts/discover.py merge <run>
```
It joins the lanes into `companies.json` and `coverage.json`, records which lanes found each
company, and counts the companies only one lane found.

Each company carries a `segment` from its sourcer (the space it works in, 2–4 words). The
landscape can group by it. Lanes name the same space differently, so after the merge write
`<run>/work/segments.json` — `{"<slug>": "<label>"}` for every company — using one shared set of
labels in `language.artifacts`, then run `merge` again. Label the space, never the quality: no
"promising", "leader", "crowded". Each company's own record decides its label; do not group to
make a story.

The sourcer cuts **only** on enabled hard filters or mechanical reasons. If it hands back a
cut for any other reason, put the company back on the landscape.

**Reading language.** If `language.ui` in `config.json` differs from `language.artifacts`, after
`close` write the reading translation: `python3 system/scripts/translate.py todo <run>`, fill
every value in the todo file faithfully (same claims, hedges, numbers and dates; names, URLs and
refs unchanged; nothing softened, summarised or added), then `translate.py merge <run>` and run
`close` once more so the pages carry it. The record stays in `language.artifacts`.

## 4. Close and render
```
python3 system/scripts/discover.py check <run>
python3 system/scripts/discover.py close <run>
```
`close` refuses on any validation error — fix the JSON, not the validator. It attaches the
human-only source checklist to coverage and renders `landscape.html`.

## 5. Hand over
- Give the person the page (`<run>/landscape.html`). In Claude, publish it as an Artifact when
  they want a link. The page leads with **coverage** — what was swept and what was not — and
  then the companies in the order found. Do not add a "top picks" line in chat either.
- Say in one or two lines: companies on the landscape, how many only one lane found, cuts by
  filter, lanes or channels that were partial or unreachable, and how many sources need a person.
- To evaluate some of them, they tick them on the page and either run the command it shows or
  tell you `/evaluate --from <run> <slugs>`.
