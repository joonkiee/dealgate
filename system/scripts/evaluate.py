#!/usr/bin/env python3
"""evaluate.py — the evaluate mode: line up evidence for and against each thesis criterion.

Input is one or more companies (typed in, or sent from a discover run) and a
thesis. Output is a matrix — rows are companies, columns are the thesis
criteria — where every cell holds evidence for, evidence against, gaps and
conflicts, each item graded and sourced. The cell's verdict is left to the
person; it is stored in decider.json, which no agent-facing step writes.

Hard filters are SHOWN here (met / not-met / unknown), never applied: the person
brought these companies on purpose, and hiding one would be the tool deciding.

    evaluate.py new --company "Acme Robotics | Series A" --company "Beta Labs" [--thesis default]
    evaluate.py paths <run>
    evaluate.py check <run>          # validate evidence.json
    evaluate.py close <run>          # validate and render matrix.html + report.html
    evaluate.py personas <run>       # optional: merge investor-lens files, re-render
    evaluate.py thin <run>           # cells worth one more pass (empty, company-only, one source, blocked)
    evaluate.py add <run> <file> ... [--notes notes.md]   # new material after the run: records what changes
    evaluate.py decide <run> --import <export.json>   # the PERSON's calls, from the page
    evaluate.py list
"""
import argparse
import os
import re
import sys

import checks
import core
import names
import render
import schema
import thesis as T


def paths(path):
    return {
        "run": path,
        "companies": os.path.join(path, "companies.json"),
        "evidence": os.path.join(path, "evidence.json"),
        "decider": os.path.join(path, "decider.json"),
        "personas": os.path.join(path, "personas.json"),
        "report": os.path.join(path, "report.html"),
        "input": os.path.join(path, "input"),
        "view": os.path.join(path, "matrix.html"),
    }


BASES = ("public", "materials")
MAX_MATERIAL_BYTES = 60 * 1024 * 1024


def create_run(companies, thesis_name=None, origin=None, basis="public", deal=None):
    """Open an evaluate run.

    basis "public": no contact yet — public sources only (the default).
    basis "materials": after a first contact — the company's own material (deck, notes from the
    call) is in input/, and the run tests its claims against the public record.
    deal: the terms the person typed ({round, valuation}); shown on the pages, never judged.
    """
    if basis not in BASES:
        sys.exit("[evaluate] basis must be one of %s" % ", ".join(BASES))
    th = T.load(thesis_name)
    for line in T.banner(th):
        print(line)
    rid, path = core.new_run("evaluate")
    os.makedirs(os.path.join(path, "input"))
    run = {
        "mode": "evaluate", "id": rid, "status": "open",
        "thesis": th["name"], "thesis_version": T.version(th),
        "origin": origin or "typed", "basis": basis,
        "created_at": core.now_iso(), "language": core.lang("artifacts"),
    }
    deal = {k: str(v).strip()[:120] for k, v in (deal or {}).items()
            if k in ("round", "valuation") and str(v or "").strip()}
    if deal:
        run["deal"] = dict(deal, by="the person")
    core.log_event(run, "created", companies=[c["slug"] for c in companies])
    core.save_run(path, run)
    p = paths(path)
    core.write_json(p["companies"], {"companies": companies})
    core.write_json(p["evidence"], {"cells": [], "filters": []})
    names.assign(path)
    if th.get("stages"):
        for slug, a in T.applicable(th, companies).items():
            print("stage %s: %s" % (slug, ("%s (%s, %s)" % (a["stage"], a["round"], a["how"])) if a["stage"]
                                    else "not known yet — the screener finds the round first; until then every criterion applies"))
    print("run_id=%s" % rid)
    print("run_dir=%s" % core.rel(path))
    if basis == "materials":
        print("basis=materials   (after first contact: the company's material goes in %s)" % core.rel(p["input"]))
    else:
        print("input_dir=%s   (optional — empty is normal; never ask for a data room)"
              % core.rel(p["input"]))
    return rid


def safe_filename(name):
    base = os.path.basename((name or "").replace("\\", "/")).strip().lstrip(".")
    base = re.sub(r"[^\w.\- ()가-힣]", "_", base)[:120]
    if base.lower() == "inventory.md":  # written by ingest; an upload must not be overwritten by it
        base = "INVENTORY-upload.md"
    return base or "file"


