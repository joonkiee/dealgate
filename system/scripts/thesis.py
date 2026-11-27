#!/usr/bin/env python3
"""thesis.py — the user's investment thesis, shared by discover and evaluate.

A thesis is the person's, not the agent's. It holds three things:

  hard_filters   what makes a company out of scope regardless of quality
                 (stage, structural preconditions). Discover CUTS on enabled
                 filters; evaluate only SHOWS met / not-met / unknown.
  hunt           the coordinates discover hunts for — they decide which
                 channels are swept first.
  criteria       the columns of the evaluate matrix. For each, the person
                 writes what would count as evidence for and against.

The A/B/C/D coordinates (`themes.py`) are the frame for writing criteria. An
agent may offer candidates from that menu; it never writes `evidence_for` or
`evidence_against`, and it never marks a concern reviewed on its own.

    thesis.py list
    thesis.py show default
    thesis.py new growth-ai --coords A1 B1 C2 D1      # skeleton from the menu
    thesis.py presets                                 # stage presets (pre-seed … Series C+)
    thesis.py new my-seed --preset seed --base default  # skeleton from a stage preset
    thesis.py new multi --preset seed series-a --base default   # multi-stage: one thesis
    thesis.py add-preset multi series-b               # add a stage to a preset-built thesis
    thesis.py from-calls multi                        # the person's call notes, as side candidates
    thesis.py stage multi --last Seed                 # which criteria apply at that round
    thesis.py validate default
    thesis.py review default --concerns criteria      # the person ruled on it
    thesis.py filter default pre-id on                # switch a hard filter
"""
import argparse
import hashlib
import json
import os
import sys

import core
import schema
import themes

CONCERNS = ("hard_filters", "hunt", "criteria")


def path_for(name):
    return os.path.join(core.THESES_DIR, "%s.json" % core.check_name(name))


def load(name=None):
    name = name or core.load_config()["default_thesis"]
    p = path_for(name)
    if not os.path.exists(p):
        sys.exit("[thesis] no thesis named %r (looked for %s). `thesis.py list` shows what exists."
                 % (name, core.rel(p)))
    return core.read_json(p)


def save(th):
    core.write_json(path_for(th["name"]), th)


def rename(old, new):
    """Give a thesis a new name: the file, the default in config.json, and every run that used
    it (so their pages still find it, and a run that matched the old version still matches)."""
    old, new = core.check_name(old), core.check_name(new)
    if old == new:
        return new
    if os.path.exists(path_for(new)):
        raise ValueError("a thesis named %r already exists" % new)
    th = load(old)
    before = version(th)
    th["name"] = new
    after = version(th)
    save(th)
    os.remove(path_for(old))
    cfg = core.read_json(core.CONFIG_PATH, default={})
    if cfg.get("default_thesis") == old:
        cfg["default_thesis"] = new
        core.write_json(core.CONFIG_PATH, cfg)
        core.reset_cache()
    for mode in core.MODES:
        for rid in core.list_runs(mode):
            rp = core.run_dir(mode, rid)
            run = core.load_run(rp)
            if run.get("thesis") == old:
                run["thesis"] = new
                if run.get("thesis_version") == before:
                    run["thesis_version"] = after
                core.log_event(run, "thesis_renamed", old=old, new=new)
                core.save_run(rp, run)
    return new


def version(th):
    """Short content hash, recorded in every run so a later edit is visible."""
    body = json.dumps({k: v for k, v in th.items() if k != "_provenance"},
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:10]


def mark_reviewed(th, which):
    """Record that the person ruled on these concerns. Callers run it only on their act."""
    prov = th.setdefault("_provenance", {})
    rv = set(prov.get("reviewed") or []) | set(which)
    prov["reviewed"] = [c for c in CONCERNS if c in rv]
    prov["last_reviewed_at"] = core.now_iso()
    prov["reviewed_by"] = core.decider()
    return th


def pending(th):
    reviewed = set(((th.get("_provenance") or {}).get("reviewed")) or [])
    return [c for c in CONCERNS if c not in reviewed]


