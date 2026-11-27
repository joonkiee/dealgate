"""server.py — the local dealgate app: one page in your browser, nothing online.

    python3 app.py            # from the repository root; opens http://127.0.0.1:8765

What it does
  * serves the app screen (thesis editor, start a discover / evaluate run, run list, job log)
    and the generated run pages;
  * saves the person's calls and next steps straight from the pages (no export / import);
  * starts runs by calling the Claude Code CLI on this machine (`claude -p ...`), which uses
    the person's own Claude login — no API key, no server, no cost beyond their plan. If the
    CLI is not installed, the app shows the exact command to paste into Claude Code instead.

Safety
  * binds to 127.0.0.1 only and refuses other Host headers (DNS rebinding);
  * every write needs the per-launch token embedded in the pages it serves, so another site
    open in the same browser cannot post to it;
  * the same validators as the scripts run on every write — the app cannot store a call in
    evidence.json, a cut on an undecided filter, or a thesis that does not validate.
"""
import base64
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(os.path.dirname(APP_DIR), "scripts")
VIEW = os.path.join(os.path.dirname(APP_DIR), "view")
STATIC = os.path.join(APP_DIR, "static")
sys.path.insert(0, SCRIPTS)

import apifetch  # noqa: E402
import core  # noqa: E402
import render  # noqa: E402
import narrate  # noqa: E402
import schema  # noqa: E402
import sourcing  # noqa: E402
import themes  # noqa: E402
import thesis as T  # noqa: E402
import translate  # noqa: E402
import names  # noqa: E402
import evaluate as EV  # noqa: E402
import discover as DS  # noqa: E402
import traceback  # noqa: E402

TOKEN = secrets.token_urlsafe(18)
JOBS = {}
JOBS_LOCK = threading.Lock()
SLUG_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")

# Tools a headless run may use beyond .claude/settings.json, whose allowlist already
# names the script subcommands (and leaves the person's acts off). The guard hook
# still runs, so decider.json and the app's own API stay out of reach.
# "Task" and "Agent" are the same subagent tool under its older and newer name.
ALLOWED_TOOLS = ["WebSearch", "WebFetch", "Read", "Write", "Edit", "Glob", "Grep", "Task", "Agent"]


def allowed_tools():
    """The tools a headless run may use without asking: the fixed list above plus the Bash rules
    in .claude/settings.json. Passed on the command line as well, because a headless `claude -p`
    does not always pick up the project allowlist, and then every pipeline script is refused
    ("requires approval") with no one there to approve it. The person's own acts are not in
    that list, so they still ask (and are refused headless) as before."""
    try:
        with open(os.path.join(core._CODE_ROOT, ".claude", "settings.json"), encoding="utf-8") as f:
            rules = json.load(f).get("permissions", {}).get("allow") or []
    except (OSError, ValueError):
        rules = []
    # apifetch.py reads the person's free API keys from the environment the app sets; it is
    # read-only (GET, https) and never prints a key.
    # translate.py only reads the run and writes work/i18n/ (a reading aid beside the record).
    # evaluate.py thin only reads evidence.json and writes work/recheck.json.
    extra = ["Bash(python3 system/scripts/apifetch.py:*)", "Bash(python3 system/scripts/translate.py:*)",
             "Bash(python3 system/scripts/evaluate.py thin:*)"]
    return ALLOWED_TOOLS + [r for r in rules if isinstance(r, str) and r.startswith("Bash(")] + \
        [r for r in extra if r not in rules]


def keys_path():
    """Outside the repo and the data root on purpose: a headless run works inside the project
    folder, so a key file there could be read by an agent's Read/Grep. Override with
    DEALGATE_KEYS_FILE (the tests do)."""
    return os.environ.get("DEALGATE_KEYS_FILE") or \
        os.path.join(os.path.expanduser("~"), ".config", "dealgate", "keys.json")


def read_keys():
    keys = core.read_json(keys_path(), default={})
    return keys if isinstance(keys, dict) else {}


def write_keys(keys):
    """Atomic, and readable by the owner only (keys.json sits outside the project folder and
    outside any route the app serves)."""
    path = keys_path()
    d = os.path.dirname(path)
    os.makedirs(d, mode=0o700, exist_ok=True)
    tmp = os.path.join(d, ".keys.json.%s.tmp" % secrets.token_hex(6))
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(keys, f, indent=2, ensure_ascii=False)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def key_catalog():
    """Free API keys that some sources need, with the sources that use them. Values never leave
    the server: the page only learns whether a key is set."""
    data = sourcing.load_sources()
    have = read_keys()
    out = {}
    groups = [("Always-on", data["always_on"]["sources"])] + \
             [(r["name"], [s for lid in r["sources"] for s in r["sources"][lid]]) for r in data["regions"]]
    for reg, srcs in groups:
        for s in srcs:
            k = s.get("key")
            if k:
                e = out.setdefault(k, {"name": k, "set": bool(have.get(k)), "sources": []})
                e["sources"].append("%s (%s)" % (s["name"], reg))
    return sorted(out.values(), key=lambda x: x["name"].lower())


def child_env(keys=True):
    """Environment for a headless run. The python3 that runs this app goes first on PATH, so
    the agent's `python3 system/scripts/...` uses the same interpreter. On a Mac where the
    Claude CLI runs under Rosetta, the /usr/bin/python3 stub fails (xcrun: missing x86_64).
    The person's free API keys go in only for an agent run (for apifetch.py), never for the
    validate-and-render scripts, which do not fetch."""
    env = dict(os.environ, DEALGATE_ROOT=core.PROJECT_ROOT)
    for k, v in (read_keys() if keys else {}).items():
        if isinstance(k, str) and isinstance(v, str) and apifetch.key_ok(v.strip()):
            env[apifetch.env_name(k)] = v.strip()
    here = os.path.dirname(os.path.realpath(sys.executable))
    if here and os.path.basename(sys.executable).startswith("python3"):
        env["PATH"] = here + os.pathsep + env.get("PATH", "")
    return env


def finish_run(rid):
    """Validate and render a run whose agent stopped before `close` (the person's click, or
    automatically when a job ends). Same scripts the agent would run; nothing is judged.
    Returns (ok, output)."""
    mode, path = core.find_run(rid)
    script = os.path.join(core._CODE_ROOT, "system", "scripts", mode + ".py")
    steps = []
    if mode == "evaluate":
        # Lens files the merge has not taken in yet: none merged, or written after the last merge
        # (a lenses job re-run on a closed run).
        lens = [os.path.join(path, "work", "persona-%s.json" % pid) for pid in schema.PERSONAS]
        lens = [os.path.getmtime(f) for f in lens if os.path.isfile(f)]
        merged = os.path.join(path, "personas.json")
        if lens and (not os.path.exists(merged) or max(lens) > os.path.getmtime(merged)):
            steps.append("personas")
    steps.append("close")
    out = []
    env = child_env(keys=False)
    # A translation the agent filled but did not fold in: fold it in before the pages are drawn.
    d = os.path.join(path, "work", "i18n")
    for f in sorted(os.listdir(d)) if os.path.isdir(d) else []:
        if f.endswith(".todo.json") and f[:-10] in core.UI_LANGS:
            p = subprocess.run([sys.executable, os.path.join(core._CODE_ROOT, "system", "scripts", "translate.py"),
                                "merge", rid, "--lang", f[:-10]], cwd=core._CODE_ROOT, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=120)
            out.append(p.stdout.strip())
    for step in steps:
        try:
            p = subprocess.run([sys.executable, script, step, rid], cwd=core._CODE_ROOT, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=300)
        except subprocess.TimeoutExpired:
            out.append("%s.py %s %s did not finish within 300 s" % (mode, step, rid))
            return False, "\n".join(out)
        out.append(p.stdout.strip())
        if p.returncode != 0:
            return False, "\n".join(out)
    return True, "\n".join(out)


def jobs_dir():
    d = os.path.join(core.RUNS_DIR, ".jobs")
    os.makedirs(d, exist_ok=True)
    return d


def ui_lang(body):
    """The language the person is looking at (the page sends it), else the configured one."""
    v = (body or {}).get("lang")
    return v if v in core.UI_LANGS else core.lang("ui")


def claude_path():
    return shutil.which("claude")


# ── state ────────────────────────────────────────────────────────────────────

def thesis_summary(name):
    th = T.load(name)
    return {"name": th["name"], "pending": T.pending(th), "criteria": len(th.get("criteria") or []),
            "filters": len(th.get("hard_filters") or []), "version": T.version(th),
            "undecided": [f["id"] for f in schema.undecided_filters(th)], "regions_in": T.regions_in(th)}


