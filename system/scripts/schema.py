"""schema.py — what an agent is allowed to write, enforced in code.

The principle "the AI gathers facts, the person judges" used to be enforced by
prompts plus a Claude Code hook. A desktop app will not have that hook, so the
rules that matter are checked here, by every script that reads or renders agent
output:

  * No verdicts. Keys such as `score`, `rank`, `verdict`, `recommendation` or
    `fit` may not appear anywhere in agent output (companies, coverage, evidence).
  * `decider` is null in evidence.json. The person's calls live only in
    decider.json, which agent-facing scripts never write.
  * Every evidence item carries a grade and a source; refs are unique and never
    renumbered (a ref is `<criterion>-<n>`).
  * A discover cut must name an ENABLED hard filter (or a mechanical reason
    such as out-of-scope). "Weak edge" is a judgement, so it is not a cut —
    the company goes to the landscape and the person decides.

Each validator returns a list of problems: ("ERROR"|"WARN", message). Callers
refuse to proceed on any ERROR.
"""
import re

import core

GRADES = ("independent", "self-reported", "unverified")
TRACTION_KINDS = ("mou", "loi", "los", "pilot", "paying", "repeat-paying", "other")
LAYERS = ("L1", "L2", "L3", "L4", "always-on", "given")
VERIFIER = ("ok", "check", "blocker")
CALLS = ("fit", "no-fit", "unsure")
FILTER_KINDS = ("stage", "precondition", "custom")
MECHANICAL_CUTS = ("out-of-scope", "duplicate", "not-a-company", "defunct")
FILTER_STATUS = ("met", "not-met", "unknown")
NEXT_STEPS = ("dig", "hold", "pass")
LANES = ("money", "tech", "demand", "entity", "people", "offframe")

# Diligence areas an after-contact run also checks, beside the thesis: the company's own material
# usually carries them (a cap table, a licence, an incorporation). They hold evidence like a
# criterion, never a call, and their ids are reserved so a thesis cannot reuse them.
AREAS = ("REG", "CAP", "LEG")
# Facts for the investment memo, gathered after the person's calls (screener in memo mode). Like the
# diligence areas they hold evidence only — never a call or a lean — on any run.
MEMO_AREAS = ("MPROB", "MPROD", "MMKT", "MBIZ", "MTEAM", "MCOMP", "MRND", "MEXIT")
NO_CALL = AREAS + MEMO_AREAS

# Lenses. Three characters inspired by investors' public thinking — simulated, never
# quoted — and one role (the devil's advocate). None of them enter evidence.json.
PERSONAS = {
    # Not a person: a role. The strongest case against, built only from the cell.
    "skeptic": {"name": "Devil's advocate", "lens": "the strongest case against, and what would have to be true"},
    "graham": {"name": "P. Graham", "lens": "founders, product, speed of improvement"},
    "gurley": {"name": "B. Gurly", "lens": "unit economics, market structure, price, downside"},
    "horowitz": {"name": "B. Horowitz", "lens": "size of the outcome, why now, the non-consensus bet"},
}

# Verdict-shaped keys. Their presence anywhere in agent output is an error,
# whatever the value: a score of null still invites a column called "score".
FORBIDDEN_KEYS = {
    "score", "scores", "rating", "ratings", "rank", "ranking", "verdict",
    "recommendation", "recommend", "fit", "fit_score", "overall", "conclusion",
    "attractiveness", "priority_score", "total",
}

# Phrases that read as a conclusion inside a claim. Warnings only — a claim may
# legitimately quote a source that says "best-in-class".
LEAN_PHRASES = (
    "we recommend", "strong candidate", "attractive investment", "compelling",
    "should invest", "clear winner", "best positioned", "overall,",
)

REF_RE = re.compile(r"^([A-Za-z][A-Za-z0-9]*)-(\d+)$")


def errors(problems):
    return [m for lvl, m in problems if lvl == "ERROR"]


def _walk_keys(obj, path=""):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k, path + "/" + str(k)
            for x in _walk_keys(v, path + "/" + str(k)):
                yield x
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            for x in _walk_keys(v, "%s[%d]" % (path, i)):
                yield x