def banner(th):
    """One line, every run, while any part of the thesis is not the person's own."""
    left = pending(th)
    lines = []
    if left:
        lines.append("!! thesis %r — not yet ruled on by a person: %s. Those values are a "
                     "template; run /thesis to make them yours (keeping them after looking "
                     "counts)." % (th.get("name"), ", ".join(left)))
    und = schema.undecided_filters(th)
    if und:
        lines.append("[ ? ] NOT DECIDED filters (not applied): %s"
                     % ", ".join("%s%s" % (f["id"], (" [%s]" % f["region"]) if f.get("region") else "")
                                 for f in und))
    return lines


def cmd_list(args):
    if not os.path.isdir(core.THESES_DIR):
        print("[thesis] no theses/ folder yet.")
        return 0
    default = core.load_config()["default_thesis"]
    for f in sorted(os.listdir(core.THESES_DIR)):
        if not f.endswith(".json"):
            continue
        th = core.read_json(os.path.join(core.THESES_DIR, f))
        left = pending(th)
        print("  %s %-20s %2d criteria · %d filters · %s" % (
            "*" if th.get("name") == default else " ", th.get("name"),
            len(th.get("criteria") or []), len(th.get("hard_filters") or []),
            "reviewed" if not left else "pending: " + ", ".join(left)))
    return 0


def cmd_show(args):
    th = load(args.name)
    print("[thesis] %s  (version %s)" % (th["name"], version(th)))
    if th.get("description"):
        print("  " + themes.wrap(th["description"], "  "))

    print("\n-- hard filters --  (discover cuts on ON; evaluate only shows status)")
    for f in th.get("hard_filters") or []:
        mark = {True: "ON ", False: "off", None: " ? "}[f.get("enabled")]
        reg = (" [%s]" % f["region"]) if f.get("region") else ""
        print("  [%s] %-14s %s%s" % (mark, f["id"], f.get("label", ""), reg))
        if f.get("rule"):
            print("        " + themes.wrap(f["rule"], "        "))
        if f.get("kind") == "stage":
            print("        allowed: %s" % " / ".join(f.get("allowed") or []))
            if f.get("flag"):
                print("        flagged (kept, marked for the person): %s" % " / ".join(f["flag"]))
        if f.get("open_question"):
            print("        open question: " + themes.wrap(f["open_question"], "                       "))

    if th.get("stages"):
        print("\n-- stages (evaluate applies each company's stage criteria only) --")
        for b in th["stages"]:
            print("  %-14s rounds: %s" % (b["id"], " / ".join(b.get("rounds") or [])))

    print("\n-- hunt (discover sweeps for these first) --")
    print("  " + (" · ".join(th.get("hunt") or []) or "(none — discover will ask)"))

    print("\n-- criteria (evaluate columns) --")
    table = schema.load_themes()
    for c in th.get("criteria") or []:
        print("  %-6s %s  [%s]" % (c["id"], c.get("label", ""), c.get("coordinate") or "other"))
        if c.get("stages") or c.get("where"):
            print("         applies at: %s · check in: %s" % (", ".join(c.get("stages") or []) or "every stage",
                                                           c.get("where") or "both"))
        lf = c.get("look_for")
        for st, txt in (lf.items() if isinstance(lf, dict) else [("", lf)] if lf else []):
            print("         hint%s: %s" % ((" [%s]" % st) if st and st != "*" else "",
                                           themes.wrap(txt, "               ")))
        for side, lab in (("evidence_for", "for    "), ("evidence_against", "against")):
            v = (c.get(side) or "").strip()
            print("         %s %s" % (lab, themes.wrap(v, "                 ") if v else "(unwritten)"))
        if c.get("killer_candidate") and not (c.get("evidence_against") or "").strip():
            print("         menu's killing question (a candidate, not yours yet): "
                  + themes.wrap(c["killer_candidate"], "           "))

    coords = [(c.get("coordinate") or "").upper() for c in th.get("criteria") or []]
    picked = [table[x] for x in coords if x in table]
    if picked:
        print("\n-- coordinate check --")
        for mark, msg in themes.check(picked, {ax["id"] for ax, _ in picked}):
            print("  %s %s" % (mark, themes.wrap(msg.replace("**", ""), "    ")))

    print("")
    for line in banner(th):
        print(line)
    probs = schema.validate_thesis(th)
    errs = schema.errors(probs)
    if errs:
        print("\n%d error(s):" % len(errs))
        for e in errs:
            print("  - " + e)
        return 1
    return 0