def run_summary(mode, rid):
    path = core.run_dir(mode, rid)
    run = core.load_run(path)
    comps = core.read_json(os.path.join(path, "companies.json"), default={"companies": []})["companies"]
    out = {"id": rid, "mode": mode, "status": run.get("status"), "thesis": run.get("thesis"),
           "title": run.get("title") or names.auto_title(run, path), "title_by": run.get("title_by"),
           "titles": names.titles(run, path),
           "created_at": run.get("created_at"), "companies": [c.get("name") for c in comps]}
    if mode == "discover":
        out["scope"] = run.get("scope") or {}
        out["page"] = os.path.exists(os.path.join(path, "landscape.html"))
    else:
        ev = core.read_json(os.path.join(path, "evidence.json"), default={"cells": []})
        dec = core.read_json(os.path.join(path, "decider.json"), default={"cells": {}})
        out["cells"] = len(ev.get("cells") or [])
        out["calls"] = len([v for v in (dec.get("cells") or {}).values() if v.get("call")])
        out["lenses"] = os.path.exists(os.path.join(path, "personas.json"))
        out["page"] = os.path.exists(os.path.join(path, "matrix.html"))
        out["origin"] = run.get("origin")
        out["basis"] = run.get("basis") or "public"
        out["n_companies"] = len(comps)
        ups = run.get("updates") or []
        out["updated_at"] = ups[-1].get("at") if ups else None
    ident = run.get("identify")
    if ident and ident.get("status") != "confirmed":
        cf = core.read_json(os.path.join(path, "work", "candidates.json"), default={}) or {}
        out["identify"] = dict(ident, candidates=cf.get("candidates"), done=bool(cf.get("done", True)),
                               activity=identify_activity(rid))
    ui = core.lang("ui")
    out["tr_lang"] = ui if out["page"] and ui != (run.get("language") or core.lang("artifacts")) else None
    out["tr_missing"] = 0
    if out["tr_lang"]:  # offer it when there is none yet, or when much is left (a few new lines after close are fine)
        n = len(translate.missing(path, ui))
        out["tr_missing"] = n if (n >= 10 or not translate.load(path).get(ui)) else 0
    out["job"] = latest_job_for(rid)
    return out


def latest_job_for(rid):
    with JOBS_LOCK:
        mine = [j for j in JOBS.values() if j["run"] == rid]
    if not mine:
        return None
    j = sorted(mine, key=lambda x: x["started"])[-1]
    out = {"id": j["id"], "status": j["status"], "kind": j["kind"]}
    if j["status"] == "running":
        out.update(job_progress(j))
    return out


# ── progress: what step a running job is on, and roughly how long is left ───────────
# A guess, labelled as one. The step comes from the files each step leaves behind; the time
# comes from this computer's past runs when there are any, otherwise from a rough default.
DEFAULT_MINUTES = {"discover": 25.0, "evaluate_per_company": 12.0, "evaluate_fixed": 6.0, "lenses": 8.0, "translate": 6.0, "identify": 2.0, "update": 10.0, "memo": 12.0}


def _n_companies(run_path):
    return max(1, len(core.read_json(os.path.join(run_path, "companies.json"),
                                     default={"companies": []}).get("companies") or []))