def no_verdict_keys(obj, label):
    out = []
    for k, where in _walk_keys(obj):
        if str(k).lower() in FORBIDDEN_KEYS:
            out.append(("ERROR", "%s: verdict-shaped key %r at %s — agents do not score, rank "
                                 "or recommend. Remove it." % (label, k, where)))
    return out


def _lean(text, where):
    low = (text or "").lower()
    return [("WARN", "%s reads like a conclusion (%r). Keep claims to what the source says."
             % (where, p)) for p in LEAN_PHRASES if p in low]


# ── thesis ───────────────────────────────────────────────────────────────────

def load_themes():
    data = core.read_json(core.THEMES_PATH, default={"axes": []})
    ids = {}
    for ax in data.get("axes", []):
        for h in ax.get("hypotheses", []):
            ids[h["id"]] = (ax, h)
    return ids


def validate_thesis(th):
    p = []
    if not isinstance(th, dict):
        return [("ERROR", "thesis is not an object")]
    if not th.get("name"):
        p.append(("ERROR", "thesis has no name"))
    themes = load_themes()

    seen = set()
    for f in th.get("hard_filters") or []:
        fid = f.get("id")
        if not fid:
            p.append(("ERROR", "hard filter without an id"))
            continue
        if fid in seen:
            p.append(("ERROR", "duplicate hard filter id %r" % fid))
        seen.add(fid)
        if f.get("kind") not in FILTER_KINDS:
            p.append(("ERROR", "hard filter %r: kind must be one of %s" % (fid, ", ".join(FILTER_KINDS))))
        if f.get("enabled") not in (True, False, None):
            p.append(("ERROR", "hard filter %r: enabled must be true, false or null" % fid))
        if f.get("kind") == "stage" and not f.get("allowed"):
            p.append(("ERROR", "stage filter %r needs an `allowed` list" % fid))
        if f.get("kind") == "precondition" and not f.get("region"):
            p.append(("ERROR", "precondition %r needs a `region`" % fid))
        if f.get("enabled") is None:
            p.append(("WARN", "hard filter %r is NOT DECIDED — it is not applied, and that is a "
                              "choice nobody made." % fid))

    for h in th.get("hunt") or []:
        if h.upper() not in themes:
            p.append(("WARN", "hunt coordinate %r is not in hypothesis-themes.json" % h))

    regions = th.get("regions")
    if regions is not None:
        if not isinstance(regions, dict) or any(v not in (True, False, None) for v in regions.values()):
            p.append(("ERROR", "regions must map a region id to true (include), false (exclude) or null"))

    sids, rounds = set(), {}
    for b in th.get("stages") or []:
        if not b.get("id"):
            p.append(("ERROR", "stage bundle without an id"))
            continue
        if b["id"] in sids:
            p.append(("ERROR", "duplicate stage bundle %r" % b["id"]))
        sids.add(b["id"])
        if not b.get("rounds"):
            p.append(("ERROR", "stage bundle %r lists no rounds" % b["id"]))
        for r in b.get("rounds") or []:
            k = "".join(ch for ch in r.lower() if ch.isalnum() or ch == "+")
            if k in rounds and rounds[k] != b["id"]:
                p.append(("ERROR", "round %r is in two stage bundles (%s, %s) — a company must "
                                   "land in one" % (r, rounds[k], b["id"])))
            rounds[k] = b["id"]

    cids = set()
    for c in th.get("criteria") or []:
        cid = c.get("id")
        if not cid or not REF_RE.match(cid + "-1"):
            p.append(("ERROR", "criterion id %r must be letters/digits, starting with a letter" % cid))
            continue
        if cid in cids:
            p.append(("ERROR", "duplicate criterion id %r" % cid))
        if cid in NO_CALL:
            p.append(("ERROR", "criterion id %r is reserved for the diligence and memo areas (%s)"
                      % (cid, ", ".join(NO_CALL))))
        cids.add(cid)
        coord = (c.get("coordinate") or "").upper()
        if coord and coord != "OTHER" and coord not in themes:
            p.append(("WARN", "criterion %r: coordinate %r is not in the menu" % (cid, coord)))
        if not c.get("label"):
            p.append(("ERROR", "criterion %r has no label" % cid))
        if c.get("where") not in (None, "", "public", "founder", "both"):
            p.append(("ERROR", "criterion %r: where must be public, founder or both" % cid))
        bad = [x for x in (c.get("stages") or []) if x not in sids]
        if bad:
            p.append(("ERROR", "criterion %r: stages %s are not stage bundles in this thesis"
                      % (cid, ", ".join(bad))))
        if not isinstance(c.get("look_for", ""), (str, dict)):
            p.append(("ERROR", "criterion %r: look_for must be text or {stage: text}" % cid))
        for side in ("evidence_for", "evidence_against"):
            if not (c.get(side) or "").strip():
                p.append(("WARN", "criterion %r: `%s` is unwritten. Until the person writes what "
                                  "would count, it is a template, not their thesis." % (cid, side)))
    if not cids:
        p.append(("WARN", "thesis has no criteria — evaluate has no columns to fill."))
    p += no_verdict_keys({k: v for k, v in th.items() if k != "_provenance"}, "thesis")
    return p