def load_presets():
    return core.read_json(core.PRESETS_PATH, default={"presets": []}).get("presets", [])


def get_preset(pid):
    p = next((x for x in load_presets() if x.get("id") == pid), None)
    if p is None:
        sys.exit("[thesis] no preset %r — `thesis.py presets` lists them." % pid)
    return p


# The rule text of a stage filter built from presets (the person may rewrite it).
STAGE_RULE = ("Judged on the round the company is raising now, or would raise next if it is not "
              "raising. Where that is unclear, the last completed round and when it closed decide, "
              "and a cut names both. Flagged stages are kept and marked for the person.")

# The round a company would raise after its most recently completed one. Used only when
# the company record does not say what it is raising now (`raising`).
NEXT_ROUND = {"friendsfamily": "Pre-seed", "angel": "Seed", "preseed": "Seed", "seed": "Series A",
              "preseriesa": "Series A", "seriesa": "Series B", "seriesb": "Series C",
              "seriesc": "Series D", "seriesd": "Series E+", "seriese": "Series E+",
              "seriese+": "Series E+", "growth": "Growth", "preipo": "Pre-IPO"}


def _norm(r):
    return "".join(ch for ch in (r or "").lower() if ch.isalnum() or ch == "+")


def _localised(c, lang):
    """A preset criterion in the screen's language (falls back to English)."""
    loc = c.get(lang) if lang and lang != "en" else None
    return dict(c, **{k: v for k, v in (loc or {}).items() if v})


def merge_preset(th, preset, lang=None):
    """Fold one stage preset into a thesis: its rounds become a stage bundle, its criteria
    join the columns (a criterion already there gains this stage), and the stage filter
    gains its rounds. Sides stay as they are — blank for anything new."""
    table = schema.load_themes()
    pid = preset["id"]
    title = (preset.get("title") or {}).get("en", pid)
    st = preset.get("stage") or {}
    stages = th.setdefault("stages", [])
    if any(x["id"] == pid for x in stages):
        return False
    stages.append({"id": pid, "title": title, "rounds": list(st.get("allowed") or [])})
    order = [x["id"] for x in load_presets()]
    stages.sort(key=lambda x: order.index(x["id"]) if x["id"] in order else len(order))
    crit = th.setdefault("criteria", [])
    for c in preset.get("criteria") or []:
        c = _localised(c, lang)
        k = (c.get("coordinate") or "other").upper()
        have = next((x for x in crit if x.get("id") == c["id"]), None)
        if have is None:
            killer = c.get("killer_candidate") or (table[k][1].get("killer", "") if k in table else "")
            have = {"id": c["id"], "coordinate": k if k in table else "other", "label": c["label"],
                    "where": c.get("where", "both"), "stages": [], "look_for": {},
                    "evidence_for": "", "evidence_against": "", "killer_candidate": killer}
            crit.append(have)
        elif have.get("where") and c.get("where") and have["where"] != c["where"]:
            have["where"] = "both"
        if have.get("stages") is not None:
            have.setdefault("stages", [])
            if pid not in have["stages"]:
                have["stages"].append(pid)
        lf = have.get("look_for")
        if not isinstance(lf, dict):
            lf = {"*": lf} if lf else {}
        lf[pid] = c.get("look_for", "")
        have["look_for"] = lf
    sf = next((f for f in th.setdefault("hard_filters", []) if f.get("kind") == "stage"), None)
    if sf is None:
        sf = {"id": "stage", "kind": "stage", "label": "Stage — from presets", "enabled": None,
              "allowed": [], "flag": [], "from_presets": True,
              "rule": STAGE_RULE}
        th["hard_filters"].insert(0, sf)
    for r in st.get("allowed") or []:
        if r not in sf["allowed"]:
            sf["allowed"].append(r)
    sf["flag"] = [r for r in dict.fromkeys(list(sf.get("flag") or []) + list(st.get("flag") or []))
                  if r not in sf["allowed"]]
    sf["label"] = "Stage — " + ", ".join(x["title"] for x in stages)
    return True


