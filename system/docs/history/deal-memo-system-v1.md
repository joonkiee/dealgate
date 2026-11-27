# The deal-memo system — design rationale

## Goal

An automated system that writes an investment memo (in the attached IC memo template's format)
for a startup, using an agent / subagent structure. The output is **not** a finished document in
which the AI has reached a verdict; it is a **fact-gathering, organising draft**, and the final
judgements (thesis, recommendation, risk ranking) are made by **the decider** — the human who owns
judgement in this system.

It is closer to a **software product**: built once, properly, and run again on every deal.

---

## Overall shape

```
[sourcing]
   → [my review and hypothesis]
      → [evaluation (research, memo drafting)]
         → [evaluation (three-persona roundtable)]
```

One frame runs from sourcing to the end. Sourcing and research are MECE along the **object axes**
(market / product & tech / team / deal); only the roundtable runs along the **attitude axes**
(vision, intuition, scepticism).

---

## 1. Sourcing

### What the brief is
- More than a candidate list: **a brief that reaches "why this company now."**
- But it is not a proof that "this company is good" — it focuses on **why it is interesting enough
  to spend research time on.**
- It uses the memo template's top-level items as the language of its hooks.

### Separating sourcing hooks from research items
- **Sourcing hooks (fast to populate from external signals):** problem · solution · market / why
  now · team (founder-market fit) + a rough traction signal.
- **Left for research (only fills with depth):** precise TAM/SAM/SOM, competition and moat,
  business model and unit economics, financials and the ask, risks and exit.
- **The decider's own (never filled by an agent):** thesis, my angle, recommendation.

### The stage filter
- **The centre is Seed · Pre-Series A · Series A. Series B is an exception track.** Idea stage is
  out and so is growth. The bar lives in `sourcing/investor-profile.json`.
- **Why the weight moved back to early stage.** In an early semiconductor round, the passing
  candidates clustered at later, expensive rounds. The cause was not taste but **the discovery
  path** — most candidates were caught in press coverage (L3), and coverage appears long after the
  round has closed. In other words, **a stage skew is a symptom of a sourcing-path failure**, not
  a cause in itself. So the prescription is not "fill N early-stage slots" but **a higher bar on
  later stages, such that nothing passes unless L4 (government lists, patents, conferences,
  batches) has actually been dug.**
- **Why it is not implemented as a quota:** the same reason as "do not fill counts." Fix a ratio
  and below-bar candidates arrive to fill the ratio, and at that moment the gatekeeper is gone.
- The moment this filter is applied, the target is effectively "a company that has raised at least
  once and left a record in public media" → mostly researchable from the public web.
- "A consensus deal vs. a contrarian deal" is not a question of accessibility but of **exposure** —
  a headline versus a one-line database entry.

### How sourcing runs — sweep wide, narrow by scope
- The agent sweeps wide and the decider picks.
- But before that, the agent asks the **scope question** (industry, geography, stage) and narrows
  the hunt together with the decider.
- Asked every round, with the last round shown for reference — it is a record, not a default.

### How many candidates — the bar is the gatekeeper
- Counts are never forced. Within the scope, **cut everything below the bar and propose only what
  passes** (three some days, twelve others).

### The pass bar — technical edge
- It draws on how the best investors at each stage judge, without collapsing them into one thing.
- In this design the primary test is **a special technical edge.**
- The three kinds of edge, in priority order: **barrier-to-entry (nobody else can build it) >
  execution advantage ≈ contrarian.**
- They differ in verifiability, so the sourcing threshold is **barrier-to-entry, which is
  confirmable from objective external evidence** (patents, papers, citations, founder research
  pedigree, reproduction difficulty). Execution-advantage and contrarian candidates are **not
  filtered out at sourcing** — they pass through and are examined in depth at the research and
  roundtable stages.

---

## 2. Evaluation (research and memo drafting)

### The consulting-team model
- **The decider = the client, the system = the consulting team.**
- **The PM agent** takes the decider's input, drafts the hypothesis structure, distributes work to
  the module subagents, and integrates the results into one coherent document — coherent without
  forced suturing — for the decider.
- **The module-leader subagents (in parallel)** each research their own sections, draft them, and
  attach an audit trail. They map onto the 15 sections.

### Where the gate sits
- Research (stage 1) and drafting (stage 4) are both owned by the PM–subagent layer.
- The gate is not in the middle of the subagents but **at the point where the PM submits the
  integrated document.**

### The integration principle — not a suturer, a discrepancy reporter
- The PM produces a smooth document but **does not force consistency over a finding that diverges
  from the hypothesis.**
- A divergence surfaces as **"this is where the finding differs from the hypothesis, and here is
  the adjustment I would propose."**
- The audit trail is carried through integration intact, never flattened.

### Two kinds of objection — separated on the time axis
- **PM and subagent objections** are the internal loop *while the material is being made*: "the
  hypothesis is wrong, let us adjust the direction of the research" → the process of versioning
  the material (v1→v2→v3…).
- **The three personas' objections** are the verification loop *after the material is finished.*
- Making the material and verifying it are kept apart.

### The decision to adjust the hypothesis belongs to the decider
- When the PM finds a divergence it does not change the hypothesis itself — it goes as far as
  **reporting plus a proposed adjustment.**
- Whether the hypothesis actually changes is the decider's call, and the next version proceeds on
  that basis.

### Divergences go up in a batch
- Not in real time. **Collected at the end of a research round and raised once** at the gate —
  to avoid a review bottleneck and to keep the initiative with the decider.

### Research quality — two kinds of risk, handled separately
- Material can be *wrong* or it can be *biased*. Both are fatal, but the countermeasures differ.
- **The audit trail** records, in detail, which source each datum or insight came from and by what
  logic, so the structure of the argument is legible.
- The focus of scrutiny is **numbers (market size, revenue) + technical assessment.**
- Those two are different in kind and handled differently: numbers get a *calculation trace*
  (source → arithmetic), technical assessments get *a one-line conclusion + evidence on both
  sides*.
- **The conclusion of a technical assessment is also the decider's**, not the research agent's
  (anti-anchoring).
- The three personas **do not intervene during research** — material is prepared neutrally.

### The pipeline (as a loop)
1. Research (neutral collection + audit-trail appendix)
2. The decider reviews and approves
3. The decider fixes the conclusions and the hypothesis
4. The draft is written
5. The three personas hold the verification discussion

- **The loop back:** if stage 5 shakes a conclusion, the process can go back to stage 4 (revise the
  draft), stage 3 (reconsider the conclusions), or stage 1 (reopen the research).
- **Deciding which stage to return to is the decider's.** The three personas go as far as "this is
  off, and here's why —". They are **pressure-testers, not judges.**

---

## 3. Evaluation (the three-persona roundtable)

### The three personas
- Interlocutors who verify the finished draft. Their disposition is "a balanced colleague" — they
  judge each point independently, sometimes agreeing, sometimes rebutting.
- Three axes (by attitude, deliberately not MECE — overlapping fields of view are normal, and the
  collisions are where the verification power comes from). Each nickname is a one-step twist on a
  real name, surname only:
  - **B. Horowitz** — vision and contrarian (inspired by Ben Horowitz / a16z) — *large markets,
    bold bets, why now, founder ambition.*
  - **P. Graham** — team and founder intuition (inspired by Paul Graham) — *founder quality,
    tenacity, rate of growth.*
  - **B. Gurly** — cold quantitative and risk (inspired by Bill Gurley) — *unit economics, market
    structure, valuation discipline, "why this might not work."*
- **Real names are never used as-is.** Real people serve only as the acknowledged inspiration for
  a thinking frame; each agent gets its own name, with the inspiration stated in its profile. This
  prevents misuse of a real name and the attribution of invented statements, while keeping the
  characters distinct.

### How the roundtable runs
- **As a roundtable** — all three together, on the draft, back and forth.
- But to stop a loud persona from dominating and to prevent premature convergence: **each axis
  posts one opening challenge from its own perspective first → then free discussion.**

### What happens to the challenges
- They are **a one-off conversation.** They do not go into the final Word document; only the clean
  artifact remains.

---

## 4. The final artifacts

### The basic form
- The uploaded Word template (`Deal_Memo_Template_2.dotx`, 15 sections + appendix), filled with the
  analysis of the target company.
- The template's structural skeleton is kept; only the flesh is filled in.

### Handling the template's elements
- **Italic guidance lines** (how-to prose): deleted cleanly in the finished document.
- **Bold labels** ("Thesis:", "The problem:" …): kept as the skeleton, so the structure is legible
  during review.
- The actual analysis fills in underneath.

### Where the audit trail sits
- The 15 body sections read as clean analysis.
- The audit trail (sources and derivation) is added as **its own section in the appendix**,
  beside the scoring grid.
- Readability and traceability are separated into layers inside one document.

### Linking the body to the audit trail
- **By footnote number** — a footnote on a specific figure or claim in the body, expanded in the
  appendix under that number. Sentence-level precision, not section-level bundling.
- Footnote numbers are assigned **per chapter (section)** (6-1, 6-2…), which meshes with the
  parallel-subagent structure without collision. At integration the PM joins them as they are and
  **never renumbers.**

### The web view = the default display form for anything the decider reads
- Anything the decider reviews (the integration, the draft, the final) keeps the raw markdown as
  the original, but is **always also rendered as a readable web page (an Artifact)** and handed
  over with it. A pipeline default, not an option.
- The spec is fixed in `system/docs/webview-spec.md`: ① fluent prose in the configured artifact
  language (no strings of bare terms) ② every footnote chip linked **straight** to its audit-trail
  source URL ③ `[DECIDER to conclude]` / `[DECIDER to rank]` highlighted as pills ④ light and dark
  themes, fully self-contained.
- Each deal's web views live at `deals/<slug>/webview/<stage>.html` and **redeploy to the same
  Artifact URL**, so the decider only ever uses one link. Insertion points: `/research` (right
  after integration) · `/conclude` (once the conclusions are in) · `/draft` · `/build`.
- The web view is **a display layer only** — it never makes a judgement on anyone's behalf and
  never creates a fact. The source markdown is the truth.

---

## 5. Implementation

### Where it is implemented
- The end state is a software product, but it is deliberately not frozen into a framework up
  front — the design still has room to change over a few more runs.
- **Start light, on the agent harness's own features → update it like software when needed.**
- The orchestration plumbing (parallel calls, result collection, state transitions) is not written
  by hand but **delegated to proven tooling.**

### Subagent mapping
- **the sourcing agent** / **the PM agent** / **the module leaders** / **the three personas** —
  each defined as a subagent.
- Custom slash commands fire each block: "run sourcing → start research → hold the roundtable."

### The human-in-the-loop gate is enforced by code
- Start light, but make the gate solid from day one — code refuses to advance a stage without
  approval.
- The reason: "judgement belongs to the decider" is the core principle, so the gate must not be
  skippable by accident.

### A deal gate ≠ improvement feedback
- **A deal gate** decides whether one deal moves to the next stage (inside the flow).
- **Improvement feedback** changes the system itself (it changes the flow).
- The two are never handled at the same gate.

### Improvement feedback runs as a backlog
- Since the initial purpose is close to **evaluating real deals**, the system is not patched
  mid-run.
- Improvements **accumulate in the backlog** and land together during maintenance time between
  deals.
- The reason: an on-the-fly fix (1) contaminates the result of the deal it was made during, and
  (2) is a worse fix for having been rushed.
- In software terms, evaluating deals is "operations" and applying the backlog is a "release."
  That backlog is the **update queue** behind "update it when needed."

---

## 6. First revision (design review)

Design changes made after an objective review of the system. The principles are unchanged; the
structure was fixed so that the principles are actually upheld.

### The information premise — public sources by default
- **The premise:** the decider knows **little or nothing** about the target company. Research runs
  on public sources (patents, papers, registry and regulatory filings, independent reporting, job
  postings, product documentation).
- **Private primary material — a data room, a deck — is the exception.** There is a place for it
  (`deals/<slug>/input/`), and if it exists `/ingest` inventories it. **Empty is normal**, and the
  pipeline completes a full round that way. The agent never asks for a data room.
- `/ingest` exists not for the list but to **flag files whose text cannot be extracted.** Treating
  an unread document as read throws the whole conclusion off.
- Every load-bearing claim must be tagged **`company self-reported / independent source /
  unverified`.** Research the company paid for counts as self-reported. If the evidence is thin,
  **report it as thin** rather than filling the gap with the company's narrative.

### The sourcing playbook, ported into the system
The per-region execution spec was ported from practitioner sourcing notes. It replaces and
concretises the channel concepts in the previous section. (The source notes themselves are not
stored in this repository.)

- **The inherited filter became a first-class setting** (`sourcing/investor-profile.json`): stage
  and any structural preconditions are inherited by every round. **Filter priority is edge
  evidence > stage > geography**, and a candidate is never discarded on geography alone. The file
  holds only *what to filter out*; *what makes a good deal* is already in the hypothesis
  coordinates and the edge bar, and is not duplicated.
- **L1–L4 layers** reorganise the channels. The lower the layer, the earlier than the round:
  L4 origin signals (government lists, filings, patent assignee changes, batches, papers) → L2
  signal detection (hiring, traffic) → L3 media → **L1 outcome DBs (after the fact)**.
  *Looking only at L1 means always being late — use it as a map.*
- **Each region has a screening procedure.** It is an order, not a list of sources. Korea:
  `deep-tech TIPS × patent assignee changes → verify revenue in a filings database → funding
  history → procurement and sandbox approvals`. That order is itself what narrows.
- **Regions have no tiers and no allocation. Every region is a real sourcing target.**
  *(The source notes had region tiers and allocation percentages; both were dropped. An allocation
  percentage was neither enforced nor measured, which made intention feel like execution, and the
  tiers' "real sourcing vs. benchmark" distinction did not match the design intent — all of them
  are for real sourcing.)*
  What differs between regions is not importance but **where to dig, in what order, for anything
  to surface**, and that lives in each region's screening procedure. Geography is a per-round
  choice, not a filter. **Where a region carries a structural precondition** (an offshore USD
  structure, for instance), a candidate that fails it is not listed at all. That constraint is not
  a burden but a search key: holding companies, fund-side investors and regulatory registrations
  are public records, so narrowing makes the search easier.
- **Region-specific structural risks are made explicit:** in SEA, the Singapore flip (place of
  incorporation ≠ place of operations; confirm substance in the registry); where a USD structure
  is required, passing that screen is **a condition of being listed at all.**
- **The `[JUDGMENT]` marker:** the points a human has to decide are embedded in the source data
  itself. The agent assembles the evidence and does not conclude.
- **The candidate output schema was extended** — country of operations separated from jurisdiction
  of incorporation, round currency, thesis tags (A/B/C/D) and a thesis score, source layer,
  structural flags, red flags, next action. Sourcing now speaks **the same language** as the
  hypothesis coordinates.
- **A weekly routine, and recorded cuts:** sourcing is a routine, not an event. Cut companies are
  recorded with their reasons — when one takes off six months later, that is how a screening error
  becomes learnable.

### Sourcing — what you are hunting determines where you look
The initial implementation had **no source list at all.** `deal-sourcer` was given a web search
tool and "sweep broadly within the scope", and not one line about where to sweep. Opening the first
real sweep (nine candidates) showed **zero URLs**, and nine passes against zero cuts — which means
not a wide sweep that filtered, but a few finds and a stop.

The deeper problem was that **the discovery path and the pass bar pointed in opposite
directions.** This system's threshold is barrier-to-entry (patents, papers, reproduction
difficulty), but discovery was general web search — that is, funding coverage. If only companies
that got written about are visible, the "barrier-to-entry threshold" actually operates as a
**"did they get PR?" filter.** The design's own caution that *"consensus vs. contrarian is only a
difference in exposure"* collapses exactly here.