def enabled_filters(th):
    return [f for f in th.get("hard_filters") or [] if f.get("enabled") is True]


def undecided_filters(th):
    return [f for f in th.get("hard_filters") or [] if f.get("enabled") is None]


# ── companies ────────────────────────────────────────────────────────────────

def validate_companies(doc):
    p = []
    items = doc.get("companies") if isinstance(doc, dict) else None
    if not isinstance(items, list):
        return [("ERROR", "companies.json must hold {\"companies\": [...]}")]
    slugs = set()
    for i, c in enumerate(items):
        where = "companies[%d]" % i
        s = c.get("slug")
        if not s or core.slugify(s) != s:
            p.append(("ERROR", "%s: slug %r must be lowercase-hyphenated" % (where, s)))
        elif s in slugs:
            p.append(("ERROR", "%s: duplicate slug %r" % (where, s)))
        slugs.add(s)
        if not c.get("name"):
            p.append(("ERROR", "%s: no name" % where))
        for ln in c.get("lanes") or []:
            if ln not in LANES:
                p.append(("ERROR", "%s: unknown lane %r" % (where, ln)))
        fv = c.get("found_via") or {}
        if fv and fv.get("layer") not in LAYERS:
            p.append(("ERROR", "%s: found_via.layer must be one of %s" % (where, ", ".join(LAYERS))))
        for j, t in enumerate(c.get("traction") or []):
            tw = "%s.traction[%d]" % (where, j)
            if t.get("grade") not in GRADES:
                p.append(("ERROR", "%s: grade must be one of %s" % (tw, ", ".join(GRADES))))
            if t.get("kind") not in TRACTION_KINDS:
                p.append(("ERROR", "%s: kind must be one of %s — an MOU is not a paying customer"
                                   % (tw, ", ".join(TRACTION_KINDS))))
            if not t.get("source"):
                p.append(("ERROR", "%s: no source" % tw))
        for field in ("one_line", "what_they_do"):
            p += _lean(c.get(field), "%s.%s" % (where, field))
        sg = c.get("segment")
        if sg is not None and (not isinstance(sg, str) or len(sg) > 40):
            p.append(("ERROR", "%s: segment is a short label of the space it works in (40 chars max)"
                               % where))
        else:
            p += _lean(sg, "%s.segment" % where)
    p += no_verdict_keys(doc, "companies.json")
    return p


# ── coverage (discover) ──────────────────────────────────────────────────────