def _past_seconds(kind, per_company):
    """Median duration of this computer's finished jobs of the same kind (per company for
    evaluate). None when there is no history yet."""
    with JOBS_LOCK:
        done = [j for j in JOBS.values() if j["kind"] == kind and j["status"] == "done"
                and j.get("ended") and j.get("started")]
    xs = []
    for j in done:
        d = j["ended"] - j["started"]
        if per_company:
            try:
                d /= _n_companies(core.run_dir("evaluate", j["run"]))
            except SystemExit:
                continue
        if d > 30:
            xs.append(d)
    if not xs:
        return None
    xs.sort()
    return xs[len(xs) // 2]


def job_progress(j):
    elapsed = time.time() - j["started"]
    kind = j["kind"]
    try:
        mode = "discover" if kind == "discover" else "evaluate"
        path = core.run_dir(mode, j["run"])
    except SystemExit:
        return {"elapsed": int(elapsed)}
    if kind == "evaluate":
        slugs = [c.get("slug") for c in core.read_json(os.path.join(path, "companies.json"),
                                                      default={"companies": []}).get("companies") or []]
        n = max(1, len(slugs))
        screened = sum(1 for s in slugs if os.path.exists(os.path.join(path, "work", "%s.json" % s)))
        verified = os.path.exists(os.path.join(path, "work", "verification.json"))
        integrated = bool(core.read_json(os.path.join(path, "evidence.json"), default={}).get("cells"))
        closed = os.path.exists(os.path.join(path, "matrix.html"))
        if closed:
            step, frac = "lenses" if os.path.exists(os.path.join(path, "work")) and any(
                f.startswith("persona-") for f in os.listdir(os.path.join(path, "work"))) else "closing", 0.95
        elif integrated:
            step, frac = "closing", 0.9
        elif verified:
            step, frac = "integrating", 0.8
        elif screened >= n:
            step, frac = "verifying", 0.65
        else:
            step, frac = "screening", 0.05 + 0.6 * screened / n
        past = _past_seconds("evaluate", True)
        expected = past * n if past else 60 * (DEFAULT_MINUTES["evaluate_per_company"] * n
                                              + DEFAULT_MINUTES["evaluate_fixed"])
        detail = {"done": screened, "of": n} if step == "screening" else {}
    elif kind == "discover":
        run = core.load_run(path)
        lanes = run.get("lanes") or []
        done = [l for l in lanes if os.path.exists(DS.lane_file(path, l))]
        found = 0
        for l in done:
            found += len(core.read_json(DS.lane_file(path, l), default={}).get("companies") or [])
        merged = bool(core.read_json(os.path.join(path, "coverage.json"), default={}).get("lanes"))
        if os.path.exists(os.path.join(path, "landscape.html")):
            step, frac = "closing", 0.95
        elif merged:
            step, frac = "checking", 0.85
        elif lanes and done:
            step, frac = "lanes", 0.1 + 0.7 * len(done) / len(lanes)
        else:
            step, frac = "sweeping", None
        past = _past_seconds("discover", False)
        expected = past or 60 * DEFAULT_MINUTES["discover"]
        detail = {"found": found, "done": len(done), "of": len(lanes)}
    else:
        step, frac, detail = kind, None, {}
        past = _past_seconds(kind, False)
        expected = past or 60 * DEFAULT_MINUTES.get(kind, 8.0)
    if frac is None:  # no file-level signal: time only, capped below done
        frac = min(0.85, elapsed / expected)
    est_total = expected if frac < 0.15 else 0.5 * expected + 0.5 * elapsed / max(frac, 0.01)
    remaining = est_total - elapsed
    return {"elapsed": int(elapsed), "step": step, "progress": round(frac, 2), "detail": detail,
            "remaining": int(remaining) if remaining > 0 else 0, "overdue": remaining <= 0,
            "eta_basis": "history" if past else "default"}


def state():
    names = []
    if os.path.isdir(core.THESES_DIR):
        names = sorted(f[:-5] for f in os.listdir(core.THESES_DIR) if f.endswith(".json"))
    cfg = core.load_config()
    menu = sourcing.load_menu()
    axes = schema.load_themes()
    return {
        "decider": core.decider(),
        "decider_name": cfg["decider"]["name"],
        "language": cfg["language"],
        "config_pending": [c for c in ("decider", "language")
                           if c not in set(((core.read_json(core.CONFIG_PATH, default={})
                                             .get("_provenance") or {}).get("reviewed")) or [])],
        "default_thesis": cfg["default_thesis"],
        "api_keys": key_catalog(),
        "theses": [thesis_summary(n) for n in names],
        "runs": {"discover": [run_summary("discover", r) for r in core.list_runs("discover")],
                 "evaluate": [run_summary("evaluate", r) for r in core.list_runs("evaluate")]},
        "claude": bool(claude_path()),
        "menu": {"industries": menu.get("industries", []), "geographies": menu.get("geographies", []),
                 "labels_ko": menu.get("labels_ko", {})},
        "catalog": T.load_catalog(),
        "presets": [{"id": p["id"], "title": p["title"], "bet": p["bet"], "summary": p["summary"],
                     "typical_round": p.get("typical_round", ""), "stage": p.get("stage", {}),
                     "criteria": [{"id": c["id"], "where": c.get("where", "both"),
                                   "label": {"en": c["label"], "ko": (c.get("ko") or {}).get("label") or c["label"]}}
                                  for c in p.get("criteria") or []]}
                    for p in T.load_presets()],
        "coordinates": [{"id": k, "name": h["name"], "ko": h.get("ko", ""), "axis": ax["id"], "axis_name": ax["name"],
                         "axis_ko": ax.get("ko", ""),
                         "killer": h.get("killer", "")} for k, (ax, h) in axes.items()],
    }


def source_map():
    """Every region's sources, grouped by lane, for the discover map. Read-only."""
    data = sourcing.load_sources()
    keep = ("name", "url", "use", "desc", "access", "lane", "why", "agent_route", "key")
    regions = []
    for r in data["regions"]:
        srcs = []
        for lid in ("L4", "L2", "L1", "L3"):
            srcs += [dict({k: s.get(k) for k in keep}, layer=lid) for s in r["sources"].get(lid) or []]
        regions.append({"id": r["id"], "name": r["name"], "role": r.get("role", ""),
                        "summary": r.get("summary") or {}, "sources": srcs})
    always = [dict({k: s.get(k) for k in keep}, layer="always-on") for s in data["always_on"]["sources"]]
    return {"lanes": sourcing.lane_defs(data), "regions": regions, "always": always}


def thesis_detail(name):
    th = T.load(name)
    table = schema.load_themes()
    picked = [table[(c.get("coordinate") or "").upper()] for c in th.get("criteria") or []
              if (c.get("coordinate") or "").upper() in table]
    check = [{"mark": m, "msg": msg.replace("**", "")}
             for m, msg in themes.check(picked, {ax["id"] for ax, _ in picked})] if picked else []
    return {"thesis": th, "problems": schema.validate_thesis(th), "check": check,
            "banner": T.banner(th), "version": T.version(th),
            "suggestions": T.suggestions_from_calls(name)}


def set_default_thesis(name):
    cfg = core.read_json(core.CONFIG_PATH, default={})
    cfg["default_thesis"] = name
    core.write_json(core.CONFIG_PATH, cfg)
    core.reset_cache()


# ── jobs: run Claude Code headless ───────────────────────────────────────────

NO_QUESTIONS = (
    "\n\nYou are running headless from the dealgate local app. The person already made the "
    "choices below in the app — do not ask them anything. Where a step would normally ask, take "
    "the most reasonable reading, write what you assumed into <run>/work/assumptions.md, and continue to "
    "the end. Never write decider.json and never mark the thesis reviewed.\n")


def build_prompt(kind, body):
    if kind == "discover":
        return ("/discover" + NO_QUESTIONS +
                "- The run is already open: %(run)s (use `discover.py paths %(run)s`; skip `discover.py new`).\n"
                "- Thesis: %(thesis)s\n- Industries: %(industry)s\n- Regions: %(geo)s\n"
                "- Problem to search from: %(problem)s\n- Lanes: %(lanes)s, one sourcer each, blind to "
                "each other, then `discover.py merge %(run)s`\n"
                "- Hunt: %(hunt)s\n- Note from the person: %(note)s\n"
                "Finish with `discover.py close %(run)s`." % body)
    if kind == "evaluate":
        return ("/evaluate" + NO_QUESTIONS +
                "- The run is already open: %(run)s (use `evaluate.py paths %(run)s`; skip opening a run).\n"
                "- Thesis: %(thesis)s\n- Companies: see companies.json in the run.\n"
                "- Basis: %(basis)s\n"
                "- Investor lenses: %(lenses)s\n"
                "Finish with `evaluate.py close %(run)s`%(lens_tail)s." % body)
    if kind == "update":
        return ("/evaluate update %(run)s" % body + NO_QUESTIONS +
                "- New material was added to the run after it was made: %(files)s (in input/, listed in "
                "INVENTORY.md). Work only on what it bears on, following the Update section: screener in "
                "update mode, verifier over the new items, integrator merging into the existing evidence.json "
                "(never removing or renumbering).\n"
                "Finish with `evaluate.py close %(run)s`." % body)
    if kind == "memo":
        return ("/evaluate memo %(run)s %(company)s" % body + NO_QUESTIONS +
                "- The person has made their calls on %(company)s and wants the investment memo filled out with "
                "facts. Follow the Memo section: screener in memo mode for this company only (memo areas, facts "
                "not judgement, no repeats of what evidence.json already holds), verifier over the new items, "
                "integrator merging %(company)s-memo.json into the existing evidence.json (never removing or "
                "renumbering).\n"
                "Finish with `evaluate.py close %(run)s`." % body)
    if kind == "lenses":
        return ("Run only step 7 of /evaluate (investor lenses) for evaluate run %(run)s: launch "
                "persona-graham, persona-gurley, persona-horowitz and persona-skeptic over the run, then "
                "`python3 system/scripts/evaluate.py personas %(run)s`." % body + NO_QUESTIONS)
    if kind == "translate":
        return ("Translate the free text of %(mode)s run %(run)s into %(lang_name)s for the person's "
                "reading view. Steps: `python3 system/scripts/translate.py todo %(run)s --lang %(lang)s`; read "
                "the todo file it names and fill every empty value with a faithful %(lang_name)s translation of "
                "its key (same claims, same hedges, same numbers, units and dates; keep company, person, "
                "product and source names, URLs and refs as they are; never soften, strengthen, summarise or "
                "add); for a long file, fill it in parts. Then `python3 system/scripts/translate.py merge %(run)s "
                "--lang %(lang)s` and `python3 system/scripts/%(mode)s.py close %(run)s`. Change nothing else."
                % body + NO_QUESTIONS)
    raise ValueError(kind)


def identify_activity(rid):
    """What the company lookup is doing, from its own tool calls: searches and pages opened,
    newest last. Shown live so the wait has something to read."""
    with JOBS_LOCK:
        mine = [j for j in JOBS.values() if j["run"] == rid and j["kind"] == "identify"]
    if not mine:
        return []
    job = sorted(mine, key=lambda x: x["started"])[-1]
    out = []
    for block in job_lines(job)[-80:]:
        for line in str(block).splitlines():
            m = re.match(r"^→ (WebSearch|WebFetch|Write|Read) (.*)$", line.strip())
            if not m:
                continue
            kind, arg = m.groups()
            if kind == "WebSearch":
                out.append({"k": "search", "v": arg[:120]})
            elif kind == "WebFetch":
                host = urllib.parse.urlsplit(arg).hostname or arg
                out.append({"k": "open", "v": host.replace("www.", "")[:80]})
            elif kind == "Write" and arg.endswith("candidates.json"):
                out.append({"k": "write", "v": ""})
    return out[-8:]


def candidates_path(rid):
    return os.path.join(core.run_dir("evaluate", rid), "work", "candidates.json")


def identify_prompt(rid):
    run = core.load_run(core.run_dir("evaluate", rid))
    ident = run.get("identify") or {}
    out = candidates_path(rid)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    return ("Before an evaluation starts, find out which company the person means. Name they typed: %r. "
            "Their hint: %r. Search the web (WebSearch, WebFetch) for real companies with this or a very "
            "similar name. Write the file %s as JSON: {\"candidates\": [{\"name\": ..., \"website\": ..., "
            "\"country\": ..., \"one_line\": ..., \"market\": ..., \"founded\": ..., \"sources\": [urls]}]} with up to 5 "
            "distinct companies, the one that fits the hint first. Write the file as soon as you have the first "
            "candidate, with \"done\": false, and rewrite it each time you add one, so the person sees them "
            "arrive; the last write has \"done\": true. `one_line` says only what the company does, "
            "in %s, with no judgement of it; `market` names the market it sells into as one plain phrase — "
            "what is sold and to whom (\"scheduling software for dental clinics\", not \"healthcare\" or \"AI\"), "
            "in the same language, from what the sources say; `sources` are pages that show these facts; leave a field empty when "
            "you could not find it. If nothing fits, write {\"candidates\": [], \"done\": true}. Write only that file: do not "
            "start the evaluation and do not run any script." % (
                ident.get("query") or "", ident.get("hint") or "none", out,
                {"ko": "Korean", "en": "English"}.get(core.lang("ui"), "English")) + NO_QUESTIONS)


# ── questions about what the app shows ──────────────────────────────────────
# The person asks; Claude answers from the run records (and the web, if they allow it). Read-only:
# the chat can open files and search, never write, run scripts or touch a call. The project's
# CLAUDE.md loads too, so the no-verdict rule holds here as everywhere else.

CHATS = {}
CHAT_TOOLS = ["Read", "Glob", "Grep"]
CHAT_WEB = ["WebSearch", "WebFetch"]
CHAT_DENY = ["Write", "Edit", "NotebookEdit", "Bash", "Task", "Agent"]


def _runs_index():
    rows = []
    for mode in core.MODES:
        for rid in core.list_runs(mode):
            d = core.run_dir(mode, rid)
            run = core.load_run(d)
            comps = core.read_json(os.path.join(d, "companies.json"), default={"companies": []}).get("companies") or []
            rows.append("- %s (%s) %s — %s" % (rid, mode, run.get("title") or "",
                                                ", ".join("%s%s" % (c.get("name"), " [%s]" % c["raising"] if c.get("raising") else "")
                                                          for c in comps[:12])))
    return "\n".join(rows) or "(no runs yet)"


def run_digest(d, max_chars=90000):
    """The run's record as compact text in the reader's language: companies, criteria, the person's
    calls and notes, every evidence item with its ref, side, grade and source, the gaps. Given to the
    chat in the prompt, so it answers without opening files (each file read is a slow model turn)."""
    from urllib.parse import urlparse
    ui = core.lang("ui")
    tr = (core.read_json(os.path.join(d, "work", "i18n", ui + ".json"), default={}) or {})
    tr = tr.get("strings", tr) if isinstance(tr, dict) else {}
    T_ = lambda s: tr.get(s, s) if isinstance(s, str) else s
    comps = core.read_json(os.path.join(d, "companies.json"), default={"companies": []})["companies"]
    lines = []
    for c in comps:
        lines.append("# %s (%s): %s" % (c.get("name"), c.get("slug"), T_(c.get("one_line") or "")))
    ev_path = os.path.join(d, "evidence.json")
    if not os.path.exists(ev_path):  # a discover run: the companies are the record
        for c in comps:
            lines.append("- %s: %s" % (c.get("name"), json.dumps({k: c.get(k) for k in ("stage", "region", "why_now", "team", "how_found")}, ensure_ascii=False)[:600]))
        return "\n".join(lines)[:max_chars]
    run = core.load_run(d)
    try:
        crit = {x["id"]: x.get("label") for x in T.load(run["thesis"]).get("criteria") or []}
    except (Exception, SystemExit):
        crit = {}
    labels = dict(crit, **{k: v[1 if ui == "ko" else 0] for k, v in narrate.MEMO_LABEL.items()})
    dec = core.read_json(os.path.join(d, "decider.json"), default={"cells": {}, "companies": {}})
    for slug, v in (dec.get("companies") or {}).items():
        if v.get("next") or v.get("thesis") or v.get("note"):
            lines.append("## my decision on %s: next=%s; thesis: %s; note: %s"
                         % (slug, v.get("next") or "-", (v.get("thesis") or "-")[:400], (v.get("note") or "-")[:300]))
    for cell in core.read_json(ev_path).get("cells") or []:
        k = "%s::%s" % (cell.get("company"), cell.get("criterion"))
        mine = (dec.get("cells") or {}).get(k) or {}
        lines.append("## %s / %s%s" % (cell.get("company"), labels.get(cell.get("criterion"), cell.get("criterion")),
                                        (" — my call: %s%s" % (mine["call"], ("; my note: " + mine["note"]) if mine.get("note") else ""))
                                        if mine.get("call") else ""))
        for side in ("for", "against"):
            for it in cell.get(side) or []:
                src = str(it.get("source") or "")
                host = urlparse(src).netloc or src[:60]
                vs = (it.get("verifier") or {}).get("status")
                lines.append("- %s [%s, %s%s] %s (%s)" % (it.get("ref"), side, it.get("grade"),
                             ", verifier: " + vs if vs and vs != "ok" else "", T_(it.get("claim")), host))
        for g in cell.get("gaps") or []:
            lines.append("- gap: %s" % T_(g.get("what")))
    return "\n".join(lines)[:max_chars]


def chat_prompt(question, run_id=None, history=(), web=True):
    lang = {"ko": "Korean", "en": "English"}.get(core.lang("ui"), "English")
    if run_id:
        mode, d = core.find_run(run_id)
        scope = ("The person is looking at run %s (%s). Its whole record is below — answer from it; do not "
                 "open files. 'my call' and 'my note' are the person's own; quote them as theirs. Refs like "
                 "SIG-2 are evidence items.\n<record>\n%s\n</record>" % (run_id, mode, run_digest(d)))
    else:
        scope = ("The person is on the app's home screen. Runs live under %s/{discover,evaluate}/<run-id>/ "
                 "(companies.json, evidence.json, coverage.json, decider.json, run.json). Index:\n%s"
                 % (os.path.join(core.PROJECT_ROOT, "runs"), _runs_index()))
    src = ("You may also search the web (WebSearch / WebFetch). Mark anything found on the web as such, "
           "with its URL, and keep it apart from what the run's record says." if web else
           "Answer only from the run records. Do not search the web. If the record does not cover the "
           "question, say so plainly.")
    hist = "".join("\nQ: %s\nA: %s" % (str(h.get("q", ""))[:600], str(h.get("a", ""))[:1500])
                   for h in list(history)[-6:] if isinstance(h, dict))
    return ("You answer the person's question about what dealgate shows them. Read-only: never write or "
            "change a file, never run a script.\n"
            "Rules: give no verdict, score, rank or recommendation, and never say which company is better "
            "or whether to invest. If asked, lay out the relevant evidence side by side with its refs "
            "(e.g. SIG-2) and say that the call is the person's. Keep claims to what a source says; name "
            "the source or ref. Answer in %s, plain and short (a few bullets at most unless asked for more).\n"
            "%s\n%s%s\n\nQuestion: %s" % (lang, scope, src,
                                          ("\n\nEarlier in this conversation:" + hist) if hist else "",
                                          question))


def draft_prompt(run_id, slug, lang=None):
    """Drafts of the person's own words, from their own calls (see RULES: drafts on request)."""
    lang = {"ko": "Korean", "en": "English"}.get(lang if lang in ("en", "ko") else core.lang("ui"), "English")
    _, d = core.find_run(run_id)
    return ("Draft text for the person from THEIR OWN calls. Read-only: write no file, run nothing.\n"
            "Read %(d)s/decider.json (their calls and notes; keys are 'company::criterion'), %(d)s/evidence.json, "
            "%(d)s/companies.json, the thesis %(th)s (criterion labels and what counts for and against), and "
            "%(d)s/work/i18n/ko.json (a Korean reading of the claims, if present).\n"
            "Company: %(slug)s. Write in %(lang)s.\n"
            "1. reasons: for every key '%(slug)s::<criterion>' in decider.json that has a call, 2-3 short bullets "
            "('- ' each) giving the reason for THAT call. Start from the person's own note if there is one and "
            "keep its meaning; then the evidence in that cell that bears on it, citing refs (e.g. SIG-2). Never "
            "change, question, soften or add a call; never bring facts from outside the cell.\n"
            "2. note: 2-4 bullets on what they called fit, unsure and not fit, by criterion label.\n"
            "3. thesis: their investment thesis on the company, 3-5 bullets, built only from their calls and "
            "notes: fit -> why it could work; unsure -> what would have to be true; not fit -> what stands "
            "against it. No recommendation, score, rank or next step.\n"
            "4. risks: one bullet per criterion they called unsure or not fit, in thesis order, each as "
            "'<what could fail> -> <what in the evidence or the open gaps would show it>'. Do not rank them.\n"
            "5. conditions: 2-4 bullets naming the open gaps (the cells' 'gaps' without answered_by) on the "
            "criteria they called unsure: what they would need to see. Not whether to invest.\n"
            "6. angle: 2-3 bullets on why THIS company fits what the person's thesis looks for: name the criteria "
            "they starred or called fit and what in the evidence and their notes ties the company to them (its "
            "market, its approach, its timing). Their focus, in their terms; no praise, no new judgement, no "
            "comparison with companies they have not seen.\n"
            "Reply with ONLY this JSON, nothing before or after: "
            "{\"reasons\": {\"%(slug)s::<criterion>\": \"- ...\\n- ...\"}, \"note\": \"- ...\", \"thesis\": \"- ...\", "
            "\"risks\": \"- ...\", \"conditions\": \"- ...\", \"angle\": \"- ...\"}"
            % {"d": d, "th": os.path.join(core.PROJECT_ROOT, "theses", core.load_run(d)["thesis"] + ".json"),
               "slug": slug, "lang": lang})


# The chat answers with a quicker model than the research runs (override: DEALGATE_CHAT_MODEL).
CHAT_MODEL = os.environ.get("DEALGATE_CHAT_MODEL", "sonnet")


def start_chat(prompt, web=True, read=True):
    exe = claude_path()
    if not exe:
        return None
    cid = secrets.token_hex(6)
    chat = {"id": cid, "status": "running", "answer": "", "steps": [], "started": time.time()}
    CHATS[cid] = chat
    tools = (CHAT_TOOLS if read else []) + (CHAT_WEB if web else [])
    cmd = [exe, "-p", prompt, "--output-format", "stream-json", "--verbose"] + \
          (["--model", CHAT_MODEL] if CHAT_MODEL else []) + \
          (["--allowedTools"] + tools if tools else []) + \
          ["--disallowedTools"] + CHAT_DENY + ([] if web else CHAT_WEB) + ([] if read else CHAT_TOOLS)

    def work():
        try:
            proc = subprocess.Popen(cmd, cwd=core._CODE_ROOT, env=child_env(keys=False), stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, bufsize=1)
            chat["proc"] = proc
            last = ""
            for line in proc.stdout:
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") == "assistant":
                    for c in (ev.get("message") or {}).get("content") or []:
                        if c.get("type") == "tool_use":
                            inp = c.get("input") or {}
                            hint = inp.get("query") or inp.get("url") or inp.get("pattern") or \
                                os.path.basename(str(inp.get("file_path") or ""))
                            chat["steps"].append({"tool": c.get("name"), "v": str(hint)[:120]})
                        elif c.get("type") == "text" and c.get("text", "").strip():
                            last = c["text"].strip()
                            chat["partial"] = last  # shown while the answer is still coming
                elif ev.get("type") == "result":
                    chat["answer"] = (ev.get("result") or last or "").strip()
            proc.wait(timeout=10)
            if not chat["answer"]:
                chat["answer"] = last
            chat["status"] = "done" if chat["answer"] else "failed"
        except Exception as e:  # never leave the person waiting on a dead answer
            chat["status"], chat["error"] = "failed", str(e)
        finally:
            chat.pop("proc", None)

    threading.Thread(target=work, daemon=True).start()
    threading.Timer(300, lambda: chat.get("proc") and chat["proc"].kill()).start()
    for k in [k for k, v in CHATS.items() if time.time() - v["started"] > 3600]:
        CHATS.pop(k, None)
    return chat


# ── the report's prose: written from the person's calls and marks, then checked (narrate.py) ──
NARR = {}  # "run::company" -> {status, step, error}
NARR_DENY = ["Read", "Glob", "Grep", "Write", "Edit", "NotebookEdit", "Bash", "Task", "Agent", "WebSearch", "WebFetch"]


def claude_text(prompt, timeout=300):
    """One answer from Claude Code with no tools at all: the packet in the prompt is everything."""
    exe = claude_path()
    if not exe:
        raise RuntimeError("Claude Code is not installed on this computer")
    cmd = [exe, "-p", prompt, "--output-format", "stream-json", "--verbose", "--disallowedTools"] + NARR_DENY
    out = subprocess.run(cmd, cwd=core._CODE_ROOT, env=child_env(keys=False), capture_output=True, text=True,
                         timeout=timeout)
    ans = ""
    for line in out.stdout.splitlines():
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") == "result":
            ans = ev.get("result") or ans
        elif ev.get("type") == "assistant":
            for c in (ev.get("message") or {}).get("content") or []:
                if c.get("type") == "text" and c.get("text", "").strip():
                    ans = c["text"]
    if not ans.strip():
        raise RuntimeError("no answer")
    return ans


def start_narrate(rid, rpath, slug, lang=None):
    key = rid + "::" + slug
    job = NARR.get(key)
    if job and job["status"] == "running":
        return job
    if not claude_path():
        return None
    job = NARR[key] = {"status": "running", "step": "write", "error": "", "started": time.time()}

    def work():
        try:
            pk = narrate.packet(rpath, slug, lang=lang)
            want = narrate.expected_blocks(pk)
            if not want:
                narrate.save(pk, rpath, {}, [], {}, [])
                job["status"] = "done"
                return
            attempts = []
            try:
                attempts.append(narrate.parse(claude_text(narrate.prompt(pk))))
            except ValueError:
                attempts.append({"blocks": {}})
            keep, failed, errs = narrate.merge(pk, attempts)
            if failed:  # one more try, for the blocks that failed, with what failed
                job["step"] = "rewrite"
                try:
                    attempts.append(narrate.parse(claude_text(narrate.prompt(pk, errs, failed))))
                except ValueError:
                    pass
                keep, failed, errs = narrate.merge(pk, attempts)
            flags = []
            if keep:  # a second reader, with a different brief, looks only for misstated calls
                job["step"] = "review"
                try:
                    flags = narrate.parse(claude_text(narrate.review_prompt(pk, keep))).get("flags") or []
                except (ValueError, RuntimeError, subprocess.TimeoutExpired):
                    flags = []
            narrate.save(pk, rpath, keep, failed, errs, flags)
            job["status"] = "done"
        except Exception as e:  # never leave the person waiting on a dead job
            job["status"], job["error"] = "failed", str(e)[:300]

    threading.Thread(target=work, daemon=True).start()
    return job


def summarise(line):
    """One readable line from a stream-json event, or None."""
    try:
        ev = json.loads(line)
    except ValueError:
        return line.strip()[:300] or None
    t = ev.get("type")
    if t == "assistant":
        out = []
        for c in (ev.get("message") or {}).get("content") or []:
            if c.get("type") == "tool_use":
                inp = c.get("input") or {}
                hint = inp.get("query") or inp.get("url") or inp.get("command") or \
                    inp.get("file_path") or inp.get("description") or ""
                out.append("→ %s %s" % (c.get("name"), str(hint)[:160]))
            elif c.get("type") == "text" and c.get("text", "").strip():
                out.append(c["text"].strip()[:400])
        return "\n".join(out) or None
    if t == "result":
        return "■ finished: %s" % (ev.get("subtype") or "")
    return None


def _job_meta_path(jid):
    return os.path.join(jobs_dir(), jid + ".json")


def _save_job(job):
    meta = {k: job.get(k) for k in ("id", "kind", "run", "status", "started", "ended", "command")}
    core.write_json(_job_meta_path(job["id"]), meta)


def load_jobs():
    """Jobs from earlier sessions: their logs stay readable; a job left 'running' by a
    stopped app is marked interrupted."""
    d = jobs_dir()
    for f in os.listdir(d):
        if not f.endswith(".json"):
            continue
        try:
            meta = core.read_json(os.path.join(d, f), default={})
        except SystemExit:  # one unreadable job file must not stop the app starting
            continue
        if not isinstance(meta, dict) or not meta.get("id") or meta["id"] in JOBS:
            continue
        if meta.get("status") == "running":
            meta["status"] = "interrupted"
            core.write_json(os.path.join(d, f), meta)
        meta["lines"] = None  # read from the log on demand
        meta["log"] = os.path.join(d, meta["id"] + ".log")
        JOBS[meta["id"]] = meta


def job_lines(job):
    if job.get("lines") is not None:
        return job["lines"]
    out = []
    try:
        with open(job["log"], encoding="utf-8") as f:
            for line in f:
                s = summarise(line)
                if s:
                    out.append(s)
    except OSError:
        pass
    return out[-400:]


def _job_note(job, text):
    """A line for the job log that also survives an app restart (the log is re-read then)."""
    job["lines"].append(text)
    try:
        with open(job["log"], "a", encoding="utf-8") as f:
            f.write(text.replace("\n", " ") + "\n")
    except OSError:
        pass


STARTING = set()  # runs whose job is being set up (files written, prompt built), guarded by JOBS_LOCK


def claim_run(run_id):
    """Reserve a run for one job start: the check and the reservation happen under one lock, so
    two clicks (or two tabs) cannot both pass the check and start two jobs on the same files."""
    with JOBS_LOCK:
        if run_id in STARTING or any(j["run"] == run_id and j["status"] == "running" for j in JOBS.values()):
            return False
        STARTING.add(run_id)
        return True


def release_run(run_id):
    with JOBS_LOCK:
        STARTING.discard(run_id)


def running_job(run_id):
    with JOBS_LOCK:
        return next((j for j in JOBS.values() if j["run"] == run_id and j["status"] == "running"), None)


def start_job(kind, run_id, prompt):
    jid = "%s-%s" % (time.strftime("%Y%m%d-%H%M%S"), secrets.token_hex(2))
    log_path = os.path.join(jobs_dir(), jid + ".log")
    job = {"id": jid, "kind": kind, "run": run_id, "status": "running", "started": time.time(),
           "lines": [], "log": log_path, "command": None, "proc": None}
    exe = claude_path()
    if not exe:
        job["status"] = "manual"
        job["command"] = prompt
        with JOBS_LOCK:
            JOBS[jid] = job
        _save_job(job)
        return job
    cmd = [exe, "-p", prompt, "--output-format", "stream-json", "--verbose",
           "--allowedTools"] + allowed_tools()
    # Claude Code runs in the code folder (where .claude/ and the hook live); the
    # person's data root travels in DEALGATE_ROOT so the scripts find it.
    env = child_env()

    def work():
        try:
            with open(log_path, "w", encoding="utf-8") as raw:
                proc = subprocess.Popen(cmd, cwd=core._CODE_ROOT, env=env, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, bufsize=1)
                job["proc"] = proc
                for line in proc.stdout:
                    raw.write(line)
                    raw.flush()
                    s = summarise(line)
                    if s:
                        job["lines"].append(s)
                        del job["lines"][:-400]
                rc = proc.wait()
            if job["status"] == "running":
                job["status"] = "done" if rc == 0 else "failed"
        except Exception as e:  # surfaced in the UI, never swallowed
            job["lines"].append("error: %s" % e)
            job["status"] = "failed"
        # The agent may have stopped before `close` (refused, out of time, or it simply ended).
        # If the run is still open, make its page from what it wrote, so the result shows up.
        if job["status"] in ("done", "failed") and run_id and job["kind"] != "identify":
            try:
                mode, rpath = core.find_run(run_id)
                if core.load_run(rpath).get("status") != "closed" or job["kind"] in ("lenses", "translate"):
                    ok, out = finish_run(run_id)
                    last = next((x for x in reversed(out.splitlines()) if x.strip()), "ok" if ok else "failed")
                    _job_note(job, ("finish: " if ok else "finish failed: ") + last.strip())
            except (Exception, SystemExit) as e:  # surfaced in the log, never swallowed
                _job_note(job, "finish failed: %s" % e)
        if job["kind"] == "memo" and job["status"] == "done" and job.get("company"):
            try:
                _, rpath = core.find_run(run_id)
                start_narrate(run_id, rpath, job["company"], job.get("lang"))
                _job_note(job, "prose: rewriting from the calls and the new facts")
            except Exception as e:  # surfaced in the log, never swallowed
                _job_note(job, "prose failed to start: %s" % e)
        job["ended"] = time.time()
        job["proc"] = None
        _save_job(job)

    with JOBS_LOCK:
        JOBS[jid] = job
    _save_job(job)
    threading.Thread(target=work, daemon=True).start()
    return job


def cancel_job(jid):
    job = JOBS.get(jid)
    if not job or job.get("status") != "running" or not job.get("proc"):
        return False
    job["status"] = "cancelled"
    try:
        job["proc"].terminate()
    except OSError:
        pass
    _save_job(job)
    return True


# ── HTTP ─────────────────────────────────────────────────────────────────────

# ── phone: the same app on the person's phone, over Tailscale (or the same Wi-Fi) ──
# Off unless started with --phone. Then the server also listens beyond this computer, and every
# request from another device must carry the phone key (a link the person opens once on the phone
# sets it as a cookie). Requests from this computer are unchanged.
PHONE = {"on": False, "key": ""}


def phone_key():
    path = os.path.join(core.PROJECT_ROOT, ".phone-key")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            k = f.read().strip()
        if len(k) >= 20:
            return k
    k = secrets.token_urlsafe(24)
    with open(path, "w", encoding="utf-8") as f:
        f.write(k)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return k


def tailscale_ip():
    for exe in ("tailscale", "/Applications/Tailscale.app/Contents/MacOS/Tailscale"):
        try:
            out = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, timeout=4)
        except (OSError, subprocess.TimeoutExpired):
            continue
        ip = (out.stdout or "").strip().splitlines()
        if out.returncode == 0 and ip and re.match(r"^100\.", ip[0]):
            return ip[0]
    return None