How it was fixed:

- **One criterion for what makes a channel good** — *does it appear before the press, or does the
  press never cover it at all?* Sorted on that, the ranking inverts: papers and conferences (1–3
  years early) → patents, tech transfer and open source (6 months–2 years) → hiring (3–12 months)
  → approvals and procurement → government programmes → … → **the press (slowest).** The press is
  not a discovery channel; it goes last, for cross-checking.
- **Channels were mapped onto the hypothesis coordinates.** Hunting B1 (technical advantage) and
  hunting C5 (regulatory moat) means looking in different places. `sourcing.py sources --edge B1
  --geo korea us` reorders the channels to match what is being hunted. That is why `/source` now
  asks not only for industry and region but **what you are hunting** — sourcing is connected to
  the hypothesis.
- **Concrete per-country sources** were added (Korea, USA, Europe, Japan, Israel, India, SEA,
  China, plus the global always-on layers). Different channels are strong in different countries —
  SEC Form D, SBIR and FCC ID in the USA; Companies House in the UK; Start-Up Nation Central in
  Israel; the "little giants" lists in China.
- **Demos and talks became a first-class channel.** For hardware and robotics, a two-minute video
  decides faster than twenty pages of patent, and a university lab's channel surfaces before the
  spin-out does. But the agent cannot read a video's content, so **the link goes into the brief for
  the decider to watch.**