def from_presets(name, presets, base=None, lang=None):
    """A new thesis from one or more stage presets — a template, nothing in it the person's yet.

    One preset suits a stage-specific fund; several suit a multi-stage fund, and evaluate then
    applies to each company only the criteria of the stage it is raising at. The base's other
    filters are kept; the stage filter is built from the presets and starts NOT DECIDED. Hunt is
    left empty: a stage says nothing about where to look.
    """
    titles = [(p.get("title") or {}).get(lang or "en") or p["title"]["en"] for p in presets]
    desc = ("단계 프리셋에서 시작: %s. 단계마다 확인할 것이 달라서, 단계마다 기준이 따로 있어요."
            % ", ".join(titles)) if lang == "ko" else \
        ("From the stage preset%s %s. Each stage underwrites something different, so each brings "
         "its own columns." % ("s" if len(presets) > 1 else "", ", ".join(titles)))
    th = {"name": name,
          "description": desc,
          "stages": [], "criteria": [], "hunt": [],
          "hard_filters": [dict(f) for f in (base or {}).get("hard_filters", []) if f.get("kind") != "stage"],
          "_provenance": {"reviewed": [], "created_at": core.now_iso(),
                          "presets": [p["id"] for p in presets],
                          "_note": "Stage presets are a template. Nothing here is the person's until "
                                   "they rule on it; `thesis.py review` records that they did."}}
    for p in presets:
        merge_preset(th, p, lang)
    return th


def from_preset(name, preset, base=None, lang=None):
    return from_presets(name, [preset], base, lang)


def add_preset(th, preset, lang=None):
    """Add a stage to an existing thesis. Refuses a hand-written stage filter (its rule may
    judge a different round), and un-marks what the template touched as reviewed."""
    sf = next((f for f in th.get("hard_filters") or [] if f.get("kind") == "stage"), None)
    if sf is not None and not sf.get("from_presets"):
        raise ValueError("this thesis has its own stage filter; start a new thesis from presets "
                         "(keeping these filters with --base) instead of mixing two rules")
    if not merge_preset(th, preset, lang):
        raise ValueError("stage %r is already in this thesis" % preset["id"])
    prov = th.setdefault("_provenance", {})
    prov["reviewed"] = [c for c in (prov.get("reviewed") or []) if c not in ("criteria", "hard_filters")]
    prov.setdefault("presets", []).append(preset["id"])
    return th


def stage_of(th, company):
    """Which of the thesis's stage bundles a company is evaluated at.

    Returns (bundle_id or None, round or None, how). `how` says where the round came from:
    `raising` (the record says what it is raising), `next` (assumed: the round after the last
    completed one), or `unknown`. A thesis without stages has no bundles: (None, None, 'n/a').
    """
    stages = th.get("stages") or []
    if not stages:
        return None, None, "n/a"
    st = company.get("stage")
    last = st.get("last_completed") if isinstance(st, dict) else st
    raising = company.get("raising") or (st.get("raising") if isinstance(st, dict) else "")
    rnd, how = (raising or "").strip(), "raising"
    if not rnd:
        rnd, how = NEXT_ROUND.get(_norm(last)), "next"
    if not rnd:
        return None, None, "unknown"
    for b in stages:
        if _norm(rnd) in {_norm(r) for r in b.get("rounds") or []}:
            return b["id"], rnd, how
    return None, rnd, "outside"


def applies(crit, bundle):
    """A criterion applies when it is stage-free, the company's stage is not known, or the
    criterion belongs to that stage."""
    st = crit.get("stages")
    return not st or bundle is None or bundle in st


def applicable(th, companies):
    """Per company: its stage bundle and the criteria that apply. Computed once, here, so the
    validator, the page and the prompts agree."""
    out = {}
    for co in companies:
        b, rnd, how = stage_of(th, co)
        out[co["slug"]] = {"stage": b, "round": rnd, "how": how,
                           "criteria": [c["id"] for c in th.get("criteria") or [] if applies(c, b)]}
    return out


def columns(th, companies):
    """{company slug: [criterion ids that apply at its stage]} — the matrix columns per company."""
    return {slug: a["criteria"] for slug, a in applicable(th, companies).items()}


