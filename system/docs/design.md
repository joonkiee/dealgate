# dealgate — design rationale

Why the system is shaped the way it is. Usage lives in the [README](../../README.md); the rules
agents follow live in [prompts/RULES.md](../../prompts/RULES.md); the page spec in
[view-spec.md](view-spec.md). The v1 rationale (the memo pipeline) is kept in
[history/](history/).

## Goal

Help one person screen early-stage companies faster **without** handing their judgement to a
model. Two questions, two modes:

| | Discover | Evaluate |
|---|---|---|
| Question | Who is doing what in this scope? | How does this company line up against my thesis? |
| Input | industry × geography, thesis hard filters, hunt coordinates | company names (or a discover pick), thesis criteria |
| Output | `landscape.html` — coverage, then companies in the order found | `matrix.html` — evidence for / against per criterion, then the person's calls |
| Cuts? | only on enabled hard filters or mechanical reasons | never — filters are shown |

Either mode stands alone. Discover does not have to end in evaluate; evaluate does not need a
discover run.

## The organising principle — facts by agents, judgement by a person

The failure this system exists to prevent is **anchoring**: a model's conclusion arriving before
the person's, so the person's judgement lands on top of it. Three consequences:

1. **No verdict-shaped output exists anywhere.** Not a score, not a rank, not a fit label, not an
   "overall". Absent fields cannot anchor. `schema.py` refuses them by key name, whatever the value.
2. **The view is built against lean.** For and against at the same visual weight; shading by
   evidence *quantity*, never direction; no fit-ordered sort; empty cells shown as empty.
3. **The person's calls are physically separate.** `decider.json` is written only by importing
   the export from the page they used. The agent-facing pipeline cannot reach it: the validator
   refuses a non-null `decider` in `evidence.json`, the renderer refuses it again, and the hook
   refuses direct writes to `decider.json`.

## Why the memo pipeline was cut (v1 → v2)

v1 ran sourcing → hypothesis → four-axis research → verification → conclusions → draft →
roundtable → Word memo, with seven gated stages. Three observations drove the cut:

- **The memo end was the heaviest and least verified part.** Word/PPT builders, templates, a
  three-file conclusion stage and an advocacy phase — and the one shipped example was synthetic.
- **Agents are strongest at the first pass.** Finding companies in public sources and lining up
  evidence is where they save the most time; writing the argument for an investment is where they
  add the most risk.
- **The advocacy phase was the one place the neutrality rule had to be switched off.** Removing it
  makes the whole system neutral end to end, which is simpler to enforce.

The user also wanted the final product to be a desktop app with two separate entry points, which
favours a small engine with JSON contracts over a long stateful pipeline.

## The thesis is a fixed input, not a per-deal hypothesis

v1 asked for a hypothesis per deal, knowing nothing about the company. v2 moves the coordinates up
a level: the person writes **one thesis** (or a few), and every run is read against it.

- **Hard filters** are the bar that does not depend on quality (stage, LP-driven structural
  preconditions). They are tri-state — ON / off / NOT DECIDED — because an inherited bar nobody
  chose is worse than no bar: nobody knows to argue with it.
- **Criteria** are coordinates the person has defined in their own words: what counts for, what
  counts against. That wording is the screener's search brief, which keeps the search pointed at
  the person's question rather than the model's.
- The **coordinate check** survives from v1: B (edge) and C (moat) are different questions, A
  needs a date. Holes may be kept; they must be visible.

## Discover cuts only on rules the person set

In v1 the sourcer cut on a "technical edge" bar. That is a quality judgement made before the
person has seen the company — exactly the anchoring this system forbids. So in v2 a cut must name
an **enabled** hard filter or a mechanical reason (`out-of-scope`, `duplicate`, `not-a-company`,
`defunct`), and `schema.py` refuses anything else. The landscape gets longer; the person's
judgement stays theirs. Every cut is recorded, so `/followup` can reopen it later.

## Evaluate: screener → verifier → integrator

- **One screener per company**, not one per research axis. The unit of the output is
  company × criterion, and the coordinate's `probe` (product / market / team / deal) already tells
  the screener where to look. Four axis modules per company would multiply agents and merges for
  no gain at screening depth.
- **Self-review is not verification.** The screener catches what it already suspects; the
  verifier re-opens the sources without taking its word. Both stay.
- **The integrator reports discrepancies; it does not resolve them.** Two numbers for one
  quantity become a `conflict` with what each measures. A BLOCKER stays visible.
- **Refs (`B1-2`) are never renumbered**, so a claim can be traced from page to source to the
  verifier's note.

## Investor lenses — the one opt-in lean

The person asked to see how three investors might have read each cell. That is a lean, so it is
handled as a contained exception rather than a hole in the rule:

- **Opt-in and late.** Lenses run only when asked, after evidence is integrated, so they cannot
  shape what is gathered.
- **Separate and folded.** They live in `personas.json`, never in `evidence.json`, and the page
  shows them folded under the evidence. The matrix grid shows only that lenses exist, never
  which way they lean.
- **Bound to the cell's evidence.** `validate_personas` refuses any ref not already in the cell,
  so a lens can reweigh but cannot introduce facts.
- **Simulated, not quoted.** Characters inspired by public thinking ("P. Graham", "B. Gurly",
  "B. Horowitz"), labelled as AI-simulated, never speaking for the real people.

Whether the person opened the lenses before a call is **not** recorded — the person judged that
unimportant.

