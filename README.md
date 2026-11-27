# dealgate

**Website:** [joonkiee.github.io/dealgate](https://joonkiee.github.io/dealgate/) · [한국어](https://joonkiee.github.io/dealgate/ko/) · [Live sample](https://joonkiee.github.io/dealgate/sample/en/runs/evaluate/2026-11-27-e1/matrix.html)

A screening app for early-stage investing, run by coding agents (Claude Code, Codex, or any agent
that reads `AGENTS.md`). It has two modes, and either one stands on its own:

- **Discover** — *who is doing what?* Give it an industry and a region. It sweeps the regional
  playbooks and returns a **landscape**: the companies it found, what each one does, how it was
  found, and an honest account of what the sweep could and could not reach.
- **Evaluate** — *how does this line up against my thesis?* Give it one or more companies (typed
  in, or ticked on a landscape). It returns an **evidence matrix**: rows are companies, columns are
  your thesis criteria, and every cell holds the evidence **for** and **against**, each item graded
  and sourced, with the gaps and the places where sources disagree.

Both modes end in a **single HTML page** you can open anywhere. Neither produces a memo, a score or
a recommendation. **The agents collect and organise facts; you make every call** — and the system
is built to stop you from being anchored by an agent's opinion before you form your own.

> **Where this is going:** the final form is a desktop app (Mac / Windows) with these two modes.
> This repository is its engine and its pages: every step is a script that reads JSON and writes
> JSON, and every page is generated from that JSON, so a desktop shell can wrap it without the
> repository changing shape. See [design.md](system/docs/design.md).

---

## Why it looks like this

Most "AI deal screening" fails in one of two ways: it writes the investor's conclusion for them —
a confident verdict nobody actually reached — or it produces a pile of unsourced claims. dealgate
takes the opposite shape, and enforces it **in code**, not just in prompts:

- **No verdicts.** `schema.py` refuses any score, rank, fit label or recommendation in agent
  output. Your calls live in a separate file only your own export can write. The one exception
  is opt-in: investor lenses, kept in their own file, folded, and labelled as simulated.
- **For and against at the same weight.** Side by side, same size. Cell shading shows *how much*
  evidence there is, never *which way it points*. There is no "best fit first" sort.
- **Every claim graded and sourced** — `independent` / `self-reported` / `unverified` — and an MOU
  is never written up as revenue.
- **Disagreement is surfaced, not smoothed.** When two sources give different numbers, both stay,
  with what each one measures. That is usually the most valuable finding.
- **Discover cuts only on rules you set.** A company leaves the landscape only for a hard filter
  you switched on (stage, a structural precondition) or a mechanical reason. "Weak edge" is a
  judgement, so it is yours.
- **What an agent cannot reach is written down.** The best sources in any market sit behind
  logins and paywalls. Those become a human-only checklist on every page, not a silent gap.

---

## Requirements

- Python 3.8+, standard library only — nothing to install
- A coding agent: [Claude Code](https://claude.com/claude-code), Codex, or anything that reads `AGENTS.md`
- A browser to open the pages

## Quickstart

**Discover searches by lanes, not by a picture of the region.** Every source in
`sourcing/sources.json` belongs to a lane — money and selection, technical output, demand side,
entities and licences, people — plus an *outside the frame* lane that looks for companies a
region is not known for. *Quick* runs three lanes, *Wide* all six. Each lane gets its own
sourcer and brief (`sourcing.py lane <run> <lane>`), never sees the other lanes, and never sees
the playbook's regional character; `discover.py merge` joins them and the landscape shows which
lanes found each company and which companies only one lane found. A run can start from a
problem instead of an industry, and the thesis's hunt coordinates are off unless switched on.
The Discover tab has a per-region map of the lanes and their sources.

**Two ways to evaluate.** *Research only* is for companies you have not spoken to: public
sources, no material, several companies at once. *After a first contact* is for one company
whose deck or call you have: upload the files and paste your notes in the Evaluate tab; they stay
in the run's `input/` folder, every claim from them is graded self-reported, and the screener
looks for each one in public sources (confirmed, contradicted, or a question for the next
meeting). CLI: `evaluate.py new --basis materials --company "Acme | Series A"`.

**First real run:** double-click `trial.command` (macOS). It checks Python and Claude Code, runs
the self-test, creates a `trial` thesis from the Seed + Series A presets, and opens the app.


```bash
git clone <this repo> && cd dealgate
python3 system/scripts/setup.py status          # what is still somebody else's
python3 system/tests/test_core.py               # the invariants, in under a second
```

### The local app

```bash
python3 app.py          # opens http://127.0.0.1:8765 in your browser
```

Everything in one screen, on your own computer: write and edit your thesis, start a discover or
evaluate run, watch its progress (stop or retry it), open the pages, and make your calls — they are saved to the run
the moment you click, with no export step. Runs are carried out by the **Claude Code CLI on your
machine** (`claude`, signed in with your own Claude plan), so there is no API key and no server.
If `claude` is not installed, the app shows the exact command to paste into Claude Code instead.

**English / 한국어.** The button at the top right switches every screen — the app and the
pages — between English and Korean. Under **Settings** you also choose the **results language**:
the language agents write company records, evidence and lens views in (sources are always read
in their own language). Data values such as `fit` or `independent` never change; only their
labels do.

The app listens on `127.0.0.1` only, refuses other hosts, and every write needs a per-launch token
that only its own pages carry. It writes through the same validators as the scripts.

### Or straight from your agent

Inside Claude Code (or any agent that reads `AGENTS.md`):

```
/init       # once: who decides, which languages
/thesis     # write your thesis — filters, what to hunt, the criteria
/start      # discover, evaluate, or pick up a run
```

To see the output before running anything, open the shipped synthetic example under
`system/examples/sample/runs/`: a discover `landscape.html`, an evaluate run from public research
(`matrix.html` and `report.html`), and one after a first meeting, with a deck. Every company,
figure, source and lens in it is invented. Rebuild it with `python3 system/examples/build_sample.py`.

---

## The thesis — `theses/<name>.json`

Both modes read the same thesis. It is **yours**, and it does not ship configured: the default
holds one fund's hard filters and **no criteria**. Every run says so in one line until you rule
on it — keeping a shipped value after looking at it counts.

| Part | What it is | Used by |
|---|---|---|
| `hard_filters` | what puts a company out of scope regardless of quality — the stage filter, region preconditions (e.g. an offshore USD structure in China). Each is **ON**, **off**, or **NOT DECIDED** | Discover **cuts** on ON filters. Evaluate only **shows** met / not-met / unknown |
| `hunt` | the coordinates discover sweeps for first (they decide which channels come first) | Discover |
| `criteria` | the columns of the matrix. For each one, **you** write what would count **for** it and what would count **against** it | Evaluate |

Criteria are placed with **hypothesis coordinates** — a frame, not a pick list:

| Axis | Asks | Examples |
|---|---|---|
| **A** when it wins | why now (timing) | technical / regulatory / demand inflection |
| **B** why it wins | the edge that takes the early fight | technical superiority · cost structure · distribution · model · new category |
| **C** why it **keeps** winning | the moat | network · data · switching costs · scale · regulation · counter-positioning · brand |
| **D** who and how | meta | founder-market fit · picks and shovels · contrarian |

**B and C are different questions** — an edge with no moat gets copied the moment it works. The
coordinate check (`thesis.py show`) flags B without C, an A with no date, and so on. Each
coordinate comes with a **killing question** you can adopt as a candidate for `evidence_against`
— in your own words; an agent never writes either side for you.

**The simple way (the app's Thesis tab):** pick the rounds you invest in; tick the checkpoints
you use from one list (founder-market fit, why now, PMF, moat, unit economics … —
`system/thesis-catalog.json`), each arriving with default wording for "a good sign would be…"
and "a worry would be…" that you edit; mark every region include / exclude / not decided (an
included region with an investment-structure condition shows it too); press *Confirm as is*.
Checkpoints are not tied to a round — the rounds only set the stage filter and which boxes
start ticked. Included regions are pre-selected in discover. Everything comes in the screen's
language (English or Korean). The full editor — coordinates, where evidence lives, per-stage
assignment — sits behind *Advanced editor*.

**Stage presets.** What a deal underwrites changes with its stage — founder and problem at
pre-seed, team and insight at seed, product-market fit at Series A, unit economics and an
observed moat at Series B, durable growth and an exit later — so a thesis can start from one or
more stage presets (`system/thesis-presets.json`). A stage-specific fund picks one; a
multi-stage fund puts several in **one thesis**, and evaluate then applies to each company only
the criteria of the round it is raising (typed as `Acme | Series A`, otherwise the round after
its last one). Each criterion carries a stage hint and **where its evidence usually lives**
(public / founder / both). Sides start blank, and the stage filter starts NOT DECIDED.

**Your own call notes become candidates.** Once you have made calls, the Thesis tab (or
`thesis.py from-calls`) shows the notes you wrote with fit / no-fit under each criterion, with
an *Add* button — the quickest way to write the sides is often to start judging first.

```bash
python3 system/scripts/themes.py                         # the full menu
python3 system/scripts/thesis.py new growth --coords A1 B1 C2 D1 --base default
python3 system/scripts/thesis.py presets                     # stage presets: pre-seed … Series C+
python3 system/scripts/thesis.py new early --preset seed --base default
python3 system/scripts/thesis.py new multi --preset seed series-a series-b --base default
python3 system/scripts/thesis.py add-preset multi series-c-plus   # add a stage later
python3 system/scripts/thesis.py stage multi --last Seed          # which criteria apply
python3 system/scripts/thesis.py from-calls multi                 # your call notes, as candidates
python3 system/scripts/thesis.py show growth             # criteria + coordinate check
python3 system/scripts/thesis.py filter growth pre-id on # rule on a hard filter
```

---

## Discover

```
/discover "robotics korea"
```

1. You pick industries and regions — fresh every run; the last run is shown for reference only.
2. The sourcer walks each region's **screening procedure** through the L1–L4 layers.
3. It writes `companies.json` (what each company does, why now, team, rough traction with its
   kind and grade, how it was found) and `coverage.json` (channels swept, partial, unreachable;
   how many companies were seen; every cut with its filter and reason).
4. `discover.py close` validates both, attaches the human-only checklist, and renders
   **`landscape.html`**: coverage first, then the companies in the order they were found.
5. Tick companies on the page to send them to evaluate.

Every run sweeps all six lanes (funding & selection, papers/patents/code, customers &
procurement, registries & licences, talent moves, off the usual map); `--depth quick` runs the
first three when you want a faster pass.

### Reading in another language

Records are written in `language.artifacts`. When the app is set to another language
(`language.ui`), a run can carry a reading translation: `translate.py todo <run>` lists the free
text, the agent fills it, `translate.py merge <run>` stores it in `work/i18n/<lang>.json`, and the
next `close` draws the pages with it. The record itself is never rewritten, and your own notes
are never touched. In the app, a run without one shows **Show in my language**.

### The L1–L4 layers — lower is earlier than the round

| Layer | What | Timing |
|---|---|---|
| **L4 origin signals** | government lists · filings · patent assignee changes · accelerator batches · papers | **earliest** |
| **L2 signal detection** | hiring · traffic · app rankings | 3–6 months before a round |
| **L3 ecosystem media** | local news · communities | mixed |
| **L1 outcome DBs** | records of rounds that already happened | **after the fact — always late** |

**Looking only at L1 means always being late.** Use L1 as a map for deciding where to dig; catch
edge in L2 and L4. The **always-on layers** (arXiv · patent search · GitHub/HuggingFace ·
conference channels) run every run regardless of region.

### Each region opens at a different point

```bash
python3 system/scripts/sourcing.py sources --geo korea --edge B1
```

| Region | Where this market opens | Signature sources |
|---|---|---|
| 🇰🇷 South Korea | operating data and government lists are public | deep-tech TIPS · patent assignee changes · **InnoForest (real revenue)** · public procurement |
| 🇸🇬 Singapore | the region's registry of record, and deep tech out of the research base | **ACRA BizFile+** · A*STAR and university tech transfer · SGInnovate · Startup SG · GeBIZ · MAS register |
| 🇮🇩 Indonesia | mobile-first demand; licences are the hard facts | app ranks · **OSS licences** · AHU Online · PDKI · local-VC portfolios |
| 🇻🇳 Vietnam | engineering density — and the cap table is in Singapore | engineering job boards · GitHub orgs · **National Business Registration Portal** + ACRA for the holdco |
| 🇹🇭 Thailand | **free audited financials** — the cheapest traction check in SEA | **DBD DataWarehouse+** · NIA · BOI certificates · bank and telco CVCs |
| 🇲🇾 Malaysia | agency programmes act as a pre-screen | **Cradle / MYStartup** · MRANTI · MDEC (Malaysia Digital status) · SSM financial history |
| 🇵🇭 Philippines | English-language, and a startup carve-out most funds miss | **RA 11337 endorsements** · DOST Startup Grant Fund · SEC eFAST · corporate VC arms |
| 🌏 SEA (cross-border) | **not a market** — the holdco and accelerator layer | regional accelerator batches · DealStreetAsia · **ACRA (flip verification)** |
| 🇨🇳 China | **an offshore USD structure is a precondition** | ITjuzi (USD tag) · registry holding-company records · "little giants" lists |
| 🇺🇸 USA | filings lead the press | **SEC Form D** · SBIR/STTR · FCC ID · FDA 510(k) |
| 🇮🇱 Israel | near-census coverage | **SNC Finder** · unit-8200 alumni tracking |
| 🇪🇺 Europe | open registries and government grants | **UK Companies House (shareholders and accounts, free)** · EIC · CORDIS · Slush |
| 🇯🇵 Japan | government programmes act as the filter | NEDO · METI J-Startup · INITIAL *(Japanese required)* |
| 🇮🇳 India | DPIIT recognition + MCA filings | DPIIT · MCA · Tracxn |

**Every region is a real sourcing target.** There are no tiers and no allocation — what differs
between regions is not importance but **where to dig, in what order, for anything to surface at
all**, and that is written into each region's screening procedure.

**In Southeast Asia, pick a country.** There is no SEA market: the six countries differ in
language, registry access, ownership rules, ticket size and flip pattern. Sourcing "SEA" as one
unit is how a run comes back with six Singapore holding companies and no information. The
`SEA (cross-border)` entry holds only what is genuinely regional — the accelerators, the round
databases, and the holdco layer — and its first screening step is to send you to a country. Korea, for example:
`deep-tech TIPS × patent assignee changes → verify revenue in InnoForest → funding history →
procurement and sandbox approvals → founder history`.

Where a region carries a **structural precondition**, a company that fails it is cut — but only once you have
switched that precondition ON in your thesis. The constraint is itself a search key — holding companies, fund-side investors and
regulatory registrations are public records, so narrowing makes the search easier, not harder.

---

## Evaluate

```
/evaluate "Acme Robotics | Series A" "Beta Labs"
/evaluate --from 2026-11-06-d1 gripforge weldsight
```

1. **One screener per company**, in parallel, settles the round first (with a multi-stage
   thesis that picks the stage's criteria), then looks for evidence for and against each
   criterion — your own wording of each side is its search brief — and records what it could not
   reach as gaps, each with **one neutral question** you could put to the founder.
2. An **independent verifier** re-opens the sources: does it say that, is the grade right, is
   that pilot really revenue? It flags `ok` / `check` / `blocker`.
3. The **integrator** merges everything into `evidence.json` without suturing: refs keep their
   numbers, BLOCKERs stay visible, conflicting numbers stay side by side.
4. `evaluate.py close` validates and renders **`matrix.html`**: a *Read first* block (conflicts,
   BLOCKERs, gaps only a person can close, filters not met), then the matrix. Click a cell to see
   both sides and your own definition of the criterion, and record **your call** — fit / unsure /
   no-fit, or blank — with a note. Criteria from another stage show as *not at this stage*.
   Under the matrix, **questions for the meeting** per company — built from gaps, conflicts,
   verifier flags and empty cells, worded neutrally, with a copy button. This is what the page
   is for before a first call.
5. **Lenses (optional).** If you ask for them, a **devil's advocate** (a role, not a person:
   the strongest case against from the cell's evidence, and what would have to be true for it to
   fail) and three persona agents — "P. Graham"
   (founders, product), "B. Gurly" (unit economics, price, downside) and "B. Horowitz" (size of
   the outcome, why now) — each give a lean and reasoning per cell, citing only evidence already
   in that cell. They sit folded under the evidence, labelled as AI-simulated, and live in
   `personas.json`, never in the evidence. They are characters inspired by each investor's
   public thinking, not the people themselves.
6. **`report.html`** — the write-up of your judgement, redrawn every time you change something.
   Per company: a summary card with **your next step** (look deeper / hold / pass, set by you,
   never worked out from your calls), your note and **your investment thesis on it** in your own
   words (edit them with *Edit next step and thesis*); then your calls as tiles in thesis order
   (click one to reopen its evidence and change the call), the questions for the next meeting
   grouped by criterion, and the evidence under each call. The criteria definitions and the
   change history sit at the end. It is marked *draft* until every cell has a call and the next
   step is set. No AI text, no tally, no lenses. Print → Save as PDF to keep or send it.
7. **Saving your calls.** In the local app every click is saved to the run (`decider.json`) at
   once. Opened as plain files, the pages keep calls in the browser: **Export my calls**, then
   `evaluate.py decide <run> --import <file>`. Either way that file is written only by your own
   action — never by an agent.

### What the evaluate page adds around the matrix

- **Market, confirmed first.** The company check also proposes the market each candidate sells
  into (what is sold, to whom). You confirm or rewrite that line with the company; market size and
  competitors are then searched for it. Round and valuation you type are shown as **deal terms** —
  context, never assessed.
- **The company's claims, checked.** Every self-reported claim (deck, site, founder interview)
  with where the public record stands on it: *public source confirms*, *sources differ* or *not
  yet confirmed*. Worked out in code (`checks.py`) from `confirms` links and `conflicts` — an agent
  never writes the state, and it describes the evidence, not the company.
- **One second pass on thin cells.** After integration, `evaluate.py thin <run>` lists cells that
  are empty, only the company's word, one source, or blocked; the screener looks once more at just
  those. What is still thin is marked on the matrix.
- **The upside the company describes.** In its own words, cited, with what would have to hold
  for it — each condition pointing at the evidence. Not a forecast.
- **Diligence checks** (after a first contact): regulation & licences, cap table, legal standing —
  evidence and gaps beside the thesis, no call. Their open points join the meeting questions.
- **New material later.** *Add material* on a run in the app (or `evaluate.py add <run> <files>`
  then `/evaluate update <run>`): only the cells it bears on are looked at again. The page marks
  what changed and the calls you made before it arrived; your calls stay as they are.
- **Marks beside a call** (matrix, judge mode or a cell's panel; all optional): *Drove my call* on the
  evidence your call rests on; *Settles it* on the one gap that would decide an *unsure*; *deal breaker?*
  after a *no-fit*; *go by* where two sources give different figures; ★ *key criterion* (up to three per
  company). They are saved with your calls.
- **Prose from your calls.** When you set a company's next step (or press *Write the prose* in the
  report), the app has Claude Code put your calls and marks into memo prose — given only that company's
  calls, marks, notes and evidence, with no tools — and checks every sentence in code (`narrate.py`):
  refs in the cell, numbers in the cited claims, no BLOCKER as fact, company claims named as such, no
  wording against your call, no recommendation / score / next step, summary only from your ★ and marks,
  one plain sentence for the strongest evidence against each call you did not pick. Korean prose is
  written as 개조식 lines; your call is shown beside each criterion's name rather than restated in the text; a
  section may open with one framing line that carries no figures or judgement words. Failing blocks are
  rewritten once, then left out (the evidence shows instead); a second review flags sentences that may
  misstate a call. Change a call and the prose is marked out of date; edit any block and your text stands.
- **On your phone.** Start the app with `bash trial.command --phone` (or `python3 app.py --phone`): it
  prints a private link (also in Settings → *Use it on your phone*). Open it once on the phone; the
  phone remembers it. With Tailscale on the Mac and the phone (same account) it works anywhere,
  otherwise on the same Wi-Fi. The Mac must stay awake with the app running — the runs, the prose
  and Claude Code stay on the Mac. Delete `.phone-key` to change the link.
- **The report is an investment memo.** Per company: a cover (terms, market, your decision), then
  thesis · my angle · problem · solution · why now · market · competition and moat · team ·
  traction · business model · the round · risks · exit · my decision · path to a deal, with each
  criterion's call and evidence in the section it answers, and appendices (your calls by
  criterion, sources). The own-text sections are yours — write them in *Edit memo*; empty ones say so.
- **Export** from the report: Word (.doc — opens in Word, Pages or Google Docs), PDF (the print
  dialog, every fold open), HTML (one file, no script, no app token) or Markdown (written from the data).
- **Auto draft** (app only). In the report's *next step · thesis* panel, *Draft* words your company
  note, your thesis line, your risks (unranked) and conditions, and 2–3 bullets of reason for each call you made — from your calls, your
  notes and that cell's evidence, nothing else. The next step stays yours: it is never drafted.
  Drafts are marked, reasons can be unticked, and nothing is kept until you press *Save*.
- **Ask.** A round button at the bottom right of every app page opens a chat about what you are
  looking at: one run on its pages, all runs on the home screen. Answers come from Claude Code on
  your computer, read-only, citing refs; by default it may also search the web, or tick *only the
  run records*. It follows the same rule as everything else: evidence, no verdict.

Private material (a deck, a data room extract) is optional: drop it in the run's `input/` and run
`/ingest`. Empty is normal, and the agent never asks for it. Anything the company supplied is
graded `self-reported`.

## Look back — `/followup`

After a horizon (180 days by default), `followup.py due` lists companies you made calls on and
companies discover cut. Record what actually happened with a date and a source; your own lesson,
if any, in your words. The table is **counts only** — there is deliberately no hit rate: "we said
no and they raised" is not automatically a miss.

---

## Commands

| Command | What it does |
|---|---|
| `/init` | once: who decides, which languages |
| `/thesis [name]` | write or revise a thesis: filters, hunt, criteria |
| `/start ["Company"…]` | entry point — discover, evaluate, pick up a run, or look back |
| `/discover [scope]` | sweep a scope → `landscape.html` |
| `/evaluate "Co" … \| --from <run> <slugs>` | screen → verify → integrate → (optional lenses) → `matrix.html` + `report.html` |
| `/ingest <run>` | *(optional)* inventory private material, flag unreadable files |
| `/followup` | look back at evaluated and cut companies |
| `/status [run]` | configuration, theses, runs |
| `/backlog "<idea>"` | queue a system improvement (never applied mid-run) |

Scripts (all JSON in, JSON out): `thesis.py`, `discover.py`, `evaluate.py`, `render.py`,
`sourcing.py`, `themes.py`, `ingest.py`, `followup.py`, `setup.py`. Your own acts —
`evaluate.py decide`, `thesis.py review|filter`, `setup.py` writers, `followup.py record` — are
deliberately left off the agent's permission allowlist, so each asks you every time.

## Where things live

```
theses/                     your thesis files (kept in git by default)
sourcing/                   sources.json (regional playbooks), menu.json
runs/discover/<date>-dN/    run.json, companies.json, coverage.json, landscape.html
runs/evaluate/<date>-eN/    run.json, companies.json, evidence.json, personas.json, decider.json,
                            input/, matrix.html, report.html
followups/records.json      the look-back
prompts/                    the single source for every agent and command prompt
app.py                      start the local app
system/app/                 the local app's server and home screen
system/scripts/             the engine
system/view/                the page's CSS and JS (inlined into each page)
system/tests/               the invariants
system/examples/sample/     a synthetic end-to-end example
system/docs/                design.md, view-spec.md, history/
```

`runs/` and `followups/` are **excluded from git** by default (`.gitignore`): what you produce is
yours, and a run can hold a founder's deck. `CLAUDE.md`, `AGENTS.md`, `.claude/`, `.codex/` and
`.agents/` are **generated** from `prompts/` — edit `prompts/` and run
`python3 system/scripts/sync_runtimes.py`.

## Known gaps

- **The local app runs in your browser**, not in a native window. Wrapping it (pywebview, Tauri)
  is a packaging step, not a rewrite.
- **Headless runs cannot ask you anything.** The app passes your choices in the prompt and tells
  the agent to note its assumptions in the run; check them on the page.
- **Verification access, not discovery, is the bottleneck.** Confirming revenue or patent
  ownership often needs a person with a login. The human-only checklist makes that visible; it
  does not solve it.
- **Per-country SEA playbooks are partly verified**; some programme names carry a `confidence`
  caveat. **Laos, Cambodia and Myanmar** are not covered.
- One thesis per run. Re-sorting the same evidence against a second thesis is on the backlog.

## History

dealgate began as a pipeline that drafted a 15-section IC memo and a Word file (an earlier version, not
published here). It was cut back to screening because the memo stage was the heaviest and
least verified part, and because what agents do well is the first pass: finding companies and
lining up evidence. The v1 design rationale is kept in `system/docs/history/`.

## License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

## Free API keys (optional)

Some official sources give their data through a free API once you register for a key
(Korea: data.go.kr, OpenDART; Japan: gBizINFO, EDINET, CiNii, NTA corporate number; US: SAM.gov,
USPTO ODP, openFDA; global: OpenAlex, EPO OPS, GitHub, OpenCorporates). Paste a key in the app
under **Settings → Free API keys**; it is stored in `~/.config/dealgate/keys.json` on your computer, outside the repo and out of
the agents' working folder,
and handed to discover runs as an environment variable. Agents call those APIs through
`system/scripts/apifetch.py`, which puts the key into the request and never prints it. Without a
key the source is skipped and noted in coverage. If you run Claude Code yourself (not from the
app), add `"Bash(python3 system/scripts/apifetch.py:*)"` to `.claude/settings.json` →
`permissions.allow` so it does not ask each time.
