---
name: "source-command-thesis"
description: "Write or revise the person's investment thesis — hard filters, what discover hunts, and the criteria evaluate lines evidence up against."
---

# source-command-thesis

Use this skill when the user asks to run the migrated source command `thesis`.

## Command Template

Talk to the person in `language.conversation`. **The thesis is theirs.** You offer frames and
candidates; they write it. Nothing here is decided until they say so in this conversation.

## 0. Show it
```
python3 system/scripts/thesis.py list
python3 system/scripts/thesis.py show <name>        # default: config's default_thesis
```
If `$ARGUMENTS` names a thesis that does not exist, offer to create it (step 3).

## 1. Hard filters — what makes a company out of scope regardless of quality
For each filter, show the rule and ask: **on, off, or leave NOT DECIDED?**
- Discover **cuts** on filters that are ON. Evaluate only **shows** met / not-met / unknown.
- `NOT DECIDED` is applied as nothing, and stays visible on every run. That is legitimate.
- The stage filter: confirm the `allowed` stages and the `flag` stages (kept, but the person
  writes why it is not too late). Raise its `open_question` (pre-seed by round name or by
  substance?) and record their answer in the rule.
- Preconditions usually follow from an LP agreement — they know, you do not.
```
python3 system/scripts/thesis.py filter <name> <filter-id> on|off|undecided [--allowed "Seed,Pre-Series A,Series A"] [--flag "Series B"] [--rule "..."]
```

## 2. Hunt — which coordinates discover sweeps for first
```
python3 system/scripts/themes.py menu
```
They pick one or two (B and C coordinates are the usual ones for discovery). Edit `hunt` in
the thesis file to their choice.

## 3. Criteria — the evaluate columns
Each criterion is a coordinate placed on **their** terms: what would **count for** it and what
would **count against** it.

- If they are starting fresh, offer a **stage preset** first (`thesis.py presets`): pre-seed,
  seed, Series A, Series B, Series C and later. Each stage underwrites something different
  (founder and problem → team and insight → product-market fit → unit economics and an observed
  moat → durable growth and exit), so each preset brings different columns.
  `thesis.py new <name> --preset seed --base default` keeps the base's other filters, replaces
  the stage filter with the preset's list (NOT DECIDED), and writes each criterion with a
  `look_for` hint and blank sides. The hint is what that stage usually shows — it is not their
  answer either. Presets are generic on purpose: investor philosophies live in the lenses.
- **One thesis, several stages.** A multi-stage fund picks several presets in one go
  (`--preset seed series-a series-b`) or adds one later (`thesis.py add-preset <name> <preset>`).
  Evaluate then applies to each company only the criteria of the round it is raising
  (`thesis.py stage <name> --last Seed` shows which). Each criterion also says where its
  evidence usually lives (`where`: public / founder / both); ask the person whether that is
  right for them.
- **Their own call notes.** Once they have made calls, `thesis.py from-calls <name>` lists the
  notes they wrote with fit / no-fit on this thesis's criteria. Offer them as candidates for a
  side — they are the person's words, but adding one is still their choice. In the app, the
  Thesis tab shows them under each criterion with an *Add* button.
- Offer the menu and, for any coordinate they pick, its **killing question** as a candidate
  for `evidence_against`. `thesis.py new <name> --coords A1 B1 C2 D1` writes a skeleton with
  blank `evidence_for` / `evidence_against` and the menu's question as `killer_candidate`.
- **Do not paste the candidates in as their answers.** Ask them to rewrite each in their own
  words; write exactly what they say into the thesis file. Delete, rename and add criteria as
  they direct — a criterion need not come from the menu (`coordinate: "other"`).
- Run `thesis.py show <name>` and read the **coordinate check** aloud: B without C, A with no
  date, and so on. A hole may be kept, but it must be a choice.
- **Do not get a template approved and move on.** If they want to stop before writing a side,
  leave it blank — the page will show `(unwritten)`, which is honest.

## 4. Record that they ruled on it
Only for the parts they actually went through:
```
python3 system/scripts/thesis.py review <name> --concerns hard_filters,hunt,criteria
```
Keeping a shipped value after looking at it counts.

## 5. Validate and hand off
```
python3 system/scripts/thesis.py validate <name>
```
If this should be the default: `python3 system/scripts/setup.py default-thesis <name>`.
Note that runs record the thesis version they used, so a later edit shows up on their pages.
