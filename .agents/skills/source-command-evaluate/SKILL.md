---
name: "source-command-evaluate"
description: "Evaluate mode — line up evidence for and against each thesis criterion for one or more companies, and render the matrix."
---

# source-command-evaluate

Use this skill when the user asks to run the migrated source command `evaluate`.

## Command Template

Talk to the person in `language.conversation`. Briefs to subagents in `language.briefs`.
Evaluate works on its own — companies the person already knows need no discover run.

## 1. Thesis
```
python3 system/scripts/thesis.py show
```
Repeat any `!!` / `NOT DECIDED` line in one line and offer `/thesis`. **If the thesis has no
criteria, stop and say so** — the matrix would have no columns. Offer `/thesis`.

## 2. Open the run
- Named companies: `python3 system/scripts/evaluate.py new --company "A" --company "B | Series A" [--thesis <name>]`
  (`| <round>` records the round the person says it is raising; with a multi-stage thesis that
  decides which stage's criteria apply. Without it the screener finds the round first.)
- From a discover run: `python3 system/scripts/discover.py send <discover-run> <slug> ... [--thesis <name>]`

```
python3 system/scripts/evaluate.py paths <run>
```
Every run has a **basis** (`run.json` → `basis`, also in the app's prompt):

- `public` — **research only, no contact yet.** Public sources; `input/` stays empty. This is
  the normal path. **Never ask for material.**
- `materials` — **after a first contact.** The person put the company's deck and/or their notes
  from the call in `<run>/input/` (the app does this and writes `INVENTORY.md`; by hand:
  `evaluate.py new --basis materials --company "..."`, drop the files, then
  `python3 system/scripts/ingest.py <run>`). One company per run. The material is a set of
  **claims to test**, not a source of truth: the screener follows its after-contact steps, and
  the meeting questions become questions for the **next** meeting.

## 3. Screen — one screener per company, in parallel
Launch a **screener** subagent per company with: the company record, the thesis name and
criteria (including the person's `evidence_for` / `evidence_against` wording, `check in`, and
each stage's hint), the hard filters, the `input/INVENTORY.md` if any, and its output path
`<run>/work/<slug>.json`. If the thesis has stages, the screener settles the company's round
first and screens only that stage's criteria (`thesis.py stage`).
A record with `identity` names the company the person confirmed before the run (website,
country, sources): research that company, never a namesake. If the evidence points to a different
company, record a gap that says so instead of switching. A record with `market` carries the
market definition the person confirmed: market size and competitors are searched for that
definition. `run.json` → `deal` (round, valuation) is the person's context; pass it on, never
assess it. On a `materials` run the screener also fills the diligence areas `REG`, `CAP`, `LEG`.

## 4. Verify — independently
Launch **research-verifier** over all `<run>/work/*.json`, output `<run>/work/verification.json`.
It did not gather the evidence and takes nobody's word.

## 5. Integrate
Launch **integrator** to merge screener files and verifier findings into `evidence.json`
(and empty profile fields into `companies.json`). It keeps refs, marks BLOCKERs, records
conflicts with what each side measures, and leaves every `decider` null.

**Reading language.** If `language.ui` in `config.json` differs from `language.artifacts`, after
`close` write the reading translation: `python3 system/scripts/translate.py todo <run>`, fill
every value in the todo file faithfully (same claims, hedges, numbers and dates; names, URLs and
refs unchanged; nothing softened, summarised or added), then `translate.py merge <run>` and run
`close` once more so the pages carry it. The record stays in `language.artifacts`.

## 5b. One second pass on thin cells
```
python3 system/scripts/evaluate.py thin <run>
```
It lists the cells whose evidence is thin — empty, only the company's word, one source, or a
claim the verifier blocked — in `<run>/work/recheck.json`. If it lists any, launch the screener
once more per company in **recheck** mode on just those cells, the verifier over the new items
only, and the integrator to merge them in. **One pass, not a loop:** whatever is still thin
after it stays thin and shows as such on the page. Never pad a cell to get it off the list.

## 6. Close and render
```
python3 system/scripts/evaluate.py check <run>
python3 system/scripts/evaluate.py close <run>
```
`close` refuses on validation errors (missing source, bad grade, duplicate ref, a verdict-shaped
key, a non-null decider). Fix the JSON — never the validator, never by deleting evidence.

## 7. Lenses — optional, only if the person wants them
Ask once whether they want lenses on this run. If yes, launch **persona-skeptic** (the devil's
advocate — not a person), **persona-graham**, **persona-gurley** and **persona-horowitz** in
parallel over the run (each reads
`evidence.json`, the thesis and `companies.json`, and writes `<run>/work/persona-<id>.json`),
then:
```
python3 system/scripts/evaluate.py personas <run>
```
It refuses a lens that cites evidence not in the cell. The lenses show up folded under each
cell's evidence, labelled as AI-simulated — never in `evidence.json`, never as the call.

## Update — new material after the run
`/evaluate update <run>` after the person added material (the app does this; by hand:
`python3 system/scripts/evaluate.py add <run> <files> [--notes notes.md]`). The run is now an
after-contact run, and `run.json` → `updates` names the new files. Launch the screener in
**update** mode for those files only, the verifier over the new items, the integrator to merge
them into the existing `evidence.json` (never removing or renumbering), then the reading
translation if one is kept and `close`. The page marks the cells the material changed and the
calls the person made before it arrived; the calls themselves stay as they are.

## Memo — facts for the investment memo, after the person's calls
`/evaluate memo <run> <company>` (the app's *Research for the memo* button). Launch the screener in
**memo** mode for that company only (it reads the existing `evidence.json` and fills the memo areas
`MPROB MPROD MMKT MBIZ MTEAM MCOMP MRND MEXIT`), the verifier over the new items only, the
integrator to merge `<slug>-memo.json` into the existing `evidence.json` (never removing or
renumbering), then the reading translation if one is kept and `close`. The calls are not touched;
the app rewrites the memo prose from the calls and the new facts when the job ends.

## 8. Hand over
- Give the person `<run>/matrix.html`, where they judge; `<run>/report.html` fills in as they
  make calls (publish as Artifacts when they want links). The matrix's *Read first* block
  carries the conflicts, verifier BLOCKERs, human-only gaps and unmet filters — you do not need
  to restate them, and you must not add an overall view. The report holds their calls, and the
  next step per company (look deeper / hold / pass) and thesis line they set themselves. Both pages
  list **questions for the meeting** per company, built from gaps, conflicts, verifier flags
  and empty cells — point the person to them; do not add your own or rank them.
- Tell them how calls work: click a cell, choose fit / unsure / no-fit (or leave it blank),
  note why — on either page; they share saved calls in the same browser. Then **Export my
  calls** and run `python3 system/scripts/evaluate.py decide <run> --import <file>` (or ask you
  to — it will ask their permission). That stores calls, next steps and the change history with
  the run and re-renders both pages.
- If they ask "so is it good?", answer with where the evidence is thick, thin or disputed —
  never with a call.