def validate_coverage(cov, thesis):
    p = []
    if not isinstance(cov, dict):
        return [("ERROR", "coverage.json must be an object")]
    ok_ids = {f["id"] for f in enabled_filters(thesis)}
    undecided = {f["id"] for f in undecided_filters(thesis)}
    off = {f["id"] for f in thesis.get("hard_filters") or [] if f.get("enabled") is False}
    for i, c in enumerate(cov.get("cuts") or []):
        where = "cuts[%d] (%s)" % (i, c.get("name") or "?")
        fid = c.get("filter_id")
        if fid in ok_ids or fid in MECHANICAL_CUTS:
            pass
        elif fid in undecided:
            p.append(("ERROR", "%s: filter %r is NOT DECIDED, so it cannot cut anything. "
                               "Keep the company and flag it." % (where, fid)))
        elif fid in off:
            p.append(("ERROR", "%s: filter %r is switched off in the thesis." % (where, fid)))
        else:
            p.append(("ERROR", "%s: filter_id %r is not an enabled hard filter or a mechanical "
                               "reason (%s). A quality judgement is not a cut — put the company "
                               "on the landscape and let the person decide."
                      % (where, fid, ", ".join(MECHANICAL_CUTS))))
        if not (c.get("reason") or "").strip():
            p.append(("ERROR", "%s: no reason" % where))
    for i, ch in enumerate(cov.get("channels") or []):
        if ch.get("status") not in ("swept", "partial", "unreachable", "skipped"):
            p.append(("ERROR", "channels[%d]: status must be swept/partial/unreachable/skipped" % i))
    if cov.get("seen") is None:
        p.append(("WARN", "coverage has no `seen` count — without it, coverage is unknowable."))
    p += no_verdict_keys(cov, "coverage.json")
    return p


# ── evidence (evaluate) ──────────────────────────────────────────────────────

def _item(it, where, criterion, refs):
    p = []
    if not (it.get("claim") or "").strip():
        p.append(("ERROR", "%s: empty claim" % where))
    if not (it.get("source") or "").strip():
        p.append(("ERROR", "%s: no source — a claim without a source does not enter the matrix"
                  % where))
    if it.get("grade") not in GRADES:
        p.append(("ERROR", "%s: grade must be one of %s" % (where, ", ".join(GRADES))))
    ref = it.get("ref") or ""
    m = REF_RE.match(ref)
    if not m:
        p.append(("ERROR", "%s: ref %r must look like %s-1" % (where, ref, criterion)))
    elif m.group(1) != criterion:
        p.append(("ERROR", "%s: ref %r belongs to another criterion" % (where, ref)))
    if ref in refs:
        p.append(("ERROR", "%s: duplicate ref %r" % (where, ref)))
    refs.add(ref)
    v = it.get("verifier")
    if v is not None and (not isinstance(v, dict) or v.get("status") not in VERIFIER):
        p.append(("ERROR", "%s: verifier.status must be one of %s" % (where, ", ".join(VERIFIER))))
    cf = it.get("confirms")
    if cf is not None and not (isinstance(cf, list) and all(isinstance(r, str) for r in cf)):
        p.append(("ERROR", "%s: confirms must be a list of refs" % where))
    p += _lean(it.get("claim"), where)
    return p


def refs_list(x):
    return [r for r in (x if isinstance(x, list) else []) if isinstance(r, str)]


def cell_items(cell):
    """(side, item) for every item in a cell, for and against."""
    for side in ("for", "against"):
        for it in (cell or {}).get(side) or []:
            if isinstance(it, dict):
                yield side, it


def _links(ev):
    """Cross-item links an agent writes, checked once every item is known: an independent item
    `confirms` the company's own claims; a gap is `answered_by` the company's material."""
    p, items = [], {}
    for cell in ev.get("cells") or []:
        for _, it in cell_items(cell):
            if it.get("ref"):
                items[(cell.get("company"), it["ref"])] = it
    for cell in ev.get("cells") or []:
        co = cell.get("company")
        where = "%s×%s" % (co, cell.get("criterion"))
        # a conflict marks a claim "sources differ" only when both sides are items of this company
        # (checks.claim_checks); anything else still shows, but changes no claim's state
        for j, c in enumerate(cell.get("conflicts") or []):
            for k in ("a", "b"):
                if not isinstance(c.get(k), str) or (co, c.get(k)) not in items:
                    p.append(("WARN", "%s.conflicts[%d].%s is not a ref of an item of this company"
                              % (where, j, k)))
        for _, it in cell_items(cell):
            cf = refs_list(it.get("confirms"))
            if cf and it.get("grade") != "independent":
                p.append(("ERROR", "%s %s: only an independent item can confirm a claim (this one is %s)"
                          % (where, it.get("ref"), it.get("grade"))))
            for r in cf:
                tgt = items.get((co, r))
                if tgt is None:
                    p.append(("ERROR", "%s %s confirms %r, which is not an item of this company"
                              % (where, it.get("ref"), r)))
                elif tgt.get("grade") != "self-reported":
                    p.append(("ERROR", "%s %s confirms %r, which is not a self-reported claim"
                              % (where, it.get("ref"), r)))
        for j, g in enumerate(cell.get("gaps") or []):
            ab = g.get("answered_by")
            if ab is None:
                continue
            if not isinstance(ab, str) or (co, ab) not in items:
                p.append(("ERROR", "%s.gaps[%d]: answered_by must be the ref of an item of this company"
                          % (where, j)))
            elif not str(items[(co, ab)].get("source") or "").startswith("input:"):
                p.append(("ERROR", "%s.gaps[%d]: answered_by points at %s, which is not from the company's "
                                   "material (input:)" % (where, j, ab)))
    return p, items


