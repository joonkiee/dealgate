"""core.py — shared helpers for both modes (discover, evaluate).

Everything here is plumbing: paths, config, JSON I/O, run folders. The rules
that make this system what it is live in schema.py (what an agent may write)
and in prompts/RULES.md (how an agent should behave).

Layout, relative to the repository root:

    theses/<name>.json             the user's thesis — shared by both modes
    runs/discover/<run-id>/        run.json, companies.json, coverage.json, landscape.html
    runs/evaluate/<run-id>/        run.json, companies.json, evidence.json,
                                   decider.json, input/, matrix.html
    followups/records.json         what later happened to companies seen here

Every step is a CLI that reads JSON and writes JSON, so a desktop shell can call
the same scripts later without this repository changing shape.
"""
import json
import os
import re
import sys
import secrets
from datetime import date, datetime, timezone

SYSTEM_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(SYSTEM_DIR)

THESES_DIR = os.path.join(PROJECT_ROOT, "theses")
RUNS_DIR = os.path.join(PROJECT_ROOT, "runs")
FOLLOWUPS_DIR = os.path.join(PROJECT_ROOT, "followups")
SOURCING_DIR = os.path.join(PROJECT_ROOT, "sourcing")
CONFIG_PATH = os.path.join(PROJECT_ROOT, "config.json")
THEMES_PATH = os.path.join(SYSTEM_DIR, "hypothesis-themes.json")
PRESETS_PATH = os.path.join(SYSTEM_DIR, "thesis-presets.json")

MODES = ("discover", "evaluate")
UI_LANGS = ("en", "ko")
_CODE_ROOT = PROJECT_ROOT

_CONFIG_CACHE = None
_CONFIG_MTIME = None
RUN_ID_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-[de]\d+$")
# Thesis names are file names: letters (any script, so Korean works), digits, - and _; no spaces.
NAME_RE = re.compile(r"^[^\W_][\w-]{0,79}$")


def reset_cache():
    """Tests point PROJECT_ROOT elsewhere; they call this to drop cached config."""
    global _CONFIG_CACHE
    _CONFIG_CACHE = None


def set_root(root):
    """Re-anchor the person's data (theses, runs, followups, config) at another root.

    Used by tests, by the shipped example, and later by a desktop shell that keeps
    data outside the install folder. The sourcing playbook falls back to the one
    shipped beside the code when the root has none of its own.
    """
    global PROJECT_ROOT, THESES_DIR, RUNS_DIR, FOLLOWUPS_DIR, SOURCING_DIR, CONFIG_PATH
    root = os.path.abspath(root)
    PROJECT_ROOT = root
    THESES_DIR = os.path.join(root, "theses")
    RUNS_DIR = os.path.join(root, "runs")
    FOLLOWUPS_DIR = os.path.join(root, "followups")
    own = os.path.join(root, "sourcing")
    SOURCING_DIR = own if os.path.isdir(own) else os.path.join(_CODE_ROOT, "sourcing")
    CONFIG_PATH = os.path.join(root, "config.json")
    reset_cache()


# ── time ─────────────────────────────────────────────────────────────────────

def now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def today():
    return date.today().isoformat()


# ── JSON I/O ─────────────────────────────────────────────────────────────────