def suggestions_from_calls(name):
    """The person's own call notes on this thesis's criteria, as candidates for a side.

    A note given with fit is offered for `evidence_for`, with no-fit for `evidence_against`.
    These are the person's words already, but adding one is still their act (the page or
    /thesis asks); nothing is written here.
    """
    th = load(name)
    crit = {c["id"]: c for c in th.get("criteria") or []}
    out = []
    for rid in core.list_runs("evaluate"):
        path = core.run_dir("evaluate", rid)
        run = core.load_run(path)
        if run.get("thesis") != th["name"]:
            continue
        dec = core.read_json(os.path.join(path, "decider.json"), default={"cells": {}})
        names = {c["slug"]: c["name"] for c in core.read_json(
            os.path.join(path, "companies.json"), default={"companies": []})["companies"]}
        for key, v in (dec.get("cells") or {}).items():
            slug, _, cid = key.partition("::")
            note = (v.get("note") or "").strip()
            side = {"fit": "evidence_for", "no-fit": "evidence_against"}.get(v.get("call"))
            if not note or not side or cid not in crit:
                continue
            if note in (crit[cid].get(side) or ""):
                continue
            out.append({"criterion": cid, "side": side, "text": note, "call": v["call"],
                        "company": names.get(slug, slug), "run": rid})
    return out


CATALOG_PATH = os.path.join(core.SYSTEM_DIR, "thesis-catalog.json")


def load_catalog():
    return core.read_json(CATALOG_PATH, default={"checkpoints": [], "regions": []})


def _pick(d, lang):
    return (d or {}).get(lang or "en") or (d or {}).get("en", "")


def criterion_from_checkpoint(cp, lang=None):
    """A picked checkpoint, with both sides filled with the catalog's default wording.

    The person picked it and edits it on the same screen; until they confirm the thesis,
    every run still says the criteria are not yet ruled on.
    """
    return {"id": cp["id"], "coordinate": cp.get("coordinate", "other"), "label": _pick(cp["label"], lang),
            "where": cp.get("where", "both"), "look_for": _pick(cp.get("hint"), lang),
            "evidence_for": _pick(cp.get("good"), lang), "evidence_against": _pick(cp.get("worry"), lang),
            "killer_candidate": "", "from_checkpoint": cp["id"]}


def stage_filter_for(round_ids):
    """The stage hard filter for the rounds a person invests in (starts NOT DECIDED)."""
    presets = {p["id"]: p for p in load_presets()}
    allowed, flag = [], []
    for r in round_ids:
        st = (presets.get(r) or {}).get("stage") or {}
        allowed += [x for x in st.get("allowed") or [] if x not in allowed]
        flag += [x for x in st.get("flag") or [] if x not in flag]
    titles = [presets[r]["title"]["en"] for r in round_ids if r in presets]
    return {"id": "stage", "kind": "stage", "label": "Stage — " + ", ".join(titles), "enabled": None,
            "allowed": allowed, "flag": [x for x in flag if x not in allowed], "from_presets": True,
            "rule": STAGE_RULE}


def from_rounds(name, round_ids, base=None, lang=None):
    """The simple screen's new thesis: the rounds set the stage filter and pre-tick the
    checkpoints usually looked at there. Checkpoints are not tied to a round — every
    picked one applies to every company. Regions start undecided."""
    known = [p["id"] for p in load_presets()]
    bad = [r for r in round_ids if r not in known]
    if bad or not round_ids:
        raise ValueError("rounds must be one or more of %s" % ", ".join(known))
    cat = load_catalog()
    picked = [cp for cp in cat["checkpoints"] if set(cp.get("recommended_for") or []) & set(round_ids)]
    titles = [p["title"].get(lang or "en") or p["title"]["en"] for p in load_presets() if p["id"] in round_ids]
    return {
        "name": name,
        "description": ("투자 라운드: %s." if lang == "ko" else "Rounds: %s.") % ", ".join(titles),
        "rounds": list(round_ids),
        "regions": {},
        "hard_filters": [stage_filter_for(round_ids)] +
                        [dict(f) for f in (base or {}).get("hard_filters", []) if f.get("kind") != "stage"],
        "hunt": [],
        "criteria": [criterion_from_checkpoint(cp, lang) for cp in picked],
        "_provenance": {"reviewed": [], "created_at": core.now_iso(), "rounds": list(round_ids),
                        "_note": "Picked from the catalog with its default wording. Nothing here is "
                                 "the person's until they confirm it."},
    }


