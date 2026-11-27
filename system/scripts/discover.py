#!/usr/bin/env python3
"""discover.py — the discover mode: find which companies are doing what, in a scope.

A discover run answers "who is out there?" for an industry × geography. It does
NOT weigh companies against the thesis criteria — that is evaluate's job, and
doing it here would turn the landscape into a ranked list before the person has
looked. What discover does use from the thesis:

  * enabled hard filters — the only thing besides mechanical reasons
    (out-of-scope, duplicate, not-a-company, defunct) that may CUT a company;
  * hunt coordinates — only when the person switches them on for a run.

    discover.py new --industry "Robotics" --geo "South Korea" [--depth quick|wide] [--problem "..."] [--thesis default] [--hunt B1 | --thesis-hunt]
    discover.py merge <run>          # join the lanes' work/lane-*.json into companies + coverage
    discover.py paths <run>          # where the agent writes
    discover.py check <run>          # validate companies.json + coverage.json
    discover.py close <run>          # validate, attach human-only list, render landscape.html
    discover.py send <run> <slug>... # hand picked companies to a new evaluate run
    discover.py list
"""
import argparse
import os
import re
import sys

import core
import names
import render
import schema
import sourcing
import thesis as T


def _paths(path):
    return {
        "run": path,
        "companies": os.path.join(path, "companies.json"),
        "coverage": os.path.join(path, "coverage.json"),
        "view": os.path.join(path, "landscape.html"),
    }


def _csv(v):
    return [x.strip() for x in (v or "").split(",") if x.strip()]


DEPTHS = ("quick", "wide")


def create_run(thesis_name, industry, geography, hunt=None, note="", depth="wide", problem=""):
    """Open a discover run; shared by the CLI and the local app. Returns (run_id, path).

    depth "quick" sweeps three lanes, "wide" all six (sourcing.json → lanes). Each lane gets
    its own sourcer, blind to the others; `discover.py merge` joins them. The thesis's hunt
    coordinates are used only when passed explicitly — by default nothing narrows the sweep.
    """
    if depth not in DEPTHS:
        sys.exit("[discover] depth must be quick or wide")
    th = T.load(thesis_name)
    for line in T.banner(th):
        print(line)
    rid, path = core.new_run("discover")
    stage_f = next((f for f in th.get("hard_filters") or [] if f.get("kind") == "stage"), None) or {}
    run = {
        "mode": "discover", "id": rid, "status": "open",
        "thesis": th["name"], "thesis_version": T.version(th),
        "scope": {"industry": list(industry), "geography": list(geography),
                  "stage": stage_f.get("allowed", []) + stage_f.get("flag", []), "note": note or "",
                  "problem": (problem or "").strip()},
        "hunt": [h.upper() for h in (hunt or [])],
        "depth": depth, "lanes": sourcing.lanes_for_depth(depth),
        "created_at": core.now_iso(), "language": core.lang("artifacts"),
    }
    core.log_event(run, "created")
    core.save_run(path, run)
    names.assign(path)
    p = _paths(path)
    core.write_json(p["companies"], {"companies": []})
    core.write_json(p["coverage"], {"channels": [], "seen": None, "cuts": [], "notes": ""})
    return rid, path


def cmd_new(args):
    hunt = args.hunt
    if args.thesis_hunt:
        hunt = T.load(args.thesis).get("hunt") or []
    rid, path = create_run(args.thesis, _csv(args.industry), _csv(args.geo), hunt, args.note,
                           args.depth, args.problem)
    run = core.load_run(path)
    print("run_id=%s" % rid)
    print("run_dir=%s" % core.rel(path))
    print("lanes (%s): %s" % (run["depth"], " ".join(run["lanes"])))
    for lane in run["lanes"]:
        print("  brief: python3 system/scripts/sourcing.py lane %s %s  -> write %s"
              % (rid, lane, core.rel(lane_file(path, lane))))
    print("then:  python3 system/scripts/discover.py merge %s" % rid)
    return 0


def lane_file(path, lane):
    return os.path.join(path, "work", "lane-%s.json" % lane)


def _discover_run(run_id):
    """The path of a discover run; refuses an evaluate run (merge would overwrite its companies)."""
    mode, path = core.find_run(run_id)
    if mode != "discover":
        sys.exit("[discover] %s is an evaluate run" % run_id)
    return path


def _key(c):
    return c.get("slug") or core.slugify(re.sub(r"\b(pte|ltd|inc|co|corp|pt|tbk|jsc)\b\.?", "",
                                                (c.get("name") or "").lower()))