def read_json(path, default=None):
    if not os.path.exists(path):
        if default is not None:
            return default
        sys.exit("[core] not found: %s" % rel(path))
    with open(path, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except ValueError as e:
            sys.exit("[core] %s is not valid JSON: %s" % (rel(path), e))


def write_text(path, text):
    """Atomic write. The temp file is unique per call, so two writers of the same file
    (the local app saves calls and job state from several threads) never share one."""
    d = os.path.dirname(path)
    os.makedirs(d, exist_ok=True)
    tmp = os.path.join(d, ".%s.%s.tmp" % (os.path.basename(path), secrets.token_hex(6)))
    try:
        with open(tmp, "x", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def write_json(path, data):
    write_text(path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def rel(path):
    try:
        return os.path.relpath(path, PROJECT_ROOT)
    except ValueError:
        return path


def slugify(name):
    s = re.sub(r"[^a-z0-9]+", "-", (name or "").lower()).strip("-")
    return s or "company"


# ── config ───────────────────────────────────────────────────────────────────

def load_config():
    """config.json with defaults for anything missing. Never raises.

    Cached, but re-read when the file changes, so a long-running app picks up
    `setup.py` edits without a restart.
    """
    global _CONFIG_CACHE, _CONFIG_MTIME
    try:
        mtime = os.path.getmtime(CONFIG_PATH)
    except OSError:
        mtime = None
    if _CONFIG_CACHE is not None and mtime == _CONFIG_MTIME:
        return _CONFIG_CACHE
    _CONFIG_MTIME = mtime
    cfg = {}
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
    except (IOError, ValueError):
        pass
    dec = cfg.get("decider") or {}
    lang = cfg.get("language") or {}
    out = dict(cfg)
    out["decider"] = {
        "name": (dec.get("name") or "").strip(),
        "role": (dec.get("role") or "Partner").strip(),
    }
    out["language"] = {
        "conversation": lang.get("conversation") or "en",
        "artifacts": lang.get("artifacts") or "en",
        "briefs": lang.get("briefs") or "en",
        # The app's and the pages' own labels. Only "en" and "ko" are translated.
        "ui": lang.get("ui") if lang.get("ui") in UI_LANGS else "en",
    }
    out["default_thesis"] = (cfg.get("default_thesis") or "default").strip()
    _CONFIG_CACHE = out
    return out


def decider():
    d = load_config()["decider"]
    return d["name"] or d["role"]


def lang(which="conversation"):
    return load_config()["language"].get(which, "en")


# ── runs ─────────────────────────────────────────────────────────────────────

def mode_dir(mode):
    if mode not in MODES:
        sys.exit("[core] unknown mode: %r" % mode)
    return os.path.join(RUNS_DIR, mode)


def new_run(mode):
    """Create and return (run_id, path): `<date>-d<N>` / `<date>-e<N>`, unique across modes.

    The folder is claimed with an exclusive mkdir, so two runs started in the same
    second (the local app allows that) never share an id.
    """
    base = mode_dir(mode)
    os.makedirs(base, exist_ok=True)
    tag, n = mode[0], 1
    while True:
        rid = "%s-%s%d" % (today(), tag, n)
        path = os.path.join(base, rid)
        try:
            os.mkdir(path)
            return rid, path
        except FileExistsError:
            n += 1


def run_dir(mode, run_id):
    return os.path.join(mode_dir(mode), run_id)


def check_run_id(run_id):
    if not RUN_ID_RE.match(run_id or ""):
        sys.exit("[core] %r is not a run id (expected e.g. 2026-11-05-e1)" % run_id)
    return run_id


def check_name(name):
    if not NAME_RE.match(name or ""):
        sys.exit("[core] %r: use letters, digits, '-' and '_' only" % name)
    return name


def find_run(run_id):
    """(mode, path) for a run id, searching both modes."""
    check_run_id(run_id)
    for mode in MODES:
        p = run_dir(mode, run_id)
        if os.path.isdir(p):
            return mode, p
    sys.exit("[core] no run named %r under runs/discover or runs/evaluate" % run_id)


def list_runs(mode):
    base = mode_dir(mode)
    if not os.path.isdir(base):
        return []
    return sorted((d for d in os.listdir(base)
                   if os.path.isfile(os.path.join(base, d, "run.json"))), reverse=True)


def load_run(path):
    return read_json(os.path.join(path, "run.json"))


def save_run(path, run):
    run["updated_at"] = now_iso()
    write_json(os.path.join(path, "run.json"), run)


def log_event(run, event, **extra):
    entry = {"at": now_iso(), "event": event}
    entry.update(extra)
    run.setdefault("history", []).append(entry)


# DEALGATE_ROOT lets the same scripts work on data kept elsewhere — the shipped
# example (system/examples/sample), tests, or a desktop app's data folder.
if os.environ.get("DEALGATE_ROOT"):
    set_root(os.environ["DEALGATE_ROOT"])