def _upside(ev, slugs, items):
    """The company's own stated ambition and what it rests on. The claim is theirs (sourced,
    self-reported); each condition says what would have to hold and points at the cells' refs."""
    p, seen = [], set()
    up = ev.get("upside")
    if up is None:
        return p
    if not isinstance(up, list):
        return [("ERROR", "upside must be a list, one entry per company")]
    for i, u in enumerate(up):
        where = "upside[%d]" % i
        if not isinstance(u, dict):
            p.append(("ERROR", "%s must be an object" % where))
            continue
        co = u.get("company")
        if co not in slugs:
            p.append(("ERROR", "%s: unknown company %r" % (where, co)))
        if co in seen:
            p.append(("ERROR", "%s: one entry per company" % where))
        seen.add(co)
        if not (u.get("claim") or "").strip():
            p.append(("ERROR", "%s: say what the company says it could become" % where))
        if not (u.get("source") or "").strip():
            p.append(("ERROR", "%s: no source — the ambition is the company's own words, so cite them" % where))
        if u.get("grade") not in (None, "self-reported"):
            p.append(("ERROR", "%s: the company's ambition is self-reported" % where))
        p += _lean(u.get("claim"), where + ".claim")
        conds = u.get("conditions")
        if not isinstance(conds, list) or not conds:
            p.append(("ERROR", "%s: list what would have to hold (conditions)" % where))
            continue
        for j, c in enumerate(conds):
            cw = "%s.conditions[%d]" % (where, j)
            if not isinstance(c, dict) or not (c.get("what") or "").strip():
                p.append(("ERROR", "%s: say what would have to hold" % cw))
                continue
            p += _lean(c.get("what"), cw)
            for r in refs_list(c.get("refs")):
                if (co, r) not in items:
                    p.append(("ERROR", "%s: ref %r is not an item of this company" % (cw, r)))
    return p