- **Traceability:** every candidate records `Found via` (which channel produced it). The round log
  accumulates the channels swept and **how many companies were seen.** With only the pass count,
  coverage is unknowable.

The list is `sourcing/sources.json` and the decider edits it — an outlet or a YouTube channel you
read often belongs at the top. URLs and institutions change, so when something stops resolving,
substitute on the spot and fix the file.

### What the sweep cannot reach — access as a field, not prose
Across consecutive rounds, the same layers kept being lost — accelerator batches, patent
registries, revenue databases — because "blocked" was buried inside a `use` string instead of
being a field. In one region this quietly halved the first step of its screening procedure, and
discovery fell back onto the press layer.

So every source now carries an **`access`** field: `agent` (an agent can use it), `partial`
(reachable but degraded) or `human` (closed to agents). Two things follow:

- `sourcing.py sources` prints the marker per source, plus a per-region "not reachable by an
  agent" block. A procedure that cannot run is visible **before** the sweep, not after.
- `sourcing.py handoff` emits the **human-only checklist** at the end of a round, earliest layer
  first, each line naming the source, what to look up, and which candidates it would resolve. It
  appends to the round file and is carried into the web view.

This does not solve the access problem — the bottleneck is verification access, not discovery.
It makes the gap explicit. A round that silently defers ten lookups has converted "unverified"
into "verified" without telling anyone.