def regions_in(th):
    """Menu names of the regions the person included."""
    ids = {k for k, v in (th.get("regions") or {}).items() if v is True}
    return [r["menu"] for r in load_catalog()["regions"] if r["id"] in ids]


def cmd_presets(args):
    for p in load_presets():
        print("  %-14s %-20s %s" % (p["id"], p["title"]["en"], p["bet"]["en"]))
        print("  %14s %s" % ("", themes.wrap(p["summary"]["en"], " " * 17)))
        print("  %14s criteria: %s · rounds: %s" % ("", ", ".join(
            "%s(%s)" % (c["id"], c.get("where", "both")) for c in p["criteria"]),
                                                   " / ".join(p["stage"]["allowed"])))
    return 0


def cmd_new(args):
    if os.path.exists(path_for(args.name)):
        sys.exit("[thesis] %r already exists — edit it, or pick another name." % args.name)
    table = schema.load_themes()
    base = load(args.base) if args.base else None
    if args.preset:
        if args.coords:
            sys.exit("[thesis] use --preset or --coords, not both — add criteria after.")
        th = from_presets(args.name, [get_preset(x) for x in args.preset], base, core.lang("ui"))
        save(th)
        print("[thesis] created %s from %s: %d criteria, sides blank, stage filter NOT DECIDED. "
              "The person writes what counts for and against each."
              % (core.rel(path_for(args.name)), ", ".join(args.preset), len(th["criteria"])))
        return 0
    criteria = []
    for cid in args.coords or []:
        k = cid.upper()
        if k not in table:
            sys.exit("[thesis] unknown coordinate %r — see `themes.py menu`" % cid)
        ax, h = table[k]
        criteria.append({
            "id": k, "coordinate": k, "label": h["name"],
            "evidence_for": "", "evidence_against": "",
            "killer_candidate": h.get("killer", ""),
        })
    th = {
        "name": args.name,
        "description": "",
        "hard_filters": (base or {}).get("hard_filters", []),
        "hunt": [c.upper() for c in (args.hunt or [])],
        "criteria": criteria,
        "_provenance": {"reviewed": [], "created_at": core.now_iso(),
                        "_note": "Nothing here is the person's until they rule on it. "
                                 "`thesis.py review` records that they did."},
    }
    save(th)
    print("[thesis] created %s with %d candidate criteria. evidence_for / evidence_against are "
          "blank on purpose — the person writes them." % (core.rel(path_for(args.name)), len(criteria)))
    return 0


def cmd_add_preset(args):
    th = load(args.name)
    try:
        add_preset(th, get_preset(args.preset), core.lang("ui"))
    except ValueError as e:
        sys.exit("[thesis] " + str(e))
    save(th)
    print("[thesis] %s now covers %s. New criteria have blank sides; criteria and hard filters "
          "are pending review again." % (th["name"], ", ".join(x["id"] for x in th["stages"])))
    return 0


def cmd_from_calls(args):
    sug = suggestions_from_calls(args.name)
    if not sug:
        print("[thesis] no call notes on this thesis yet (a note given with fit or no-fit).")
        return 0
    print("[thesis] the person's own call notes — candidates for a side, theirs to add or not:")
    for x in sug:
        print("  %-6s %-16s %-8s %s  (%s, run %s)" % (x["criterion"], x["side"], x["call"],
                                                     x["text"], x["company"], x["run"]))
    return 0


def cmd_stage(args):
    """Which criteria apply to a company at a given round — the screener asks this, not guesses."""
    th = load(args.name)
    co = {"raising": args.raising or "", "stage": args.last or ""}
    b, rnd, how = stage_of(th, co)
    if how == "n/a":
        print("[thesis] %s has no stages — every criterion applies." % th["name"])
    elif b is None:
        print("[thesis] %s — every criterion applies." % (
            "round not known" if how == "unknown" else "%s is outside this thesis's stages" % rnd))
    else:
        print("[thesis] stage %s (round %s, %s)." % (b, rnd, "given" if how == "raising"
                                                    else "assumed: the round after the last completed one"))
    print("criteria: " + " ".join(c["id"] for c in th.get("criteria") or [] if applies(c, b)))
    return 0