def merge(path):
    """Join the lanes' scratch files into companies.json and coverage.json — in code, so the
    merge cannot quietly prefer one lane. A company found by several lanes keeps its first
    record, gains the others' lanes and found_via, and fills only fields the first left empty."""
    run = core.load_run(path)
    lanes = run.get("lanes") or []
    by, order, channels, cuts, seen, notes, status = {}, [], [], [], 0, [], []
    for lane in lanes:
        f = lane_file(path, lane)
        if not os.path.exists(f):
            status.append({"lane": lane, "status": "missing", "found": 0})
            continue
        doc = core.read_json(f)
        found = 0
        for c in doc.get("companies") or []:
            k = _key(c)
            if not k:
                continue
            found += 1
            fv = dict(c.get("found_via") or {}, lane=lane)
            if k not in by:
                rec = dict(c, slug=k, lanes=[lane], found_via=fv, found_via_all=[fv])
                rec.pop("lane", None)
                by[k] = rec
                order.append(k)
            else:
                rec = by[k]
                if lane not in rec["lanes"]:
                    rec["lanes"].append(lane)
                rec["found_via_all"].append(fv)
                for fld, v in c.items():
                    if fld not in rec or rec[fld] in (None, "", [], {}):
                        rec[fld] = v
        for ch in doc.get("channels") or []:
            channels.append(dict(ch, lane=lane))
        for ct in doc.get("cuts") or []:
            if not any(x.get("name") == ct.get("name") for x in cuts):
                cuts.append(dict(ct, lane=lane))
        seen += int(doc.get("seen") or 0)
        if doc.get("notes"):
            notes.append("[%s] %s" % (lane, doc["notes"]))
        status.append({"lane": lane, "status": "run", "found": found})
    comps = [by[k] for k in order]
    # Optional: one shared vocabulary for `segment` across lanes (what space a company works in,
    # used only to group the landscape). Written by the main session after a first merge.
    seg = core.read_json(os.path.join(path, "work", "segments.json"), default={})
    if isinstance(seg, dict):
        for c in comps:
            if isinstance(seg.get(c["slug"]), str) and seg[c["slug"]].strip():
                c["segment"] = seg[c["slug"]].strip()
    for st in status:
        st["only"] = sum(1 for c in comps if c["lanes"] == [st["lane"]])
    p = _paths(path)
    core.write_json(p["companies"], {"companies": comps})
    cov = core.read_json(p["coverage"], default={})
    cov.update({"channels": channels, "cuts": cuts, "seen": seen, "notes": "\n".join(notes),
                "lanes": status})
    core.write_json(p["coverage"], cov)
    return comps, status


def cmd_merge(args):
    path = _discover_run(args.run)
    comps, status = merge(path)
    for st in status:
        print("  %-9s %-8s found %3d, only here %3d" % (st["lane"], st["status"], st["found"], st.get("only", 0)))
    print("[discover] merged %d compan%s into companies.json" % (len(comps), "y" if len(comps) == 1 else "ies"))
    return 0


def cmd_paths(args):
    path = _discover_run(args.run)
    for k, v in _paths(path).items():
        print("%s=%s" % (k, core.rel(v)))
    for lane in core.load_run(path).get("lanes") or []:
        print("lane_%s=%s" % (lane, core.rel(lane_file(path, lane))))
    return 0


def _validate(path, run):
    th = T.load(run["thesis"])
    p = _paths(path)
    cov = core.read_json(p["coverage"])
    probs = schema.validate_companies(core.read_json(p["companies"]))
    probs += schema.validate_coverage(cov, th)
    lanes_done = [l for l in run.get("lanes") or [] if os.path.exists(lane_file(path, l))]
    if lanes_done and not (cov.get("lanes") if isinstance(cov, dict) else None):
        probs.append(("ERROR", "lane files exist (%s) but were not merged — run `discover.py merge %s`"
                      % (", ".join(lanes_done), run["id"])))
    for lf in [l for l in run.get("lanes") or [] if l not in lanes_done]:
        probs.append(("WARN", "lane %r has no results file; it will show as not run" % lf))
    if T.version(th) != run.get("thesis_version"):
        probs.append(("WARN", "thesis %r changed since this run started (was %s, now %s)."
                      % (th["name"], run.get("thesis_version"), T.version(th))))
    return th, probs


