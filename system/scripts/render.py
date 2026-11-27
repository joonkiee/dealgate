#!/usr/bin/env python3
"""render.py — turn a run's JSON into one self-contained HTML page.

The page is generated, never hand-written by an agent: the JSON is the truth
and the page is a view of it. The run's data is injected as
<script type="application/json"> and drawn by the plain JavaScript in
`system/view/`, inlined so the file opens anywhere with nothing else beside it.
A desktop shell can later load the same file in a webview and swap the
localStorage save for a file write in one place (`store` in common.js).

Anchoring guards built into the view — do not "improve" them away:
  * evidence for and against sit side by side at the same visual weight;
  * cell shading shows HOW MUCH evidence there is, never which way it points;
  * there is no fit-ordered sort; rows can be ordered by the person's own
    calls only after they have made some;
  * empty cells say so — blank is a valid state;
  * investor lenses (personas.json) are optional, folded by default, labelled as
    AI-simulated, and kept out of evidence.json;
  * nothing adds the person's calls up into one verdict — the next step per
    company is a separate choice of theirs;
  * the report is an investment memo holding only the person's own words (thesis line,
    memo text, calls, notes) next to the evidence; each criterion sits in the section its
    checkpoint answers, in thesis order within it, and calls are never counted up.

    render.py landscape <discover-run-dir>
    render.py matrix <evaluate-run-dir>      # writes matrix.html and report.html
"""
import argparse
import html
import json
import os
import sys

import checks
import core
import schema
import names
import narrate
import sourcing
import thesis as T
import translate

VIEW_DIR = os.path.join(core.SYSTEM_DIR, "view")

TEMPLATE = """<!doctype html>
<html lang="%(lang)s">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="generator" content="dealgate render.py">
<title>%(title)s</title>
<style>
%(css)s
</style>
</head>
<body data-kind="%(kind)s">
<nav id="pnav" class="pnav"></nav>
<div id="app"><noscript>This page needs JavaScript to draw the data embedded in it.</noscript></div>
<aside id="panel" hidden></aside>
<div id="scrim" hidden></div>
<script id="data" type="application/json">%(data)s</script>
<script>
%(js)s
</script>
</body>
</html>
"""


def _asset(name):
    with open(os.path.join(VIEW_DIR, name), "r", encoding="utf-8") as f:
        return f.read()