### The hypothesis — redesigned around knowing nothing
The initial `/hypothesis` asked for **one paragraph** on "why this is a deal." But the premise at
that moment is "we know almost nothing about the company." Demanding conviction from someone who
has none produces one of two things: invention, or avoidance. In practice, one early deal's
hypothesis contained the author's own line: **"honestly, I have no secret here."** That is the
result of demanding an angle that does not exist.

The structure changed. **You place the kind of bet as a coordinate, not a conviction.**

There are four axes, and **it is a combination, not a single pick.** A deal usually holds several:

| Axis | What it asks | Hypotheses |
|---|---|---|
| **A** | when it wins (timing) | technical inflection · regulatory and policy inflection · behavioural and demand inflection |
| **B** | why it wins (the early edge) | technical advantage · cost-structure break · distribution advantage · model innovation · new category |
| **C** | why it **keeps** winning (moat) | network · data compounding · switching costs · scale · regulation · counter-positioning · brand |
| **D** | who and how (meta) | founder-market fit · picks and shovels · contrarian |

**Separating B from C is the core of this structure.** Every B is a claim about "why it wins
**now**", not "why it **keeps** winning." Edge with no moat means being copied the moment you win.
A good deal has both. (The first version mixed "technical barrier" and "compounding moat" at the
same level, but those answer different questions.)

Design elements:

- Each hypothesis carries **a killer question, not a checklist** — the condition under which it
  does not hold. For example, A requires **naming a date** ("X shipped in 2023 and cut cost by
  90%"). If no date can be named, that is post-hoc justification rather than timing, so A comes
  out.
- Placing the coordinates automatically catches **structural gaps** — B without C, C without B, an
  A with no date, a moat with only a benefit or only a barrier, an empty D. Proceeding with a gap
  is legitimate, but the gap is recorded in the hypothesis document.
- **C6 counter-positioning and D3 contrarian were separated.** C6 is the claim that an incumbent
  structurally cannot follow because of its own revenue model (Netflix vs. Blockbuster); D3 is the
  claim that market consensus is wrong. C6 is the one direction of moat in which a startup beats
  an incumbent, so it is always kept separate.
- **D3 is a meta condition, not an independent theme.** It switches on when any of the hypotheses
  above is non-consensus (a consensus good deal is already expensive).
- Each hypothesis also carries **which research axis to push hardest** (its probe).
- At the end, pick the one **"that ends the deal if it is wrong."** `/research` digs hardest at
  that assumption, and if the evidence cannot be found it is **reported plainly, without a
  conclusion** (good work elsewhere does not offset it).
- **The coordinates are a frame, not a conclusion.** The killer questions are candidates; the ones
  that do not apply have to be deleted and the rest rewritten in this company's terms before it is
  the decider's hypothesis. Verifying an untouched list tells you nothing. Nor does the agent pick
  which coordinates are right — it proposes candidates and stops.
- **"My angle" was downgraded to optional.** Leave it empty if there is none. It may appear once
  the research comes back, or never, and a missing angle does not block the deal.

The list is `system/hypothesis-themes.json`, the tool is `system/scripts/themes.py`, and both are
editable.

A side effect is that the hypothesis became **the research's aim point.** It used to be only
"the thing to pressure-test"; now the theme's probe axis and the assumption the decider marked as
critical are passed straight to the modules.

### The research procedure — not write-and-done, but review and exchange
The original flow had each module **write one draft and hand it straight over.** Mistakes the
author could have caught themselves landed on the PM and the verifier, and the PM had to integrate
what it received with no opportunity to have it fixed. In a consulting-team model that is
unnatural — a module leader does not put an unreviewed draft on the PM's desk.

The procedure was split into four:

1. **The module writes** — four axes in parallel, neutral research + audit trail.
2. **The author reviews their own work** — eight checks before submitting (each figure's source,
   assumptions and calculation; footnotes 1:1; judgement slots preserved; self-reported vs.
   independent classification; MOU / LOI / pilot / paying distinguished; failures to read a
   document; conflicts with the hypothesis; assertions without evidence). The result is **left in
   the file** as a `### Self-review` block — without it there is no way to confirm a review
   happened.
3. **The PM takes it and requests revisions** (`MODE=review` → `pm-review.md`). One pass back
   before integration. **Only the modules that were flagged** run again. A request must be
   concrete, and **a slot that is empty for want of evidence is never sent back** — asking again
   will not produce it, and pressure makes an agent invent the evidence that is not there.
4. **The PM integrates** (`MODE=integrate`). The document records what changed in the round-trip
   and what a module **refused to change, and why.**

The round-trip happens **once.** A BLOCKER that survives it is a finding for the decider, not a
reason to loop again. An unbounded loop produces cost, not quality.

### The mid-round briefing — visibility without adding a gate
The original design put the gate in **one place only**: the submission of the integration
("divergences in a batch — avoid a review bottleneck"). That judgement stands. The problem was
that the decider first saw the module output **in the integration.** By then it had been through
self-review, verification, revision and integration, and had been mixed with the other axes — so
discovering that the aim was wrong meant re-running a whole round. This happened in practice: a
market module measured the total market size when the deal's real question was a set of
fragmented niches, and that was exactly the cost.

So **one notification** was inserted right after the modules submit. It is not an approval gate:
- 3–4 lines per axis (what it caught / its weakest point / where it diverges from the hypothesis /
  what self-review could not fix).
- **It does not stop.** If the decider reads it and intervenes, it stops then.
- **It contains no verdict.** A summary that says which axis looks promising has already anchored
  the judgement.
- The modules' return-note format was fixed so the briefing looks the same every round.

The position was chosen for one reason: verification and revision costs stack the further you go,
so that is **the cheapest moment to turn the round around.**

`pm-lead` has no `Task` tool and cannot re-invoke the modules itself. So the `/research` command
orchestrates the round-trip and the PM **leaves its requests as files** — a design forced by a
constraint, but with the side benefit that the round-trip record stays in the repository.

Also, **the PM owns the draft (`/draft`) too.** The original design said "research and drafting are
both owned by the PM–module layer", and the implementation had dropped that. Having the layer that
made the material write it up is what stops the draft from drifting beyond what the research
supports.

### Verification separated from research — research-verifier
- Previously the four modules each researched and each wrote their own audit trail. That is
  **self-reporting**, with exactly one checker (the PM, and only while also integrating).
- **research-verifier** goes between research and integration. It independently examines
  cross-module number conflicts, citation integrity, recomputed arithmetic, self-report vs.
  independent misclassification, MOU / LOI / pilot / paying conflation, and disconfirming checks
  nobody ran. **It makes no judgement** — the anti-anchoring principle stands.
- The PM cannot pass a verifier BLOCKER over quietly. It goes into the integration as a "caught in
  verification" block.

### The judgement stage separated from the session
- A round leaves 20–25 open judgements. Trying to collect them in one sitting was where the
  pipeline actually stalled.
- Split in three: `03-integrated.md` (the research record, judgement slots empty, **immutable**) →
  `04-conclusions.md` (the decider's checklist, **filled across sessions**) → `05-concluded.md`
  (the merge).
- **A blank is a valid state.** Everything must be filled before the next stage. A forced
  judgement is much worse.

### Rewinding is conservative
- Rounds are real: research output goes to `02-research/r<N>/`. A rewind increments the round and
  **the previous one stays.**
- Artifacts superseded by a rewind are not deleted but moved to `archive/r<N>-<time>/` — that
  version is what the earlier judgement was based on.
- `/route research` bumps the hypothesis version and **parks the deal back at the hypothesis
  gate.** The moment research reopens is the moment to reconsider the hypothesis, and that
  decision is the decider's.

### Gate enforcement, two layers deep
- `route` only moves **backwards** (whitelist + direction check). There used to be a hole where
  one line — `route <deal> BUILT` — approved every gate at once.
- A PreToolUse hook (`system/scripts/gate_hook.py`) blocks writes to stage artifacts that did not
  come through a command. "The gate is enforced by code" became an actual lock rather than a norm.

### Sourcing scope — chosen per round, not fixed
- **Industries are not fixed to one.** Several stay open, and at the start of sourcing you decide
  "where to look first this time" (e.g. robotics / Korea).
- `sourcing/menu.json` holds the major industries of the current startup and VC landscape plus
  free text, the region list, and the stage default. `/source` shows that menu and the decider
  picks that round's scope. The menu is editable.
- `sourcing/scope.json` changed character: **a record of the last round, not a locked default.** It
  appears for reference and is not inherited unless mentioned. Previously nobody wrote back to it,
  so the stored value and the actual sweep had drifted apart.
- Each round creates `sourcing/rounds/<date>-r<N>.md` and **records that round's scope in the file
  itself.** `sourcing/log.md` accumulates the pass and cut counts.

### The entry point — `/start`
- Opening a session asks first: **start from sourcing / already have a company / resume a deal in
  progress.**
- If there is already a company, **sourcing is skipped.** Take the name, create the deal, go
  straight to the hypothesis. With no sourcing brief, `00-brief.md` is empty, and **the agent does
  not invent company information to fill it** — that is the research stage's job.
- If a deal is in progress, its state is shown before a new one is opened.

### Version control
- The repository is managed with git. A system that accumulates judgement history cannot be
  without an undo.
- Data rooms (`deals/*/input/`) and large reference material are not tracked.

### Repository layout — the root holds only what tells you what this is
- Settings, docs, code, deal output and external material used to be mixed in the root; they are
  now split by nature: `system/docs/` (rationale and specs) · `sourcing/` (menu, scope, rounds) ·
  `system/examples/` (the synthetic example) · `reference/` (external material, untracked).
- **The synthetic example was separated from the deals.** With `sample-deal` inside `deals/`, a
  company that does not exist showed up in the deal list as if it were in progress. Moved to
  `system/examples/`, it drops out of the list.
- Test deals use the `_` prefix convention, which drops them from both `.gitignore` and the deal
  list.
- The file numbers inside a deal folder were **aligned with the pipeline order** (the bolted-on
  `03b` / `03c` numbering removed): `03-integrated` → `04-conclusions` → `05-concluded` →
  `06-memo` → `07-roundtable`. The number alone tells you which stage produced it.

### The end of a deal — closing is a state, not a folder
- Because the pipeline only ended at BUILT, **there was no way to close a deal that was passed
  on.** Most deals end long before a memo exists, and those deals stayed "in progress" forever.
- `STATE.json` carries a `disposition` (invest / track / pass + reason + the stage at closing).
  `/close` works **at any stage** and `reopen` reverses it.
- The folders are not split into `active/` and `closed/`. That would force every script to search
  two paths and break links into archived deals. One path (`deals/<slug>`); only the state
  changes.

---

## 7. Second revision — from one person's repository to a tool a team can use

The system worked, but it was welded to one person. Three things were welded on:

### The decider's role, abstracted
One name appeared 844 times across 94 files, including inside machine-parsed markers
(`[<name> to conclude]`, `**<name>:**`). A second partner could not use the repository without a
find-and-replace that would also break the scripts.

- The markers became a fixed token: **`[DECIDER to conclude]`, `[DECIDER to rank]`,
  `**DECIDER:**`.** The token is machine-facing and is never translated or renamed.
- Who that is comes from `config.json` (`decider.name`, `decider.role`). Everything the human
  reads uses the name; everything a script parses uses the token.
- The prose in every prompt says "the decider", not a name.

A placeholder may now also carry a short hint — `[DECIDER to conclude — oxygen vs. painkiller]` —
and the hint travels into the checklist's context and is replaced along with the marker.

### Language separated from the system prompts
The prompts were written in Korean, which coupled three unrelated things: the language the system
*thinks* in, the language the decider is *spoken to* in, and the language the artifacts are
*written* in.

- The prompts are English. The output languages are three independent settings:
  `language.conversation` (how the agent talks to the decider), `language.artifacts` (the body of
  deal outputs — what an IC reads), `language.briefs` (sourcing briefs and agent-to-agent notes).
- **Source language is deliberately not configurable.** Research reads each source in the language
  it was published in. Translating a Korean filing or a Japanese government programme before
  reading it throws away precisely the edge that a regional playbook exists to provide.

### One source of truth for the prompts
`CLAUDE.md` and `AGENTS.md` were hand-maintained copies that differed by one line, and five
commands existed for one runtime and not another — a direct violation of the repository's own rule
against writing the same thing twice.

- Everything an agent reads is authored once under `prompts/` and generated:
  `prompts/RULES.md` → `CLAUDE.md`, `AGENTS.md`; `prompts/commands/<n>.md` →
  `.claude/commands/`, `.agents/skills/`; `prompts/agents/<n>.md` → `.claude/agents/`,
  `.codex/agents/`.
- `sync_runtimes.py --check` exits non-zero when a generated file is stale, so CI can hold the
  line.
- The generated trees carry a "generated — do not edit" README. Editing a generated file is the
  one reliable way to break the repository.

### The bar was abstracted last, and it was the part that mattered

Abstracting the decider's *name* turned out to be the easy half. The repository still shipped one
fund's **thesis** as its default: the stage filter, the region list, and a China-specific
structural gate presented as a feature of the system rather than a choice someone made. Clone it
and you would screen for months against a bar you had never agreed to — and because it was
invisible, nobody would know to argue with it.

Three changes:

- **`_provenance` on both config files.** While the state reads `shipped-default`,
  `sourcing.py profile` prints a warning on every round and `setup.py status` exits non-zero.
  Nothing is blocked: an unconfigured bar is a legitimate state, as long as it is a visible one.
  **Looking at a shipped value and keeping it is a real decision**, and it is recorded as one.
- **`china_constraint` became `region_preconditions`,** with nothing on by default. A precondition
  is something that must be true before a company in that region is investable *at all*,
  regardless of quality — it usually follows from the LP agreement, so it cannot be inherited.
  `enabled: null` means nobody has ruled, and that prints as `[ ? ] NOT DECIDED` rather than
  silently resolving to a yes.
- **`/init` and `setup.py`.** The agent walks the two files and writes through a script rather
  than hand-editing JSON. Every question offers "keep what is shipped" as an option.

A smaller lesson repeated itself here. Two preconditions encode rules that people screen on **from
memory and get wrong** — Indonesia's negative investment list was replaced by a Positive
Investment List in 2021, and the Philippine negative list is re-reviewed every two years. Screening
on the retired version does not produce a visible error; it silently cuts companies that are
investable. So those entries carry a `_caution` that prints whether the gate is on or off. (The
first draft of this work got the Indonesian rule wrong in exactly that way.)

### Southeast Asia stopped being one region

SEA had been modelled as a single entry, with its own `character` field admitting that this was
the largest gap in the file. The admission was accurate and useless: a region entry that says
"this is really six markets" still gets swept as one, and a sweep of "SEA" returns six Singapore
holding companies and no information, because the holdco layer is the only thing the six actually
share.

It is now seven entries — Singapore, Indonesia, Vietnam, Thailand, Malaysia, the Philippines, and
a cross-border layer whose **first screening step is to send you to a country.** What the split
bought, concretely:

- **Thailand has free audited financials.** DBD DataWarehouse+ publishes balance sheet, income
  statement and ratios for any company that has filed, at no cost and with no account. Traction
  verification is the region's bottleneck, and in one of the six markets it is already solved —
  invisible while the region was one entry.
- **Vietnam has to be read in two jurisdictions.** The engineering team is in the national business
  registry; the cap table is in ACRA. Either one alone gives a false picture.
- **The Philippines has a carve-out most funds do not know about.** An endorsement under the
  Innovative Startup Act permits 100% foreign ownership — so the endorsement register is
  simultaneously an ownership answer and a public list of vetted startups, i.e. a discovery
  channel.
- **Malaysia's agencies are easy to confuse.** MaGIC merged into MRANTI, not MDEC; MYStartup sits
  with Cradle. Citing the wrong agency wastes a round, so the entry says so explicitly.
- **Singapore does two unrelated jobs** — a market to source in, and the registry you check
  everyone else's structure against. That is why ACRA appears in every country's procedure.

Government programme names move with budget cycles, so sources that could not be verified when
written carry a new **`confidence`** field. It prints wherever the source is read, in both
`sourcing.py sources` and the handoff checklist. This is the lesson `access` already taught: a
caveat buried in a prose field is a caveat nobody acts on.

### Two things the menu and the allowlist taught

Both of these are the same failure in different clothes: a list that enumerates things by name,
maintained by hand, next to the thing it is supposed to describe.

**`.claude/settings.json` is the only file under `.claude/` that is not generated**, and correctly
so — it holds the user's own permission choices. But its allowlist names every pipeline script, so
a newly added script silently drops off it and costs an approval prompt on every run. `setup.py`
and `sync_runtimes.py` both went missing exactly that way, and nothing noticed until someone
counted.

The fix is not to generate the file (it is the user's, and "I chose not to allowlist that" is a
legitimate state). `sync_runtimes.py` now **audits** it read-only: it lists the runnable scripts —
those with a `__main__`, so the library is excluded — reports which are absent from the allowlist
with the exact line to paste, and reports allowlist entries whose script no longer exists. It never
edits the file and never changes the exit code. The drift is allowed; being invisible is not.

**The sourcing menu hands its own labels back to `--geo`.** `menu.json` carries a parenthetical
hint for the human reading the menu — "China (confirmed USD structures only)" — and the region
resolver did not strip it, so three of fifteen menu entries failed with "unknown region". Two were
pre-existing; the third arrived with the Southeast Asia split. The resolver now ignores a
parenthetical when matching.

The same test surfaced a second bug: `Global (region-agnostic)` is not a region and never was, but
it was being treated as a lookup failure. It now resolves to a sentinel meaning "the always-on
layers are the answer" — and that had to be kept distinct from **no `--geo` at all**, which means
every region. Conflating them made a request for the global layers print all fourteen region
playbooks, which is the opposite of what was asked.

The general lesson, for the third time in this repository: a hand-maintained list that duplicates
something the code already knows will drift, and it will drift silently. Either generate it or
audit it.

### The gate was not actually enforced

"The gates are enforced in code" was the repository's own §3, and for `reached` it was false.
`cmd_reached` checked one thing — that the target is at most one step forward — and nothing about
whether the current gate had been approved. A bare loop of `gate.py reached` walked a deal from
SELECTED to BUILT with zero approvals.

It held in practice only because every slash command happens to begin with `check --need`. That is
a convention in a prompt, which is exactly the class of guarantee this system is supposed to not
rely on. The state machine now refuses to advance past an unapproved gate; re-producing the
*current* stage stays open, because that is how a module re-run overwrites its own output.

Three related holes closed with it:

- **`STATE.json` was in the hook's `ALWAYS_ALLOW`.** The one file that must never be hand-written
  was explicitly permitted — and editing it forges every approval at once, since it holds the stage
  and the gates. Now denied outright, for Write/Edit and for obvious Bash redirections at it. The
  Bash side is honestly a speed bump: a shell cannot be sandboxed by string inspection, and the
  docstring says so rather than implying a boundary.
- **`gate.py` was allowlisted as one wildcard.** `Bash(python3 .../gate.py:*)` covered `approve`
  and `route` along with the read-only subcommands, so approval was silent. The allowlist now names
  the safe subcommands individually and leaves `approve`, `route`, `close` and `reopen` off, so each
  asks. The generated `.claude/README.md` says not to "fix" this by restoring the wildcard.
- **`approved_by` was a hardcoded personal name** in three places. Reading `config.decider` was the
  point of the role abstraction, and these had been missed.

And the invariants are now pinned: `system/tests/test_gates.py`, stdlib unittest, each test against
a throwaway repository root. Reverting either the approval guard or the route direction check makes
it fail, which was checked rather than assumed.

**An optional stronger form of the same rule.** `gates.require_tty_approval` in `config.json` makes
`gate.py approve` read a confirmation from `/dev/tty` and refuse when there is none. An agent
harness gives its subprocess no terminal, so approval becomes something only a person at a shell
can do. It is off unless chosen, because the cost is real — you can no longer approve by asking the
agent to run `/approve` — and that trade-off is the decider's to make, not a default to impose.

Writing it surfaced one more latent trap: `load_config()` rebuilt its result from a whitelist of
known keys, so `gates` read back as absent and the feature looked broken rather than misread. It
now normalises the sections it knows and carries everything else through.

### A closed deal was the end of the record

`/close` recorded invest / track / pass with a reason, and nothing ever looked at it again. So the
sourcing bar and the hypothesis coordinates could never be corrected by contact with reality: the
same screen kept producing the same misses and nobody found out.

`followup.py` plus `/followup` reopens a closed deal after a horizon (180 days by default), puts
**what was decided, at which stage, and why** next to what actually happened, and keeps the record.
`log` prints a cross-tab of decision against outcome and, if the decider fills it in, which
hypothesis axis keeps being misread.

The design constraint that shaped the whole file: **it computes no hit rate.** "We passed and they
raised" is not automatically a miss — price, stage, ownership and fund fit are all legitimate
reasons to pass a company that raises well. A tool that counts rounds-missed would bend the screen
toward whatever is already raising, which is consensus-chasing and precisely what the
L1-is-always-late rule exists to prevent. So the outcome is recorded with a date and a source, and
the *lesson* is the decider's sentence or is blank. Blank is valid: plenty of outcomes teach
nothing.

What it does not cover: **sourcing cuts.** A company cut at sourcing never became a deal and has no
`STATE.json`; its name and cut reason sit in a markdown round file. Making those followable needs a
parseable cut record in the round files, and that is the larger half of the learning loop.

---

## Open questions / next up
- The minimum evidence bar for an early company with almost no public record.
- How to reduce the burden of reading a `03-integrated.md` that grows with every round.
- Whether to feed the roundtable's challenges automatically into the next round's research
  instructions (currently the decider routes manually).
- **Laos, Cambodia and Myanmar have no playbook**, and the SEA cross-border entry does not stand
  in for them.
- **Keeping the per-country playbooks current.** Registries are stable; government programme names
  are not. The `confidence` field marks what was unverified when written, but nothing re-checks it
  on a schedule.
