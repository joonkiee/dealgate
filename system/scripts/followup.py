#!/usr/bin/env python3
"""followup.py — look back at companies this tool has seen, after time has passed.

Two kinds of company are followable:

  * evaluated — any company with a call in an evaluate run's decider.json;
  * cut       — any company a discover run cut, with the filter and reason.

The record exists so the thesis (filters, criteria, hunt) can be corrected by
reality. It is not a scoreboard. "We said no-fit and they raised" is not
automatically a miss — price, stage and fund fit are all legitimate reasons. So
this script computes no hit rate, and nobody but the person writes the lesson.

    followup.py due [--days 180]                  # what is old enough to look at again
    followup.py record <slug> --run <run-id> --what "Raised Series A, $12M" \\
                       --date 2027-03 --source <url> [--round "Series A"] [--lesson "in the person's words"]
    followup.py table                             # call (or cut) × what happened, counts only
"""
import argparse
import os
import sys
from datetime import date, datetime

import core

RECORDS = lambda: os.path.join(core.FOLLOWUPS_DIR, "records.json")  # noqa: E731

OUTCOMES = ("raised", "acquired", "shut-down", "pivoted", "no-news", "other")


def _age_days(iso):
    try:
        d = datetime.strptime((iso or "")[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    return (date.today() - d).days


def _round_text(c):
    st = c.get("stage")
    if isinstance(st, dict):
        st = st.get("raising") and "raising %s" % st["raising"] or st.get("last_completed")
    return ("raising %s" % c["raising"]) if c.get("raising") else (st or "")


def seen_companies():
    """Every followable company, with how it left this tool."""
    out = []
    for rid in core.list_runs("evaluate"):
        path = core.run_dir("evaluate", rid)
        dec = core.read_json(os.path.join(path, "decider.json"), default={"cells": {}})
        recs = core.read_json(os.path.join(path, "companies.json"), default={"companies": []})["companies"]
        comps = {c["slug"]: c["name"] for c in recs}
        rounds = {c["slug"]: _round_text(c) for c in recs}
        run = core.load_run(path)
        calls = {}
        for key, v in (dec.get("cells") or {}).items():
            slug = key.split("::")[0]
            if v.get("call"):
                calls.setdefault(slug, []).append(v["call"])
        nexts = {k: (v or {}).get("next") for k, v in (dec.get("companies") or {}).items()}
        for slug in set(calls) | {k for k, v in nexts.items() if v}:
            cs = calls.get(slug, [])
            left = ("next:%s" % nexts[slug]) if nexts.get(slug) else "/".join(sorted(set(cs)))
            out.append({"slug": slug, "name": comps.get(slug, slug), "run": rid, "kind": "evaluated",
                        "left_as": left, "round": rounds.get(slug, ""), "thesis": run.get("thesis"),
                        "at": dec.get("saved_at") or dec.get("imported_at") or run.get("created_at")})
    for rid in core.list_runs("discover"):
        path = core.run_dir("discover", rid)
        cov = core.read_json(os.path.join(path, "coverage.json"), default={})
        run = core.load_run(path)
        for c in cov.get("cuts") or []:
            out.append({"slug": core.slugify(c.get("name")), "name": c.get("name"), "run": rid,
                        "kind": "cut", "left_as": "cut:%s" % c.get("filter_id"),
                        "reason": c.get("reason"), "at": run.get("created_at")})
    return out


def load_records():
    return core.read_json(RECORDS(), default={"records": []})


def cmd_due(args):
    done = {(r["slug"], r["run"]) for r in load_records()["records"]}
    due = [c for c in seen_companies()
           if (c["slug"], c["run"]) not in done and (_age_days(c["at"]) or 0) >= args.days]
    if not due:
        print("[followup] nothing older than %d days left to look at." % args.days)
        return 0
    print("[followup] %d compan%s due a look (older than %d days):"
          % (len(due), "y" if len(due) == 1 else "ies", args.days))
    for c in due:
        print("  %-28s %-10s %-22s run %s%s%s" % (c["name"], c["kind"], c["left_as"], c["run"],
                                                 ("  [then: %s]" % c["round"]) if c.get("round") else "",
                                                 ("  — " + c["reason"]) if c.get("reason") else ""))
    print("\n  Find what actually happened (with a date and a source), then `followup.py record`.")
    print("  Put the outcome next to the original reason and ask the person; record their words.")
    return 0


def cmd_record(args):
    match = [c for c in seen_companies() if c["slug"] == args.slug and c["run"] == args.run]
    if not match:
        sys.exit("[followup] %s was not evaluated or cut in run %s" % (args.slug, args.run))
    if args.outcome not in OUTCOMES:
        sys.exit("[followup] --outcome must be one of %s" % ", ".join(OUTCOMES))
    data = load_records()
    data["records"].append({
        "slug": args.slug, "name": match[0]["name"], "run": args.run,
        "left_as": match[0]["left_as"], "outcome": args.outcome, "what": args.what,
        "date": args.date, "source": args.source,
        "lesson": args.lesson or "",   # the person's words, or blank — blank is valid
        "recorded_at": core.now_iso(),
    })
    if args.round:
        data["records"][-1]["round"] = args.round
    core.write_json(RECORDS(), data)
    print("[followup] recorded %s (%s -> %s)." % (match[0]["name"], match[0]["left_as"], args.outcome))
    m = match[0]
    if args.round and m["kind"] == "evaluated" and m.get("thesis"):
        _suggest_reevaluate(m, args.round)
    return 0


def _suggest_reevaluate(m, new_round):
    """A new round is a new deal: point at the stage criteria that now apply. Nothing is run."""
    import thesis as T
    try:
        th = T.load(m["thesis"])
    except SystemExit:
        return
    # The company has now completed `new_round`; the next deal is the round after it.
    b, nxt, how = T.stage_of(th, {"stage": new_round})
    if b is None:
        print("  The next round after %s is outside the stages of thesis %r — nothing to re-run "
              "unless the person wants to." % (new_round, th["name"]))
        return
    print("  Completed %s, so the next deal would be %s — the %s criteria of thesis %r%s."
          % (new_round, nxt, b, th["name"], (" (last looked at: %s)" % m["round"]) if m.get("round") else ""))
    print("  If the person wants a fresh look, that is a new evaluate run:")
    print('    python3 system/scripts/evaluate.py new --company "%s | %s" --thesis %s'
          % (m["name"], nxt, th["name"]))


def cmd_table(args):
    recs = load_records()["records"]
    if not recs:
        print("[followup] no records yet.")
        return 0
    rows = sorted({r["left_as"] for r in recs})
    cols = [o for o in OUTCOMES if any(r["outcome"] == o for r in recs)]
    print("  %-22s %s" % ("left as \\ outcome", " ".join("%-9s" % c for c in cols)))
    for row in rows:
        print("  %-22s %s" % (row, " ".join(
            "%-9d" % sum(1 for r in recs if r["left_as"] == row and r["outcome"] == c) for c in cols)))
    print("\n  Counts only. There is deliberately no hit rate: an outcome is not a grade on the call.")
    return 0


def main():
    ap = argparse.ArgumentParser(prog="followup.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("due"); d.add_argument("--days", type=int, default=180); d.set_defaults(fn=cmd_due)
    r = sub.add_parser("record"); r.add_argument("slug"); r.add_argument("--run", required=True)
    r.add_argument("--outcome", required=True, help=", ".join(OUTCOMES))
    r.add_argument("--what", required=True); r.add_argument("--date", required=True)
    r.add_argument("--source", required=True); r.add_argument("--lesson")
    r.add_argument("--round", help="the round it completed, if it raised (e.g. 'Series A')")
    r.set_defaults(fn=cmd_record)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
