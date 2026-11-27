# Web view — the default display form for anything the decider reads (spec)

Every deal artifact the decider reviews is **also rendered as a readable web page (an Artifact)**.
The raw markdown stays as the review original; when you hand something over to be *read*, the web
view goes with it. This is not an option — it is a **default step** in the pipeline.

## When it renders (the points where it is built into the pipeline)
- `/source` → right after the round file is `record`ed (sourcing round — see its own section below)
- `/research` → right after `03-integrated.md` is integrated (INTEGRATED)
- `/conclude` → right after the decider's conclusions are filled in (the same web view is refreshed)
- `/draft` → right after the clean `06-memo.md` draft (DRAFTED)
- `/build` → the final web view, alongside the final memo (.docx)

## File location / URL stability
- Location: `deals/<slug>/webview/<stage>.html` (e.g. `integrated.html`, `memo.html`).
  A sourcing round has no deal yet, so it goes to `sourcing/webview/<round-id>.html`.
- **The same stage of the same deal redeploys to the same Artifact URL** — keep the file path
  fixed, and if a URL was published before, overwrite it by passing that URL as the Artifact
  tool's `url` argument. The decider should be able to keep using one link.
- The favicon is fixed per deal (e.g. 🕷️) and survives stage changes.

## Hard requirements (five)

1. **Fluent, highly readable prose in `language.artifacts`, first time.** Write it smoothly from
   the start so it does not need a second pass. Do not transcribe the source markdown — **rewrite
   it the way you would explain it out loud to a sharp colleague.** The tests:
   - Full sentences, not strings of terms. No noun fragments ("…unverified", "…gated") and no
     translationese.
   - **Expand an abbreviation or a term of art the first time it appears**, with the original in
     parentheses (e.g. "electro-permanent magnet (EPM)"). Keep later repeats short. Leave as few
     raw acronyms standing as possible: payload, RL, TAM/SAM/SOM, MOU, PoC, Pre-A/Series A and the
     like.
   - One idea per sentence. Break up long comma-chained sentences. Active voice.
   - Facts, figures and footnote numbers stay 1:1 with the source — **the wording is free.**

2. **Every number shows its source, its assumptions and its calculation.** Market size
   (TAM/SAM/SOM), growth rates, valuation multiples, unit economics — **no figure is thrown out
   bare.** Beside or below it, attach:

   - **One currency.** Every monetary figure, market size included, is stated with **USD as the
     common currency.** For a startup in a non-USD market, **put the local currency in
     parentheses** — e.g. "about $2B (about ₩2.8tn)" — and **state the FX rate once** (e.g. "at
     about ₩1,390/USD"). Values natively priced in local currency (unit prices, contract values)
     keep the local currency as primary, but market-size totals are reconciled in USD.
   - **Source** — where the number came from (institution or outlet, with a link where possible).
     Carry the audit trail's evidence across as-is.
   - **Assumptions** — what the figure rests on. In particular, be explicit about **which part is
     the source's actual measurement and which part is our (the module's) estimate** — "this
     10–20% is the module's estimate."
   - **Calculation** — the formula at a glance (assumptions → arithmetic → result).

   Implementation: render `number → evidence box (source / assumptions / calculation)` as a card
   or table. A reader must be able to decide for themselves whether to trust the number. Mark
   assumption-dense figures (SOM, typically) visibly as "heavily dependent on assumptions."

3. **Every footnote carries a source link.** A footnote chip (e.g. `7-5`) links straight to that
   source's URL in `02-research/audit-trail.md` (new tab). A footnote with no URL (a calculation,
   or synthesised evidence) renders inactive without a link, with a tooltip saying why.
   Implementation: give each chip a `data-ref="7-5"` and put a `{ "7-5": "https://…" }` map in a
   script at the foot of the page → replace with an `<a>` (hostname as the title) where a URL
   exists, otherwise apply `.nolink`.

4. **Judgement slots are highlighted.** `[DECIDER to conclude]` / `[DECIDER to rank]` render as a
   prominent pill — it must be visually obvious that no judgement has been made yet.