def attach(run_path, files=(), notes=""):
    """Put the person's material into input/ and write the inventory.

    files: [(name, bytes)]. notes: the person's own notes from the call, saved as a file so
    the screener cites it like any other input (input:meeting-notes.md, self-reported).
    """
    import ingest
    indir = paths(run_path)["input"]
    os.makedirs(indir, exist_ok=True)
    files = list(files)
    if sum(len(d) for _, d in files) > MAX_MATERIAL_BYTES:  # checked before anything is written
        raise ValueError("material is larger than %d MB" % (MAX_MATERIAL_BYTES // 1024 // 1024))
    written = []
    for name, data in files:
        fn, i = safe_filename(name), 2
        stem, ext = os.path.splitext(fn)
        while os.path.exists(os.path.join(indir, fn)):
            fn, i = "%s-%d%s" % (stem, i, ext), i + 1
        with open(os.path.join(indir, fn), "wb") as f:
            f.write(data)
        written.append(fn)
    if (notes or "").strip():
        fn, i = "meeting-notes.md", 2
        while os.path.exists(os.path.join(indir, fn)):
            fn, i = "meeting-notes-%d.md" % i, i + 1
        with open(os.path.join(indir, fn), "w", encoding="utf-8") as f:
            f.write("# Notes from the call (written by the person)\n\n"
                    "Self-reported: this is what the company said, as the person noted it.\n\n"
                    + notes.strip() + "\n")
        written.append(fn)
    ingest.build(os.path.basename(run_path), run_path)
    return written


def add_material(run_path, files=(), notes=""):
    """New material after the run (a second meeting, an updated deck). The files join input/,
    the run becomes an after-contact run, and the refs already on record are noted so the page can
    show which cells the material changed — and which of the person's calls came before it."""
    comps = core.read_json(paths(run_path)["companies"]).get("companies") or []
    if len(comps) != 1:
        raise ValueError("new material goes to a run of one company")
    if not files and not (notes or "").strip():
        raise ValueError("add the material or your notes")
    before = checks.snapshot(core.read_json(paths(run_path)["evidence"], default={"cells": []}))
    written = attach(run_path, files, notes)
    run = core.load_run(run_path)
    if run.get("basis") != "materials":
        core.log_event(run, "basis_changed", to="materials")
        run["basis"] = "materials"
    run.setdefault("updates", []).append({"at": core.now_iso(), "files": written,
                                          "refs_before": {c["slug"]: before.get(c["slug"], []) for c in comps}})
    run["status"] = "open"
    core.log_event(run, "material_added", files=written)
    core.save_run(run_path, run)
    names.assign(run_path)
    return written


def cmd_thin(args):
    path = _evaluate_run(args.run)
    ev = core.read_json(paths(path)["evidence"])
    comps = core.read_json(paths(path)["companies"]).get("companies") or []
    out = checks.thin_cells(ev, T.columns(T.load(core.load_run(path)["thesis"]), comps))
    core.write_json(os.path.join(path, "work", "recheck.json"), {"cells": out, "at": core.now_iso()})
    if not out:
        print("[evaluate] no thin cells in %s." % args.run)
        return 0
    for c in out:
        print("  %s × %s: %s" % (c["company"], c["criterion"], ", ".join(c["reasons"])))
    print("[evaluate] %d cell(s) -> %s" % (len(out), core.rel(os.path.join(path, "work", "recheck.json"))))
    return 0


def cmd_add(args):
    path = _evaluate_run(args.run)
    files = []
    for f in args.files:
        with open(f, "rb") as fh:
            files.append((os.path.basename(f), fh.read()))
    notes = ""
    if args.notes:
        with open(args.notes, encoding="utf-8") as fh:
            notes = fh.read()
    try:
        written = add_material(path, files, notes)
    except ValueError as e:
        sys.exit("[evaluate] %s" % e)
    print("[evaluate] added %s to %s. Next: /evaluate update %s" % (", ".join(written), args.run, args.run))
    return 0


def cmd_new(args):
    if not args.company:
        sys.exit("[evaluate] name at least one --company")
    if args.basis == "materials" and len(args.company) != 1:
        sys.exit("[evaluate] an after-contact run is for one company at a time")
    comps = companies_from_names(args.company)
    create_run(comps, args.thesis, basis=args.basis,
               deal={"round": (comps[0].get("raising") if len(comps) == 1 else ""), "valuation": args.valuation})
    return 0


def companies_from_names(names, detail="named by the person"):
    """Company stubs from typed names; duplicates (by slug) collapse to one.

    "Acme | Series A" also records the round the person says the company is raising, which
    decides which stage's criteria apply (a thesis built from several stage presets).
    """
    comps, seen = [], set()
    for raw in names:
        name, _, raising = (raw or "").partition("|")
        name, raising = name.strip(), raising.strip()
        slug = core.slugify(name)
        if not name or slug in seen:
            continue
        seen.add(slug)
        c = {"slug": slug, "name": name, "found_via": {"layer": "given", "detail": detail}}
        if raising:
            c["raising"] = raising
            c["raising_source"] = "given by the person"
        comps.append(c)
    return comps


def _evaluate_run(run_id):
    mode, path = core.find_run(run_id)
    if mode != "evaluate":
        sys.exit("[evaluate] %s is a discover run" % run_id)
    return path


def cmd_paths(args):
    path = _evaluate_run(args.run)
    for k, v in paths(path).items():
        print("%s=%s" % (k, core.rel(v)))
    print("assumptions=%s" % core.rel(os.path.join(path, "work", "assumptions.md")))
    th = T.load(core.load_run(path)["thesis"])
    if th.get("stages"):
        comps = core.read_json(paths(path)["companies"])["companies"]
        for slug, a in T.applicable(th, comps).items():
            print("applies %s=%s  [%s]" % (slug, " ".join(a["criteria"]),
                                           a["stage"] or "stage %s: every criterion" % a["how"]))
    return 0


def validate(path):
    run = core.load_run(path)
    th = T.load(run["thesis"])
    p = paths(path)
    comps = core.read_json(p["companies"])
    ev = core.read_json(p["evidence"])
    probs = schema.validate_companies(comps)
    probs += schema.validate_evidence(ev, th, comps)
    if os.path.exists(p["decider"]):
        probs += schema.validate_decider(core.read_json(p["decider"]))
    if os.path.exists(p["personas"]):
        probs += schema.validate_personas(core.read_json(p["personas"]), ev)
    if th.get("stages") and isinstance(ev, dict):
        cells = ev.get("cells") or []
        for slug, a in T.applicable(th, comps.get("companies") or []).items():
            if a["how"] == "unknown" and any(c.get("company") == slug for c in cells):
                probs.append(("WARN", "%s: no round recorded in companies.json, so every stage's "
                                      "criteria show as applicable (and empty ones become questions). "
                                      "Copy the screener's `stage` into the company record." % slug))
    if isinstance(ev, dict):
        areas = sorted({c.get("criterion") for c in ev.get("cells") or []} & set(schema.AREAS))
        if areas and run.get("basis") != "materials":
            probs.append(("ERROR", "diligence checks (%s) belong to an after-contact run; this one is "
                                   "basis %s" % (", ".join(areas), run.get("basis") or "public")))
        # refs are never removed or renumbered, also not by an update merged into the run
        now = checks.snapshot(ev)
        for u in run.get("updates") or []:
            for co, refs in (u.get("refs_before") or {}).items():
                gone = sorted(set(refs) - set(now.get(co) or []))
                if gone:
                    probs.append(("ERROR", "%s: refs %s were on record before new material was added "
                                           "and are gone now — merge adds, it never removes or "
                                           "renumbers" % (co, ", ".join(gone[:8]))))
    if T.version(th) != run.get("thesis_version"):
        probs.append(("WARN", "thesis %r changed since this run started (was %s, now %s). "
                              "Criteria may not match the evidence." %
                      (th["name"], run.get("thesis_version"), T.version(th))))
    return run, probs


def cmd_check(args):
    _, probs = validate(_evaluate_run(args.run))
    ok = schema.report(probs, "evaluate")
    if ok:
        print("[evaluate] %s is valid." % args.run)
    return 0 if ok else 1


def cmd_close(args):
    path = _evaluate_run(args.run)
    run, probs = validate(path)
    if not schema.report(probs, "evaluate"):
        return 1
    run["status"] = "closed"
    # stamp each update when its evidence has landed, so the page can tell which calls came first
    now = checks.snapshot(core.read_json(paths(path)["evidence"]))
    for u in run.get("updates") or []:
        if not u.get("merged_at") and any(set(now.get(co) or []) - set(refs)
                                          for co, refs in (u.get("refs_before") or {}).items()):
            u["merged_at"], u["refs_after"] = core.now_iso(), now
    core.log_event(run, "rendered")
    names.assign(path, run, save=False)
    core.save_run(path, run)
    render.render_matrix(path)
    print("[evaluate] %s -> %s, %s" % (args.run, core.rel(paths(path)["view"]),
                                       core.rel(paths(path)["report"])))
    return 0


def cmd_personas(args):
    """Merge the optional investor-lens files (work/persona-<id>.json) into personas.json."""
    path = _evaluate_run(args.run)
    work = os.path.join(path, "work")
    cells = []
    found = []
    for pid in schema.PERSONAS:
        f = os.path.join(work, "persona-%s.json" % pid)
        if os.path.exists(f):
            found.append(pid)
            for c in core.read_json(f).get("cells") or []:
                c["persona"] = pid
                cells.append(c)
    if not found:
        sys.exit("[evaluate] no work/persona-*.json files in %s" % args.run)
    doc = {"personas": [dict(id=k, **schema.PERSONAS[k]) for k in found], "cells": cells,
           "note": "AI-simulated lenses inspired by each investor's public thinking. Not their views."}
    probs = schema.validate_personas(doc, core.read_json(paths(path)["evidence"]))
    if not schema.report(probs, "personas"):
        return 1
    core.write_json(paths(path)["personas"], doc)
    render.render_matrix(path)
    print("[evaluate] %d lens view(s) from %s added to %s and both pages re-rendered."
          % (len(cells), ", ".join(found), args.run))
    return 0


def cmd_decide(args):
    """Import the person's calls exported from matrix.html.

    This is the person's act. It is deliberately left off the permission
    allowlist, so an agent running it triggers a prompt every time.
    """
    path = _evaluate_run(args.run)
    exp = core.read_json(args.import_file)
    if not isinstance(exp, dict) or exp.get("run") != args.run:
        sys.exit("[evaluate] that export belongs to run %r, not %r"
                 % (exp.get("run") if isinstance(exp, dict) else None, args.run))
    dec = {"run": args.run, "cells": exp.get("cells") or {},
           "companies": exp.get("companies") or {}, "history": exp.get("history") or [],
           "imported_at": core.now_iso(), "by": core.decider()}
    if not schema.report(schema.validate_decider(dec), "decider"):
        return 1
    core.write_json(paths(path)["decider"], dec)
    render.render_matrix(path)
    print("[evaluate] %d call(s) recorded for %s; matrix and report pages re-rendered."
          % (len([v for v in dec["cells"].values() if v.get("call")]), args.run))
    return 0


def cmd_list(args):
    for rid in core.list_runs("evaluate"):
        path = core.run_dir("evaluate", rid)
        run = core.load_run(path)
        comps = core.read_json(os.path.join(path, "companies.json"), default={"companies": []})
        print("  %-16s %-7s %s  [thesis %s]" % (
            rid, run.get("status"),
            ", ".join(c["name"] for c in comps["companies"]) or "—", run.get("thesis")))
    return 0


def main():
    ap = argparse.ArgumentParser(prog="evaluate.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new"); n.add_argument("--company", action="append")
    n.add_argument("--basis", choices=BASES, default="public",
                   help="public: research only (no contact yet); materials: after a first contact, "
                        "with the company's deck / notes in input/")
    n.add_argument("--valuation", help="the valuation the person was quoted (shown, never judged)")
    n.add_argument("--thesis"); n.set_defaults(fn=cmd_new)
    for name, fn in (("paths", cmd_paths), ("check", cmd_check), ("close", cmd_close),
                     ("personas", cmd_personas), ("thin", cmd_thin)):
        s = sub.add_parser(name); s.add_argument("run"); s.set_defaults(fn=fn)
    d = sub.add_parser("decide"); d.add_argument("run")
    d.add_argument("--import", dest="import_file", required=True); d.set_defaults(fn=cmd_decide)
    a = sub.add_parser("add"); a.add_argument("run"); a.add_argument("files", nargs="*")
    a.add_argument("--notes"); a.set_defaults(fn=cmd_add)
    sub.add_parser("list").set_defaults(fn=cmd_list)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