def cmd_check(args):
    path = _discover_run(args.run)
    run = core.load_run(path)
    _, probs = _validate(path, run)
    ok = schema.report(probs, "discover")
    if ok:
        print("[discover] %s is valid." % args.run)
    return 0 if ok else 1


def human_only_for(geos):
    """Structured human-only checklist for the run's geographies (from sources.json)."""
    data = sourcing.load_sources()
    out = []
    for s in sourcing.human_only({"sources": data["always_on"]["sources"]}):
        out.append({"region": "Always-on", "name": s["name"], "access": s["access"],
                    "url": s.get("url", ""), "use": s.get("use", ""), "layer": "always-on",
                    "why": s.get("why") or {}, "agent_route": s.get("agent_route") or {}})
    for g in geos:
        r = sourcing.resolve_region(data, g)
        if not isinstance(r, dict):
            continue
        for s in sourcing.human_only(r):
            out.append({"region": r["name"], "name": s["name"], "access": s["access"],
                        "url": s.get("url", ""), "use": s.get("use", ""), "layer": s["layer"],
                        "confidence": s.get("confidence", ""),
                        "why": s.get("why") or {}, "agent_route": s.get("agent_route") or {}})
    return out


def cmd_close(args):
    path = _discover_run(args.run)
    run = core.load_run(path)
    th, probs = _validate(path, run)
    if not schema.report(probs, "discover"):
        return 1
    p = _paths(path)
    cov = core.read_json(p["coverage"])
    cov["human_only"] = human_only_for(run["scope"].get("geography") or [])
    cov["undecided_filters"] = [
        {"id": f["id"], "label": f.get("label", ""), "region": f.get("region", "")}
        for f in schema.undecided_filters(th)]
    core.write_json(p["coverage"], cov)
    run["status"] = "closed"
    core.log_event(run, "closed", kept=len(core.read_json(p["companies"])["companies"]),
                   cut=len(cov.get("cuts") or []))
    names.assign(path, run, save=False)
    core.save_run(path, run)
    render.render_landscape(path)
    print("[discover] %s closed -> %s" % (args.run, core.rel(p["view"])))
    return 0


def cmd_send(args):
    path = _discover_run(args.run)
    comps = core.read_json(_paths(path)["companies"])["companies"]
    by = {c["slug"]: c for c in comps}
    missing = [s for s in args.slugs if s not in by]
    if missing:
        sys.exit("[discover] not in %s: %s" % (args.run, ", ".join(missing)))
    import evaluate
    picked = [dict(by[s], origin={"discover_run": args.run}) for s in args.slugs]
    rid = evaluate.create_run(picked, args.thesis or core.load_run(path)["thesis"],
                              origin=args.run)
    print("[discover] %d compan%s sent to evaluate run %s"
          % (len(picked), "y" if len(picked) == 1 else "ies", rid))
    return 0


def cmd_list(args):
    for rid in core.list_runs("discover"):
        run = core.load_run(core.run_dir("discover", rid))
        n = len(core.read_json(os.path.join(core.run_dir("discover", rid), "companies.json"),
                               default={"companies": []})["companies"])
        sc = run.get("scope") or {}
        print("  %-16s %-7s %3d companies  %s / %s  [thesis %s]" % (
            rid, run.get("status"), n, ", ".join(sc.get("industry") or []) or "—",
            ", ".join(sc.get("geography") or []) or "—", run.get("thesis")))
    return 0


def main():
    ap = argparse.ArgumentParser(prog="discover.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("--industry", required=True, help="comma-separated")
    n.add_argument("--geo", required=True, help="comma-separated")
    n.add_argument("--thesis")
    n.add_argument("--hunt", nargs="*")
    n.add_argument("--note")
    n.add_argument("--depth", choices=DEPTHS, default="wide", help="wide: all 6 lanes (default); quick: 3")
    n.add_argument("--problem", default="", help="a problem to search from instead of an industry label")
    n.add_argument("--thesis-hunt", action="store_true", help="use the thesis's hunt coordinates")
    n.set_defaults(fn=cmd_new)
    for name, fn in (("paths", cmd_paths), ("check", cmd_check), ("close", cmd_close), ("merge", cmd_merge)):
        s = sub.add_parser(name); s.add_argument("run"); s.set_defaults(fn=fn)
    s = sub.add_parser("send"); s.add_argument("run"); s.add_argument("slugs", nargs="+")
    s.add_argument("--thesis"); s.set_defaults(fn=cmd_send)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