def validate_evidence(ev, thesis, companies):
    p = []
    if not isinstance(ev, dict) or not isinstance(ev.get("cells"), list):
        return [("ERROR", "evidence.json must hold {\"cells\": [...]}")]
    import thesis as T  # local: thesis imports schema
    crit = [c["id"] for c in thesis.get("criteria") or [] if c.get("id")]
    cols = crit + [a for a in NO_CALL if a not in crit]
    slugs = [c["slug"] for c in companies.get("companies") or [] if c.get("slug")]
    appl = T.applicable(thesis, companies.get("companies") or [])
    seen = set()
    refs_by_company = {}
    for i, cell in enumerate(ev["cells"]):
        co, cr = cell.get("company"), cell.get("criterion")
        where = "cells[%d] %s×%s" % (i, co, cr)
        if co not in slugs:
            p.append(("ERROR", "%s: unknown company" % where))
        if cr not in cols:
            p.append(("ERROR", "%s: unknown criterion (not in thesis %r)" % (where, thesis.get("name"))))
        elif cr in crit and co in appl and cr not in appl[co]["criteria"]:
            p.append(("WARN", "%s: this criterion is not part of the %s stage the company is "
                              "evaluated at — it will show as not applicable" % (where, appl[co]["stage"])))
        if (co, cr) in seen:
            p.append(("ERROR", "%s: duplicate cell" % where))
        seen.add((co, cr))
        if cell.get("decider") is not None:
            p.append(("ERROR", "%s: `decider` is not null. The person's call lives only in "
                               "decider.json; an agent never fills it." % where))
        refs = refs_by_company.setdefault(co, set())
        for side in ("for", "against"):
            for j, it in enumerate(cell.get(side) or []):
                p += _item(it, "%s.%s[%d]" % (where, side, j), cr, refs)
        for j, g in enumerate(cell.get("gaps") or []):
            if not (g.get("what") or "").strip():
                p.append(("ERROR", "%s.gaps[%d]: say what is missing" % (where, j)))
            if g.get("ask") is not None and not isinstance(g.get("ask"), str):
                p.append(("ERROR", "%s.gaps[%d]: ask must be a question in text" % (where, j)))
            else:
                p += _lean(g.get("ask"), "%s.gaps[%d].ask" % (where, j))
        for j, c in enumerate(cell.get("conflicts") or []):
            if not (c.get("what_each_measures") or "").strip():
                p.append(("ERROR", "%s.conflicts[%d]: say what each side measures — that is the "
                                   "finding, not a footnote" % (where, j)))
    lp, items = _links(ev)
    p += lp + _upside(ev, slugs, items)
    for f in ev.get("filters") or []:
        if f.get("status") not in FILTER_STATUS:
            p.append(("ERROR", "filters: %s/%s status must be met, not-met or unknown"
                      % (f.get("company"), f.get("filter_id"))))
    missing = [(co, cr) for co in slugs for cr in (appl.get(co) or {}).get("criteria", crit)
               if (co, cr) not in seen]
    if missing:
        p.append(("WARN", "%d cell(s) absent — they render as empty, which is a valid state: %s"
                  % (len(missing), ", ".join("%s×%s" % m for m in missing[:6])
                     + (" …" if len(missing) > 6 else ""))))
    p += no_verdict_keys(ev, "evidence.json")
    return p


# ── decider ──────────────────────────────────────────────────────────────────

# The person's own memo text per company, beside next / note / thesis (the report's memo sections).
MEMO_FIELDS = ("angle", "risks", "must", "exit", "conditions", "entry")


MAX_STARS = 3
CONFLICT_VIEWS = ("both", "a", "b")


def _marks(key, v):
    """The person's marks on a cell, beside the call: what drove it, the gap that would settle an
    unsure, whether a no-fit breaks the deal, which figure to go by. Theirs, like the call."""
    p = []
    d, g, b, w = v.get("drivers"), v.get("gap"), v.get("breaker"), v.get("views")
    if d is not None and (not isinstance(d, list) or not all(isinstance(x, str) for x in d)):
        p.append(("ERROR", "decider %s: drivers is a list of evidence refs" % key))
    if g is not None and (not isinstance(g, int) or isinstance(g, bool) or g < 0):
        p.append(("ERROR", "decider %s: gap is the index of a gap in the cell" % key))
    if b is not None and not isinstance(b, bool):
        p.append(("ERROR", "decider %s: breaker is true or false" % key))
    if w is not None and (not isinstance(w, dict) or not all(x in CONFLICT_VIEWS for x in w.values())):
        p.append(("ERROR", "decider %s: views map a conflict to one of %s" % (key, ", ".join(CONFLICT_VIEWS))))
    return p