def lan_ip():
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))  # no packet is sent; this only picks the outgoing interface
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def phone_links(port):
    out = []
    for kind, ip in (("tailscale", tailscale_ip()), ("wifi", lan_ip())):
        if ip and ip != "127.0.0.1":
            out.append({"via": kind, "url": "http://%s:%d/?k=%s" % (ip, port, PHONE["key"])})
    return out


class Handler(BaseHTTPRequestHandler):
    server_version = "dealgate"

    def log_message(self, fmt, *args):  # quiet console
        pass

    # helpers
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, obj):
        self._send(code, json.dumps(obj, ensure_ascii=False))

    def _local(self):
        return self.client_address[0] in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def _host_ok(self):
        """This computer: only its own host names (no DNS rebinding). Another device (phone mode
        only): only with the phone key, sent once in the link and kept as a cookie."""
        if self._local():
            host = (self.headers.get("Host") or "").split(":")[0]
            return host in ("127.0.0.1", "localhost")
        if not PHONE["on"]:
            return False
        jar = {}
        for part in (self.headers.get("Cookie") or "").split(";"):
            if "=" in part:
                k, v = part.strip().split("=", 1)
                jar[k] = v
        return secrets.compare_digest(jar.get("dg_k", "").encode(), PHONE["key"].encode())

    def _phone_login(self):
        """?k=<key> from another device: set the cookie and drop the key from the address."""
        if self._local() or not PHONE["on"]:
            return False
        u = urllib.parse.urlparse(self.path)
        k = (urllib.parse.parse_qs(u.query).get("k") or [""])[0]
        if not k or not secrets.compare_digest(k.encode(), PHONE["key"].encode()):
            return False
        self.send_response(303)
        self.send_header("Set-Cookie", "dg_k=%s; Max-Age=31536000; Path=/; HttpOnly; SameSite=Lax" % PHONE["key"])
        self.send_header("Location", u.path or "/")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return True

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n < 0 or n > 90_000_000:  # a negative length would read until the client hangs up
            raise ValueError("bad body length")
        body = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(body, dict):
            raise ValueError("body must be a JSON object")
        return body

    def _authed(self):
        got = (self.headers.get("X-Dealgate-Token") or "").encode("utf-8", "replace")
        return secrets.compare_digest(got, TOKEN.encode())

    def _inject(self, html_text, run_id, mode):
        tag = ('<script>window.DEALGATE_LOCAL=%s;</script>\n'
               % json.dumps({"token": TOKEN, "run": run_id, "mode": mode, "ui": core.lang("ui")}))
        return html_text.replace('<script id="data"', tag + '<script id="data"', 1)

    # GET
    def do_GET(self):
        if self._phone_login():
            return
        if not self._host_ok():
            return self._send(403, "Open the phone link shown on the computer running dealgate."
                              if PHONE["on"] else "forbidden host", "text/plain; charset=utf-8")
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        try:
            if path in ("/", "/index.html"):
                with open(os.path.join(STATIC, "home.html"), encoding="utf-8") as f:
                    page = f.read().replace("%%TOKEN%%", TOKEN).replace("%%UI%%", core.lang("ui"))
                return self._send(200, page, "text/html; charset=utf-8")
            if path.startswith("/static/"):
                name = os.path.basename(path)
                for base in (STATIC, VIEW):
                    p = os.path.join(base, name)
                    if os.path.isfile(p):
                        ctype = {"css": "text/css", "js": "text/javascript"}.get(name.rsplit(".", 1)[-1], "text/plain")
                        with open(p, encoding="utf-8") as f:
                            return self._send(200, f.read(), ctype + "; charset=utf-8")
                return self._send(404, "not found", "text/plain")
            m = re.match(r"^/runs/(discover|evaluate)/([^/]+)/(landscape|matrix|report)\.html$", path)
            if m:
                mode, rid, page = m.groups()
                if not SLUG_RE.match(rid):
                    return self._send(400, "bad run id", "text/plain")
                rdir = core.run_dir(mode, rid)
                if not os.path.exists(os.path.join(rdir, page + ".html")):
                    return self._send(404, "This page has not been generated yet — the run is not closed.",
                                      "text/plain; charset=utf-8")
                # Built fresh from the run's JSON on every request, so the page always has
                # the latest calls and view code (the file on disk is for opening without the app).
                return self._send(200, self._inject(render.build(rdir, page), rid, mode),
                                  "text/html; charset=utf-8")
            if path == "/api/state":
                return self._json(200, state())
            m = re.match(r"^/api/thesis/([^/]+)$", path)
            if m:
                return self._json(200, thesis_detail(m.group(1)))
            m = re.match(r"^/api/chat/([0-9a-f]+)$", path)
            if m:
                c = CHATS.get(m.group(1))
                if not c:
                    return self._json(404, {"error": "no such question"})
                return self._json(200, {k: c.get(k) for k in ("id", "status", "answer", "partial", "steps", "error")})
            m = re.match(r"^/api/narrate/([^/]+)$", path)
            if m:
                rid = core.check_run_id(m.group(1))
                return self._json(200, {k.split("::", 1)[1]: {x: v.get(x) for x in ("status", "step", "error")}
                                        for k, v in NARR.items() if k.split("::", 1)[0] == rid})
            if path == "/api/phone":
                if not self._local():
                    return self._json(403, {"error": "this computer only"})
                return self._json(200, {"on": PHONE["on"], "links": phone_links(self.server.server_address[1]) if PHONE["on"] else []})
            if path == "/api/sources":
                return self._json(200, source_map())
            m = re.match(r"^/api/jobs/([^/]+)$", path)
            if m:
                j = JOBS.get(m.group(1))
                if not j:
                    return self._json(404, {"error": "no such job"})
                out = {k: j.get(k) for k in ("id", "kind", "run", "status", "command")}
                out["lines"] = job_lines(j)[-200:]
                if j["status"] == "running":
                    out.update(job_progress(j))
                return self._json(200, out)
            return self._send(404, "not found", "text/plain")
        except SystemExit as e:  # scripts exit with a message on missing files
            return self._json(400, {"error": str(e)})
        except Exception as e:
            traceback.print_exc()
            return self._json(500, {"error": "internal error: %s" % e})

    # POST / PUT
    def do_POST(self):
        self._write()

    def do_PUT(self):
        self._write()

    def _write(self):
        if not self._host_ok():
            return self._send(403, "forbidden host", "text/plain")
        if not self._authed():
            return self._json(403, {"error": "missing or wrong app token — reload the page"})
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        try:
            body = self._body()
            return self._route(path, body)
        except SystemExit as e:
            return self._json(400, {"error": str(e)})
        except (ValueError, KeyError, TypeError) as e:
            return self._json(400, {"error": "bad request: %s" % e})
        except Exception as e:
            traceback.print_exc()
            return self._json(500, {"error": "internal error: %s" % e})

    def _route(self, path, body):
        # thesis: the person editing their own thesis in the app
        m = re.match(r"^/api/thesis/([^/]+)$", path)
        if m and self.command == "PUT":
            name = m.group(1)
            new = body.get("thesis") or {}
            new["name"] = name
            old = core.read_json(T.path_for(name), default={})
            new["_provenance"] = old.get("_provenance") or {"reviewed": []}
            probs = schema.validate_thesis(new)
            if schema.errors(probs):
                return self._json(400, {"problems": probs})
            T.save(new)
            return self._json(200, thesis_detail(name))
        m = re.match(r"^/api/thesis/([^/]+)/rename$", path)
        if m:
            new = str(body.get("to") or "").strip()
            if not core.NAME_RE.match(new):
                return self._json(400, {"error": "name: letters, digits, - and _ only (no spaces)"})
            name = T.rename(core.check_name(m.group(1)), new)
            return self._json(200, thesis_detail(name))
        m = re.match(r"^/api/thesis/([^/]+)/review$", path)
        if m:
            th = T.load(m.group(1))
            T.mark_reviewed(th, [c for c in body.get("concerns") or [] if c in T.CONCERNS])
            T.save(th)
            return self._json(200, thesis_detail(th["name"]))
        m = re.match(r"^/api/thesis/([^/]+)/add-preset$", path)
        if m:
            th = T.load(m.group(1))
            preset = next((p for p in T.load_presets() if p.get("id") == body.get("preset")), None)
            if preset is None:
                return self._json(400, {"error": "no preset %r" % body.get("preset")})
            try:
                T.add_preset(th, preset, ui_lang(body))
            except ValueError as e:
                return self._json(400, {"error": str(e)})
            T.save(th)
            return self._json(200, thesis_detail(th["name"]))
        if path == "/api/thesis-new":
            name = body.get("name") or ""
            if not re.match(r"^[A-Za-z0-9_-]+$", name):
                return self._json(400, {"error": "name: letters, digits, - and _ only"})
            if os.path.exists(T.path_for(name)):
                return self._json(400, {"error": "a thesis with that name exists"})
            base = T.load(body["base"]) if body.get("base") else None
            if body.get("rounds") is not None:
                try:
                    T.save(T.from_rounds(name, body["rounds"], base, ui_lang(body)))
                except ValueError as e:
                    return self._json(400, {"error": str(e)})
                if body.get("make_default"):
                    set_default_thesis(name)
                return self._json(200, thesis_detail(name))
            ids = body.get("presets") or ([body["preset"]] if body.get("preset") else [])
            if ids:
                known = {p["id"]: p for p in T.load_presets()}
                bad = [i for i in ids if i not in known]
                if bad:
                    return self._json(400, {"error": "no preset %s" % ", ".join(map(repr, bad))})
                T.save(T.from_presets(name, [known[i] for i in ids], base, ui_lang(body)))
                if body.get("make_default"):  # the person created it from the simple screen
                    set_default_thesis(name)
                return self._json(200, thesis_detail(name))
            T.save({"name": name, "description": "", "hunt": [],
                    "hard_filters": [f for f in (base or {}).get("hard_filters", [])
                                     if not f.get("from_presets")], "criteria": [],
                    "_provenance": {"reviewed": [], "created_at": core.now_iso()}})
            return self._json(200, thesis_detail(name))

        # settings: the person choosing their own name and languages
        if path == "/api/settings":
            cfg = core.read_json(core.CONFIG_PATH, default={})
            lang = cfg.setdefault("language", {})
            touched = []
            for key in ("ui", "artifacts"):
                if key in body:
                    if body[key] not in core.UI_LANGS:
                        return self._json(400, {"error": "%s must be one of %s" % (key, ", ".join(core.UI_LANGS))})
                    lang[key] = body[key]
                    touched.append("language")
            if "artifacts" in body:
                lang["conversation"] = body["artifacts"]  # headless runs report in the same language
            if "default_thesis" in body:
                name = core.check_name(body["default_thesis"])
                if not os.path.exists(T.path_for(name)):
                    return self._json(400, {"error": "no thesis %r" % name})
                cfg["default_thesis"] = name
            if "name" in body:
                cfg.setdefault("decider", {})["name"] = str(body["name"] or "").strip()[:80]
                touched.append("decider")
            if isinstance(body.get("keys"), dict):
                # Only names some source asks for; the value is never echoed back, not even in an error.
                known = {k["name"] for k in key_catalog()}
                keys = read_keys()
                for k, v in body["keys"].items():
                    if k in known and isinstance(v, str):
                        if not v.strip():
                            keys.pop(k, None)
                        elif apifetch.key_ok(v.strip()):
                            keys[k] = v.strip()
                        else:
                            return self._json(400, {"error": "the %s key must be one token of printable "
                                                             "characters (300 max), no spaces" % k})
                write_keys(keys)
            if touched:
                prov = cfg.setdefault("_provenance", {})
                prov["reviewed"] = sorted(set(prov.get("reviewed") or []) | set(touched))
            core.write_json(core.CONFIG_PATH, cfg)
            core.reset_cache()
            return self._json(200, {"ok": True, "language": core.load_config()["language"]})

        # the person's calls, straight from the pages
        m = re.match(r"^/api/runs/([^/]+)/title$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            _, rpath = core.find_run(rid)
            return self._json(200, {"title": names.rename(rpath, body.get("title"))})
        m = re.match(r"^/api/runs/([^/]+)/identity$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            rpath = core.run_dir("evaluate", rid)
            run = core.load_run(rpath)
            ident = run.get("identify")
            if not ident or ident.get("status") == "confirmed":
                return self._json(400, {"error": "nothing to confirm on this run"})
            if running_job(rid):
                return self._json(409, {"error": "still searching"})
            if body.get("dismiss"):
                ident["status"] = "dismissed"
                core.save_run(rpath, run)
                return self._json(200, {"ok": True})
            if body.get("pick") is None:  # search again with a better hint
                ident["hint"] = str(body.get("hint") or ident.get("hint") or "").strip()[:300]
                ident["status"] = "searching"
                core.save_run(rpath, run)
                if os.path.exists(candidates_path(rid)):
                    os.remove(candidates_path(rid))
                job = start_job("identify", rid, identify_prompt(rid))
                return self._json(200, {"job": job["id"], "run": rid, "status": job["status"], "command": job["command"]})
            cands = (core.read_json(candidates_path(rid), default={}) or {}).get("candidates") or []
            i = body.get("pick")
            if not isinstance(i, int) or not 0 <= i < len(cands):
                return self._json(400, {"error": "pick one of the companies found"})
            c = cands[i]
            p = EV.paths(rpath)
            comps = core.read_json(p["companies"])["companies"]
            co = comps[0]
            name = str(c.get("name") or co["name"]).strip()[:120]
            co.update({"name": name, "slug": core.slugify(name) or co["slug"]})
            ident_rec = {k: c.get(k) for k in ("website", "country", "founded") if c.get(k)}
            ident_rec.update({"confirmed_by": "the person", "confirmed_at": core.now_iso(),
                              "sources": [u for u in c.get("sources") or [] if isinstance(u, str)][:6]})
            co["identity"] = ident_rec
            if c.get("website"):
                co["links"] = [c["website"]]
            if c.get("country"):
                co["region"] = c["country"]
            if c.get("one_line"):
                co["one_line"] = c["one_line"]
            # only what the person sent counts as confirmed; a blank line means no market on record
            market = body.get("market") if isinstance(body.get("market"), str) else ""
            market = " ".join(market.split())[:200]
            if market:
                co["market"] = {"definition": market, "confirmed_by": "the person",
                                "proposed": " ".join(str(c.get("market") or "").split())[:200]}
            core.write_json(p["companies"], {"companies": [co] + comps[1:]})
            ident["status"] = "confirmed"
            core.log_event(run, "identity_confirmed", company=co["slug"], website=c.get("website") or "")
            core.save_run(rpath, run)
            names.assign(rpath)
            return self._start({"kind": "evaluate", "run": rid, "lenses": ident.get("lenses")})

        # new material after the run: the person's files, then an update job on what they bear on
        m = re.match(r"^/api/runs/([^/]+)/material$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            mode, rpath = core.find_run(rid)
            if mode != "evaluate":
                return self._json(400, {"error": "not an evaluate run"})
            raw, notes = body.get("files") or [], body.get("notes") or ""
            if not isinstance(raw, list) or not isinstance(notes, str) or not all(
                    isinstance(f, dict) and isinstance(f.get("name", ""), str) and isinstance(f.get("data", ""), str)
                    for f in raw):
                return self._json(400, {"error": "files must be [{name, data}] and notes text"})
            if not claim_run(rid):
                return self._json(409, {"error": "a job is already running on %s" % rid})
            try:
                try:
                    files = [(f.get("name") or "file", base64.b64decode(f.get("data") or "")) for f in raw]
                    written = EV.add_material(rpath, files, notes)
                except (ValueError, TypeError) as e:
                    return self._json(400, {"error": str(e) or "a file could not be read"})
                job = start_job("update", rid, build_prompt("update", {"run": rid, "files": ", ".join(written)}))
            finally:
                release_run(rid)
            return self._json(200, {"job": job["id"], "run": rid, "status": job["status"],
                                    "command": job["command"], "files": written})

        m = re.match(r"^/api/runs/([^/]+)/finish$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            core.find_run(rid)
            if running_job(rid):
                return self._json(409, {"error": "a run is still working on it"})
            ok, out = finish_run(rid)
            return self._json(200 if ok else 422, {"ok": ok, "output": out})

        m = re.match(r"^/api/jobs/([^/]+)/cancel$", path)
        if m:
            ok = cancel_job(m.group(1))
            return self._json(200 if ok else 400, {"ok": ok} if ok else {"error": "not running"})

        m = re.match(r"^/api/decider/([^/]+)$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            mode, rpath = core.find_run(rid)
            if mode != "evaluate":
                return self._json(400, {"error": "not an evaluate run"})
            dec = {"run": rid, "cells": body.get("cells") or {}, "companies": body.get("companies") or {},
                   "history": body.get("history") or [], "saved_at": core.now_iso(), "by": core.decider(),
                   "via": "local app"}
            probs = schema.validate_decider(dec)
            if schema.errors(probs):
                return self._json(400, {"problems": probs})
            core.write_json(os.path.join(rpath, "decider.json"), dec)
            render.render_matrix(rpath)
            return self._json(200, {"ok": True, "saved_at": dec["saved_at"]})

        # discover → evaluate hand-off (the person's pick)
        m = re.match(r"^/api/send/([^/]+)$", path)
        if m:
            rid = m.group(1)
            mode, rpath = core.find_run(rid)
            if mode != "discover":
                return self._json(400, {"error": "not a discover run"})
            comps = core.read_json(os.path.join(rpath, "companies.json"))["companies"]
            by = {c["slug"]: c for c in comps}
            picked = [dict(by[s], origin={"discover_run": rid}) for s in body.get("slugs") or [] if s in by]
            if not picked:
                return self._json(400, {"error": "pick at least one company"})
            new = EV.create_run(picked, body.get("thesis") or core.load_run(rpath)["thesis"], origin=rid)
            return self._json(200, {"run": new})

        # drafts of the person's own words, from their calls (read-only; saved only by the person)
        m = re.match(r"^/api/narrate/([^/]+)$", path)
        if m:
            rid = core.check_run_id(m.group(1)); mode, rpath = core.find_run(rid)
            if mode != "evaluate": return self._json(400, {"error": "not an evaluate run"})
            slugs = [c["slug"] for c in core.read_json(os.path.join(rpath, "companies.json"))["companies"]]
            if body.get("company") not in slugs: return self._json(400, {"error": "which company?"})
            job = start_narrate(rid, rpath, body["company"], body.get("lang"))
            if not job: return self._json(503, {"error": "Claude Code is not installed on this computer"})
            return self._json(200, {"status": job["status"]})
        m = re.match(r"^/api/draft/([^/]+)$", path)
        if m:
            rid = core.check_run_id(m.group(1))
            mode, rpath = core.find_run(rid)
            if mode != "evaluate":
                return self._json(400, {"error": "not an evaluate run"})
            slugs = [c["slug"] for c in core.read_json(os.path.join(rpath, "companies.json"))["companies"]]
            if body.get("company") not in slugs:
                return self._json(400, {"error": "which company?"})
            c = start_chat(draft_prompt(rid, body["company"], body.get("lang")), web=False)
            if not c:
                return self._json(503, {"error": "Claude Code is not installed on this computer"})
            return self._json(200, {"id": c["id"]})

        # a question about what the app shows (read-only)
        if path == "/api/chat":
            q = body.get("question")
            if not isinstance(q, str) or not q.strip():
                return self._json(400, {"error": "ask a question"})
            rid = body.get("run") or None
            if rid:
                core.check_run_id(rid)
                core.find_run(rid)
            hist = body.get("history") if isinstance(body.get("history"), list) else []
            web = body.get("web") is not False
            c = start_chat(chat_prompt(q.strip()[:2000], rid, hist, web), web, read=not rid)  # a run's record is in the prompt
            if not c:
                return self._json(503, {"error": "Claude Code is not installed on this computer"})
            return self._json(200, {"id": c["id"]})

        # start runs
        if path == "/api/jobs":
            return self._start(body)
        return self._json(404, {"error": "not found"})


def _start_impl(handler, body):
    rid = body.get("run")
    if not rid:
        return _start_new(handler, body)
    core.check_run_id(rid)
    if not claim_run(rid):
        return handler._json(409, {"error": "a job is already running on %s" % rid})
    try:
        return _start_new(handler, body)
    finally:
        release_run(rid)


def _start_new(handler, body):
    kind = body.get("kind")
    rid = body.get("run")
    if rid:
        core.check_run_id(rid)
    if kind == "discover":
        if rid:  # retry an existing run with its recorded scope
            run = core.load_run(core.run_dir("discover", rid))
            th, sc, hunt = run["thesis"], run.get("scope") or {}, run.get("hunt") or []
            industry, geo, note = sc.get("industry") or [], sc.get("geography") or [], sc.get("note") or ""
            depth, problem, lanes = run.get("depth") or "quick", sc.get("problem") or "", run.get("lanes") or []
        else:
            th = core.check_name(body.get("thesis") or core.load_config()["default_thesis"])
            industry = [x for x in body.get("industry") or [] if x.strip()]
            geo = [x for x in body.get("geography") or [] if x.strip()]
            hunt, note = body.get("hunt") or [], body.get("note") or ""
            problem = (body.get("problem") or "").strip()
            depth = body.get("depth") or "wide"
            if depth not in DS.DEPTHS:
                return handler._json(400, {"error": "depth must be quick or wide"})
            if (not industry and not problem) or not geo:
                return handler._json(400, {"error": "choose a region, and an industry or a problem"})
            rid, _ = DS.create_run(th, industry, geo, hunt, note, depth, problem)
            run = core.load_run(core.run_dir("discover", rid))
            hunt, lanes = run.get("hunt") or [], run.get("lanes") or []
        prompt = build_prompt("discover", {"run": rid, "thesis": th, "industry": ", ".join(industry) or "(none: search from the problem)",
                                           "geo": ", ".join(geo), "hunt": " ".join(hunt) or "off",
                                           "note": note or "none", "problem": problem or "none",
                                           "lanes": "%s (%s)" % (" ".join(lanes), depth)})
    elif kind == "evaluate":
        th = core.load_run(core.run_dir("evaluate", rid))["thesis"] if rid else \
            core.check_name(body.get("thesis") or core.load_config()["default_thesis"])
        if not T.load(th).get("criteria"):
            return handler._json(400, {"error": "thesis %r has no criteria — add them in the Thesis tab first" % th})
        basis = body.get("basis") or "public"
        if basis not in EV.BASES:
            return handler._json(400, {"error": "basis must be public or materials"})
        if not rid:
            comps = EV.companies_from_names(body.get("companies") or [], "named in the app")
            if not comps:
                return handler._json(400, {"error": "name at least one company"})
            files = []
            if basis == "materials":
                if len(comps) != 1:
                    return handler._json(400, {"error": "after a first contact, evaluate one company at a time"})
                try:
                    files = [(f.get("name") or "file", base64.b64decode(f.get("data") or ""))
                             for f in body.get("files") or []]
                except (ValueError, TypeError):
                    return handler._json(400, {"error": "a file could not be read"})
                if not files and not (body.get("notes") or "").strip():
                    return handler._json(400, {"error": "add the deck or your notes from the call"})
            if body.get("identify") and len(comps) != 1:
                return handler._json(400, {"error": "evaluate one company at a time"})
            deal = {"round": comps[0].get("raising") if len(comps) == 1 else "",
                    "valuation": str(body.get("valuation") or "")}
            rid = EV.create_run(comps, th, basis=basis, deal=deal)
            if basis == "materials":
                try:
                    EV.attach(core.run_dir("evaluate", rid), files, body.get("notes") or "")
                except ValueError as e:
                    return handler._json(400, {"error": str(e)})
            if body.get("identify"):
                # First make sure which company this is; the evaluation starts once the person confirms.
                rpath = core.run_dir("evaluate", rid)
                run = core.load_run(rpath)
                run["identify"] = {"query": comps[0]["name"], "hint": str(body.get("hint") or "").strip()[:300],
                                   "lenses": bool(body.get("lenses")), "status": "searching"}
                core.save_run(rpath, run)
                job = start_job("identify", rid, identify_prompt(rid))
                return handler._json(200, {"job": job["id"], "run": rid, "status": job["status"],
                                           "command": job["command"]})
        else:
            run = core.load_run(core.run_dir("evaluate", rid))
            if (run.get("identify") or {}).get("status") not in (None, "confirmed"):
                return handler._json(400, {"error": "confirm which company this is first"})
            basis = run.get("basis") or "public"
        lenses = bool(body.get("lenses"))
        prompt = build_prompt("evaluate", {
            "run": rid, "thesis": th, "lenses": "yes — run step 7" if lenses else "no — skip step 7",
            "basis": ("after a first contact — the company's material is in input/ (see INVENTORY.md); "
                      "follow the after-contact steps" if basis == "materials"
                      else "research only — no contact yet, public sources"),
            "lens_tail": ", then the lenses and `evaluate.py personas %s`" % rid if lenses else ""})
    elif kind == "lenses":
        if not rid:
            return handler._json(400, {"error": "which run?"})
        prompt = build_prompt("lenses", {"run": rid})
    elif kind == "translate":
        if not rid:
            return handler._json(400, {"error": "which run?"})
        mode, _ = core.find_run(rid)
        lang = body.get("lang") or core.lang("ui")
        if lang not in core.UI_LANGS:
            return handler._json(400, {"error": "unknown language"})
        prompt = build_prompt("translate", {"run": rid, "mode": mode, "lang": lang,
                                            "lang_name": {"ko": "Korean", "en": "English"}.get(lang, lang)})
    elif kind == "memo":
        if not rid:
            return handler._json(400, {"error": "which run?"})
        mode, rpath = core.find_run(rid)
        slugs = [c["slug"] for c in core.read_json(os.path.join(rpath, "companies.json"))["companies"]]
        if mode != "evaluate" or body.get("company") not in slugs:
            return handler._json(400, {"error": "which company?"})
        prompt = build_prompt("memo", {"run": rid, "company": body["company"]})
    else:
        return handler._json(400, {"error": "unknown kind"})
    job = start_job(kind, rid, prompt)
    if kind == "memo":  # when the facts are in, the prose is rewritten from the calls and the new facts
        job["company"], job["lang"] = body["company"], body.get("lang")
    return handler._json(200, {"job": job["id"], "run": rid, "status": job["status"],
                               "command": job["command"]})


Handler._start = _start_impl


def bind(port, tries=20, host="127.0.0.1"):
    """The requested port, or the next free one if another program already holds it."""
    last = None
    for p in range(port, port + tries):
        try:
            return ThreadingHTTPServer((host, p), Handler), p
        except OSError as e:  # address already in use
            last = e
    raise SystemExit("dealgate: ports %d-%d are all in use (%s). Try: python3 app.py --port 9000"
                     % (port, port + tries - 1, last))


def serve(port=8765, open_browser=True, phone=False):
    load_jobs()
    ThreadingHTTPServer.daemon_threads = True
    if phone:
        PHONE.update(on=True, key=phone_key())
    httpd, got = bind(port, host="0.0.0.0" if phone else "127.0.0.1")
    if got != port:
        print("Port %d is in use by another program — using %d instead." % (port, got))
    port = got
    url = "http://127.0.0.1:%d/" % port
    print("dealgate is running at %s  (Ctrl+C to stop)" % url)
    print("Claude Code CLI: %s" % (claude_path() or "not found — runs will show a command to paste"))
    if phone:
        links = phone_links(port)
        print("")
        print("Phone: open this link once on your phone (it remembers you afterwards):")
        for l in links:
            print("  [%s]  %s" % ("Tailscale — works anywhere" if l["via"] == "tailscale" else "same Wi-Fi only", l["url"]))
        if not any(l["via"] == "tailscale" for l in links):
            print("  (Tailscale not found — install it on this Mac and the phone for access away from this Wi-Fi.)")
        qr = shutil.which("qrencode")
        if qr and links:
            subprocess.run([qr, "-t", "ANSIUTF8", links[0]["url"]])
        print("Keep the link private: it opens your runs. Delete .phone-key to change it.")
    if open_browser:
        import webbrowser
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped.")