def cmd_validate(args):
    th = load(args.name)
    ok = schema.report(schema.validate_thesis(th), "thesis")
    return 0 if ok else 1


def cmd_review(args):
    th = load(args.name)
    which = list(CONCERNS) if args.all else [c.strip() for c in (args.concerns or "").split(",") if c.strip()]
    bad = [c for c in which if c not in CONCERNS]
    if bad or not which:
        sys.exit("[thesis] concerns must be from: %s" % ", ".join(CONCERNS))
    mark_reviewed(th, which)
    save(th)
    left = pending(th)
    print("[thesis] %s: recorded as ruled on by %s — %s.%s" % (
        th["name"], core.decider(), ", ".join(which),
        (" Still pending: " + ", ".join(left)) if left else " Fully the person's own now."))
    return 0


def cmd_filter(args):
    """Switch a hard filter on / off / back to NOT DECIDED, or edit the stage lists.

    This is the person ruling on one filter. Marking `hard_filters` as reviewed
    stays a separate, explicit act (`thesis.py review`).
    """
    th = load(args.name)
    f = next((x for x in th.get("hard_filters") or [] if x.get("id") == args.filter_id), None)
    if f is None:
        sys.exit("[thesis] no hard filter %r in %s" % (args.filter_id, th["name"]))
    if args.state:
        f["enabled"] = {"on": True, "off": False, "undecided": None}[args.state]
    if args.allowed is not None:
        f["allowed"] = [x.strip() for x in args.allowed.split(",") if x.strip()]
    if args.flag is not None:
        f["flag"] = [x.strip() for x in args.flag.split(",") if x.strip()]
    if args.rule is not None:
        f["rule"] = args.rule
    f.pop("shipped_by", None)
    save(th)
    mark = {True: "ON", False: "off", None: "NOT DECIDED"}[f.get("enabled")]
    print("[thesis] %s / %s -> %s" % (th["name"], f["id"], mark))
    return 0


def main():
    ap = argparse.ArgumentParser(prog="thesis.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    sub.add_parser("presets").set_defaults(fn=cmd_presets)
    a = sub.add_parser("add-preset"); a.add_argument("name"); a.add_argument("preset")
    a.set_defaults(fn=cmd_add_preset)
    fc = sub.add_parser("from-calls"); fc.add_argument("name"); fc.set_defaults(fn=cmd_from_calls)
    sg = sub.add_parser("stage"); sg.add_argument("name")
    sg.add_argument("--raising", help="the round the company is raising now")
    sg.add_argument("--last", help="its most recently completed round")
    sg.set_defaults(fn=cmd_stage)
    s = sub.add_parser("show"); s.add_argument("name", nargs="?"); s.set_defaults(fn=cmd_show)
    n = sub.add_parser("new"); n.add_argument("name")
    n.add_argument("--coords", nargs="*", help="candidate criteria from the coordinate menu")
    n.add_argument("--hunt", nargs="*", help="coordinates discover should hunt")
    n.add_argument("--base", help="copy hard filters from this thesis")
    n.add_argument("--preset", nargs="+", help="start from one or more stage presets (see `thesis.py presets`)")
    n.set_defaults(fn=cmd_new)
    v = sub.add_parser("validate"); v.add_argument("name", nargs="?"); v.set_defaults(fn=cmd_validate)
    r = sub.add_parser("review"); r.add_argument("name", nargs="?")
    r.add_argument("--concerns", help="comma-separated: " + ", ".join(CONCERNS))
    r.add_argument("--all", action="store_true")
    r.set_defaults(fn=cmd_review)
    f = sub.add_parser("filter"); f.add_argument("name"); f.add_argument("filter_id")
    f.add_argument("state", nargs="?", choices=("on", "off", "undecided"))
    f.add_argument("--allowed", help="stage filter: comma-separated stages that pass")
    f.add_argument("--flag", help="stage filter: comma-separated stages kept but flagged")
    f.add_argument("--rule", help="replace the rule text")
    f.set_defaults(fn=cmd_filter)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