def validate_decider(dec):
    p = []
    if not isinstance(dec, dict) or not isinstance(dec.get("cells", {}), dict):
        return [("ERROR", "decider.json must hold {\"cells\": {\"company::criterion\": {...}}}")]
    if not isinstance(dec.get("companies") or {}, dict):
        return [("ERROR", "decider companies must map a company slug to {next, thesis, note}")]
    for key, v in (dec.get("cells") or {}).items():
        if "::" not in key:
            p.append(("ERROR", "decider key %r must be company::criterion" % key))
        elif key.split("::", 1)[1] in NO_CALL and isinstance(v, dict) and v.get("call"):
            p.append(("ERROR", "decider %s: diligence checks take no call" % key))
        if not isinstance(v, dict):
            p.append(("ERROR", "decider %s: must be an object {call, note}" % key))
        elif v.get("call") not in CALLS + (None, ""):
            p.append(("ERROR", "decider %s: call must be one of %s" % (key, ", ".join(CALLS))))
        else:
            p += _marks(key, v)
    for slug, v in (dec.get("companies") or {}).items():
        if not isinstance(v, dict) or v.get("next") not in NEXT_STEPS + (None, ""):
            p.append(("ERROR", "decider companies.%s: next must be one of %s" % (slug, ", ".join(NEXT_STEPS))))
        elif not isinstance(v.get("thesis", ""), str) or not isinstance(v.get("note", ""), str):
            p.append(("ERROR", "decider companies.%s: thesis and note are the person's own text" % slug))
        elif not isinstance(v.get("memo") or {}, dict) or any(
                k not in MEMO_FIELDS or not isinstance(x, str) for k, x in (v.get("memo") or {}).items()):
            p.append(("ERROR", "decider companies.%s: memo holds only the person's own text in %s"
                      % (slug, ", ".join(MEMO_FIELDS))))
        elif not isinstance(v.get("stars") or [], list) or len(v.get("stars") or []) > MAX_STARS or \
                not all(isinstance(x, str) for x in v.get("stars") or []):
            p.append(("ERROR", "decider companies.%s: stars are up to %d criterion ids" % (slug, MAX_STARS)))
        elif not isinstance(v.get("prose") or {}, dict) or not all(
                isinstance(x, str) for x in (v.get("prose") or {}).values()):
            p.append(("ERROR", "decider companies.%s: prose holds the person's own edited text per block" % slug))
    if not isinstance(dec.get("history", []), list):
        p.append(("ERROR", "decider history must be a list"))
    return p


# ── personas (optional investor lenses) ───────────────────────────────────────

def validate_personas(doc, evidence):
    """Lenses may lean, but only on evidence that is already in the cell."""
    p = []
    if not isinstance(doc, dict) or not isinstance(doc.get("cells"), list):
        return [("ERROR", "personas.json must hold {\"personas\": [...], \"cells\": [...]}")]
    refs = {}
    for c in (evidence.get("cells") or []):
        key = (c.get("company"), c.get("criterion"))
        refs[key] = {it.get("ref") for _, it in cell_items(c)}
    seen = set()
    for i, c in enumerate(doc["cells"]):
        key = (c.get("company"), c.get("criterion"))
        where = "personas.cells[%d] %s×%s/%s" % (i, key[0], key[1], c.get("persona"))
        if c.get("persona") not in PERSONAS:
            p.append(("ERROR", "%s: persona must be one of %s" % (where, ", ".join(PERSONAS))))
        if key not in refs:
            p.append(("ERROR", "%s: no such cell in evidence.json" % where))
            continue
        if key[1] in NO_CALL:
            p.append(("ERROR", "%s: diligence checks take no lean — they hold evidence only" % where))
        if (key, c.get("persona")) in seen:
            p.append(("ERROR", "%s: duplicate" % where))
        seen.add((key, c.get("persona")))
        if c.get("lean") not in CALLS:
            p.append(("ERROR", "%s: lean must be one of %s" % (where, ", ".join(CALLS))))
        if not (c.get("why") or "").strip():
            p.append(("ERROR", "%s: give the reasoning" % where))
        bad = [r for r in (c.get("refs") or []) if r not in refs[key]]
        if bad:
            p.append(("ERROR", "%s: refs %s are not in this cell — a lens reasons over the evidence, "
                               "it does not bring new facts" % (where, ", ".join(bad))))
        if not c.get("refs"):
            p.append(("WARN", "%s: cites no evidence" % where))
    return p


def report(problems, label):
    """Print problems; return True when there are no errors."""
    for lvl, msg in problems:
        print("  [%s] %s" % (lvl, msg))
    errs = errors(problems)
    if errs:
        print("[%s] %d error(s) — fix them; nothing was rendered." % (label, len(errs)))
        return False
    return True