A fourth lens, the **devil's advocate** (`persona-skeptic`), is a role rather than a character:
the strongest honest case against each cell from its own evidence, and what would have to be
true for that case to fail. Working investors get more from a structured case against than from
a famous name; it is held to the same rules (folded, bound to the cell, never the call), and it
may lean `fit` when it cannot build a case — a skeptic that always says no is noise.

## Stages, questions and where evidence lives (v2.6)

Built from how investors would actually use the tool:

- **Stage decides the columns, per company.** A fund's stage focus is set once; a multi-stage
  fund sees seed and Series B deals under one thesis. So a thesis can hold several stage
  bundles, and `thesis.applicable()` decides — in one place, used by the validator, the page
  and the screener (`thesis.py stage`) — which criteria apply to each company from the round it
  is raising. A new round on `/followup` points at the next stage's criteria.
- **The page is for the minutes before a first call.** Gaps carry a neutral `ask`; the page
  turns gaps, conflicts, BLOCKERs and empty cells into a question list per company. A question
  says what is missing, never which answer would be good.
- **Thin early-stage cells are expected.** Each criterion says where its evidence usually lives
  (public / founder / both), so an empty founder-only cell reads as "ask in the meeting", not as
  a failed search.
- **Sides can be written after judging.** `from-calls` offers the person's own fit / no-fit notes
  as candidates for a side. They are the person's words, and adding one is still their act.

## Two evaluate pages: the matrix and the report

The matrix answers "what is the evidence?"; the report answers "where did I land, and what is
left?". An earlier third page (a decisions dashboard) sat between them and people could not tell
the three apart, so its parts moved into the report: the next step per company **chosen by the
person** (look deeper / hold / pass), their note and thesis line, open items, change history. The
report never adds calls up: five fits and one no-fit can still be a pass, and that has to be the
person's sentence, not the page's. The next step also gives `/followup` a clear thing to look
back on.

The matrix opens on one company at a time, one row per criterion, because a company × criterion
grid of 16 columns was hard to read; the grid remains as *Compare all*. Terms (thesis, hard
filter, grade, lens…) stay, with one-line explanations where they appear and a glossary at the
foot of each page.

## Enforcement lives in code, so it survives the desktop app

v1 enforced its gates with a Claude Code hook plus a state machine. A desktop app will not have the
hook, so v2 puts the rules that matter in the engine:

| Rule | Where it is enforced |
|---|---|
| No verdict keys | `schema.no_verdict_keys` on companies, coverage, evidence, thesis |
| `decider` null in evidence | `schema.validate_evidence` and again in `render.matrix_data` |
| Graded, sourced items; unique refs | `schema.validate_evidence` |
| Traction kinds distinct | `schema.validate_companies` |
| Cuts only on enabled filters | `schema.validate_coverage` |
| Page == JSON | pages generated only by `render.py`; test extracts the data block and compares |
| Person's acts need the person | off the agent allowlist; hook refuses direct writes |
| Lenses cite only the cell's evidence | `schema.validate_personas` |

The hook (`guard_hook.py`) remains as a second lock for agent sessions, and fails closed on
protected paths.

## Desktop-ready shape

- Every step is a CLI: JSON in, JSON out. A shell calls the same scripts.
- `DEALGATE_ROOT` re-anchors the person's data (theses, runs, follow-ups, config) anywhere — the
  shipped example and the tests use it; a desktop app would point it at its data folder.
- Pages are self-contained: CSS and JS from `system/view/` are inlined, data is injected as JSON.
  Persistence in the page is one object (`store`) so a shell can swap localStorage for file I/O.
- Run ids are `<date>-d<N>` / `<date>-e<N>`, unique across both modes.

## The local app — no server, no API key

The person wanted a browser screen but no running costs. The only thing that costs money is the
agents' work (search, reading, writing), so the app does not call a model itself: it starts the
**Claude Code CLI already on the machine** (`claude -p`, stream-json) with the person's choices
written into the prompt, and the CLI uses the person's own Claude plan. Everything else —
thesis editing, run list, job log, pages, saving calls — is a stdlib HTTP server on `127.0.0.1`.

- Saving calls moves from export → import to a direct write, because the click *is* the person's
  act. The write goes through `validate_decider`, and only requests carrying the per-launch token
  (embedded only in the app's own pages) and a local Host header are accepted.
- The guard hook refuses agent shell commands that call the app's API, so an agent cannot make a
  call by posting to it.
- Headless runs cannot ask questions; the prompt tells the agent to proceed on the most reasonable
  reading and write its assumptions into the run.
- The same pages still work as plain files (export path kept), so nothing depends on the app.

## What stays from v1

The regional playbooks and L1–L4 layering (`sourcing/sources.json`), the human-only access field,
the coordinate menu, the evidence grades and traction vocabulary, the verifier's stance, the
look-back that is not a scoreboard, generated runtime files from one `prompts/` source, and the
rule that system changes wait for the backlog.

## Revision log

- **v1 (2026-07 → 2026-11-04)** — IC-memo pipeline; see `history/deal-memo-system-v1.md`.
- **v2 (2026-11-05)** — two-mode screening app: discover / evaluate, thesis as fixed input,
  evidence matrix with the person's calls kept separate, enforcement moved into the engine,
  memo / Word / one-pager / roundtable removed. Brief: `history/redesign-brief-v2.md`.
- **v2.2 (2026-11-05)** — local app (`python3 app.py`): thesis editor, run launcher via the
  Claude Code CLI, direct saving of calls.
- **v2.1 (2026-11-05)** — optional investor lenses (personas back, as folded per-cell views) and
  person-set next steps and change history (now part of the report).