5. **Match the structure of the memo template (15 sections).** The web view follows the section
   order and sub-items of `system/templates/Deal_Memo_Template_2.dotx` exactly.
   - **Show all 15 sections** (§1 Thesis, §2 My angle … §14 Recommendation, §15 path to a deal).
     The table of contents lists 1–15 in full.
   - The sections the decider fills (§1 Thesis, §2 My angle, §14 Recommendation) and the §12 risk
     ranking have no content at the integration stage, so they render as a **"decider's slot"
     placeholder card** — showing the template's sub-labels (Thesis:, why this sector and company
     / why this geography / what others are missing, Recommendation: / conditions:) with a
     `[DECIDER to conclude]` pill attached. Do not drop them; hold the slot.
   - **Align the sub-labels with the template.** For example §5 = technical change / regulatory
     and policy change / behavioural and market change / one-line summary; §6 = TAM/SAM/SOM /
     growth and CAGR / market narrative / source check; §7 = competitive landscape (direct,
     indirect, status quo) / moat (what the moat actually is, what happens if a giant enters);
     §10 = … / unit economics / scalability / the catch. Never merge or drop a sub-item that is in
     the template.
   - The finished 15-section artifact is the Word file from `/build`; the web view is the display
     layer that previews that structure at each stage.
   - **Requirement 5 applies to deal artifacts only.** A sourcing round has no 15 sections — it
     follows the section below.

## The sourcing-round web view (`/source`)

Its purpose differs from a deal web view. A deal web view shows **one company in depth**; a
sourcing web view shows **what this round swept and what it missed.** Requirements 1–4 (readable
prose · source/assumptions/calculation on every number · source links · judgement slots
highlighted) apply unchanged; only the structure differs.

**Must be present:**
1. **The confirmed scope** — industries, regions, stages, and the edge coordinates hunted.
   Identical to the round file's header.
2. **Companies seen / passed / cut, plus the stage distribution of the passes** — showing only the
   pass count makes *a wide sweep that filtered hard* indistinguishable from *stopping after a few
   finds*. Put all four side by side. **If the stage distribution leans late (Series B), say so
   prominently** — that is not a matter of taste, it is a signal that L4 was not dug.
3. **Read this first** — what this round **failed to do** goes **above** the candidate list.
   Channels not run, verifications that did not work, coverage gaps. This is the equivalent of
   Divergences in a deal web view.
4. **The passing candidates** — **grouped by the kind of edge evidence** (objective evidence /
   team provenance and execution advantage). Two candidates that both "passed" do not belong in
   the same group if their evidence sits at different layers.
   Per candidate: the hook · stage · what it solves · why now · team · traction · **the edge
   evidence and its limits** · **verified vs. unverified, side by side** · red flags ·
   `[JUDGMENT]` · next action · the `/select` command.
5. **The cut list and the reasons** — as important as the passes. When one of them takes off six
   months later, that is how a screening error becomes learnable.
6. **The coverage table** — by layer (L1–L4): channel · status (run / partial / not run) ·
   companies seen. **Do not hide what was not run.** A web view that shows only the passes is
   precisely the document this system exists to prevent.
7. **The human-only checklist** — what the sweep could not reach, from `sourcing.py handoff`,
   earliest layer first. It is part of the round, not an appendix.
8. **The next-action table** — `/select <slug> "<Company>"` per candidate.

**Must not:**
- Rank the candidates. Group them by kind of evidence; do not manufacture a "number one".
- Write an investment thesis. Sourcing is the **neutral stretch** (RULES.md §6) — advocacy begins
  after `/draft`.
- Fill in a fact that is not in the source. The source markdown is the truth.
- **Smooth over a contradiction in the source.** If numbers disagree inside the round file (say,
  the length of the cut list vs. the cut count in the log), do not pick one — **show both and say
  they disagree.**

## Design principles (follow the artifact-design skill)
- A restrained palette suited to the subject, working in both light and dark themes.
- Divergences (where the findings differ from the hypothesis) first, as coloured cards at the top;
  then the sections in order (§3→§15).
- Tables in an `overflow-x:auto` container; figures in tabular-nums. Body width ~46rem.
- No external fonts, scripts or images (CSP) — fully self-contained. Use a system font stack,
  including for non-Latin scripts.
- This web view is **a display layer only** — it never makes a judgement on anyone's behalf and
  never creates a fact. The source markdown is the truth.