def embed(data):
    """JSON safe inside a <script> element."""
    return (json.dumps(data, ensure_ascii=False)
            .replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def _catalog_text():
    """The thesis catalog's own wording in both languages, so a criterion the person took from the
    catalog unchanged reads in the reader's language: {"en": {ko text: en text}, "ko": {en text: ko text}}."""
    path = os.path.join(core.SYSTEM_DIR, "thesis-catalog.json")
    out = {"en": {}, "ko": {}}
    if not os.path.exists(path):
        return out
    for cp in core.read_json(path).get("checkpoints") or []:
        for f in ("label", "hint", "good", "worry", "short"):
            v = cp.get(f)
            if isinstance(v, dict) and v.get("en") and v.get("ko"):
                out["en"][v["ko"]] = v["en"]
                out["ko"][v["en"]] = v["ko"]
    return out


def page(title, kind, data, js_names):
    data = dict(data, ui_lang=core.lang("ui"), menu_ko=sourcing.load_menu().get("labels_ko") or {},
                catalog_text=_catalog_text())
    js = "\n".join(_asset(n) for n in ["common.js", "i18n.js"] + list(js_names) + ["chat.js"])
    return TEMPLATE % {
        "lang": html.escape(core.lang("ui")), "title": html.escape(title),
        "kind": kind, "css": _asset("view.css"), "data": embed(data), "js": js,
    }


def extract(html_text):
    """The data block back out of a rendered page (used by tests: view == JSON)."""
    start = html_text.index('<script id="data" type="application/json">') + \
        len('<script id="data" type="application/json">')
    end = html_text.index("</script>", start)
    return json.loads(html_text[start:end].replace("<\\/", "</"))


def banner_data(th):
    """The thesis warnings as data, so the page can word them in the reader's language."""
    return {"thesis": th["name"], "pending": T.pending(th),
            "undecided": [f.get("region") or f.get("label") or f["id"] for f in schema.undecided_filters(th)]}


def landscape_data(run_dir):
    run = core.load_run(run_dir)
    th = T.load(run["thesis"])
    stage_f = next((f for f in th.get("hard_filters") or [] if f.get("kind") == "stage"), {})
    return {
        "kind": "landscape",
        "run": dict(run, titles=names.titles(run, run_dir)),
        "thesis": {"name": th["name"], "version": T.version(th),
                   "flag_stages": stage_f.get("flag", []) if stage_f.get("enabled") else [],
                   "undecided_regions": sorted({f.get("region") for f in schema.undecided_filters(th)
                                                if f.get("region")})},
        "banner": T.banner(th),
        "banner_data": banner_data(th),
        "companies": core.read_json(os.path.join(run_dir, "companies.json"))["companies"],
        "coverage": core.read_json(os.path.join(run_dir, "coverage.json")),
        "lane_names": {k: {"en": v["en"], "ko": v["ko"], "finds": v.get("finds") or {}}
                       for k, v in (sourcing.lane_defs().get("defs") or {}).items()},
        "i18n": translate.load(run_dir),
        "generated_at": core.now_iso(),
    }


def matrix_data(run_dir):
    run = core.load_run(run_dir)
    th = T.load(run["thesis"])
    ev = core.read_json(os.path.join(run_dir, "evidence.json"))
    # Belt and braces: the validators already refuse this, but the view is the
    # last place a forged call could reach the person, so it checks again.
    for cell in ev.get("cells") or []:
        if cell.get("decider") is not None:
            sys.exit("[render] refused: evidence.json carries a decider value. "
                     "Only decider.json — the person's own export — may.")
    dec_path = os.path.join(run_dir, "decider.json")
    dec = core.read_json(dec_path) if os.path.exists(dec_path) else {"cells": {}}
    comps = core.read_json(os.path.join(run_dir, "companies.json"))["companies"]
    per_path = os.path.join(run_dir, "personas.json")
    personas = core.read_json(per_path) if os.path.exists(per_path) else {"personas": [], "cells": []}
    appl = T.applicable(th, comps)
    crit = [c["id"] for c in th.get("criteria") or []]
    return {
        "kind": "matrix",
        "run": dict(run, titles=names.titles(run, run_dir)),
        "thesis": {"name": th["name"], "version": T.version(th),
                   "criteria": th.get("criteria") or [],
                   "stages": th.get("stages") or [],
                   "hard_filters": th.get("hard_filters") or []},
        "applicable": appl,
        "banner": T.banner(th),
        "banner_data": banner_data(th),
        "companies": comps,
        "evidence": ev,
        "decider": dec,
        "personas": personas,
        # worked out here from the evidence, never written by an agent (see checks.py)
        "claims": checks.claim_checks(ev),
        "thin": checks.thin_cells(ev, {s: a["criteria"] for s, a in appl.items()}),
        "updates": checks.updates(run, ev, dec),
        "areas": [a for a in schema.AREAS if a not in crit
                  and any(c.get("criterion") == a for c in ev.get("cells") or [])],
        "area_ids": [a for a in schema.NO_CALL if a not in crit],
        # the memo section each criterion answers, and the prose written from the person's calls
        # (narrative.json, checked by narrate.py; stale when its basis no longer matches)
        "memo_map": narrate.section_map(th),
        "narrative": _narrative(run_dir, comps),
        "i18n": translate.load(run_dir),
        "generated_at": core.now_iso(),
    }


def _narrative(run_dir, comps):
    path = os.path.join(run_dir, "narrative.json")
    if not os.path.exists(path):
        return {}
    data = core.read_json(path).get("companies") or {}
    out, recs = {}, None
    for c in comps:
        rec = data.get(c["slug"])
        if rec:
            recs = recs or narrate.load(run_dir)
            out[c["slug"]] = dict(rec, stale=rec.get("basis") != narrate.basis(narrate.packet(run_dir, c["slug"], recs)))
    return out


def build(run_dir, view):
    """The HTML for one view, from the run's current JSON (nothing written)."""
    if view == "landscape":
        d = landscape_data(run_dir)
        return page("Landscape · %s" % d["run"]["id"], "landscape", d, ["landscape.js"])
    if view not in EVALUATE_VIEWS:
        raise ValueError(view)
    return _evaluate_page(view, matrix_data(run_dir))


# view -> (title, page script). Both share matrix_data: the matrix is where the person judges,
# the report is where their calls, next step and thesis line are read (and edited).
EVALUATE_VIEWS = {"matrix": ("Evidence matrix", "matrix.js"),
                  "report": ("Report", "report.js")}


def _evaluate_page(view, d):
    title, js = EVALUATE_VIEWS[view]
    return page("%s · %s" % (title, d["run"]["id"]), view, dict(d, kind=view), ["calls.js", js])


def render_landscape(run_dir):
    out = os.path.join(run_dir, "landscape.html")
    core.write_text(out, build(run_dir, "landscape"))
    return out


def render_matrix(run_dir):
    """Renders both evaluate pages from the same data: the matrix (where the person judges) and
    the report (their calls, next step and thesis line with the evidence under them)."""
    d = matrix_data(run_dir)  # read and checked once, drawn twice
    for view in EVALUATE_VIEWS:
        core.write_text(os.path.join(run_dir, view + ".html"), _evaluate_page(view, d))
    old = os.path.join(run_dir, "decisions.html")  # folded into the report; never leave a stale copy
    if os.path.exists(old):
        os.remove(old)
    return os.path.join(run_dir, "matrix.html")


def main():
    ap = argparse.ArgumentParser(prog="render.py")
    ap.add_argument("view", choices=("landscape", "matrix"))
    ap.add_argument("run_dir")
    args = ap.parse_args()
    fn = render_landscape if args.view == "landscape" else render_matrix
    print("[render] %s" % core.rel(fn(os.path.abspath(args.run_dir))))
    return 0


if __name__ == "__main__":
    sys.exit(main())
