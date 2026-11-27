#!/usr/bin/env python3
"""translate.py — show a run's pages in the reader's language without touching the record.

Company records and evidence are written in `language.artifacts`. When the person reads the app
in another language (`language.ui`), the pages can show a translation of the free text beside
the original record, which stays the source of truth. A translation is a plain dictionary,
original text -> translated text, kept at <run>/work/i18n/<lang>.json. Pages swap a string only
when the dictionary has it, so a partial file is safe and nothing else changes.

    translate.py todo <run> [--lang ko]     write work/i18n/<lang>.todo.json: strings still to translate
    translate.py merge <run> [--lang ko]    fold a filled todo file into work/i18n/<lang>.json
    translate.py status <run> [--lang ko]   how many strings are translated

Translate faithfully: same claims, same hedges, same numbers, units and dates. Keep company,
person, product and source names, URLs and refs (B1-2) as they are. Never soften, strengthen,
summarise or add — a translation that leans breaks the same rule a verdict does.
The person's own notes and calls (decider.json) are never extracted: they are already theirs.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core  # noqa: E402

# Free-text fields worth translating, wherever they appear in a run's JSON.
FIELDS = {"one_line", "what_they_do", "why_now", "team", "segment", "region", "claim", "detail",
          "notes", "note", "reason", "what", "why", "ask", "source_hint", "what_each_measures",
          "reasoning", "problem", "summary", "use", "label"}
FILES = ("companies.json", "coverage.json", "evidence.json", "personas.json")


def _walk(x, out):
    if isinstance(x, dict):
        for k, v in x.items():
            if k in FIELDS and isinstance(v, str):
                s = v.strip()
                if s and not s.startswith("http") and any(c.isalpha() for c in s):
                    out.setdefault(v, "")
            elif k in FIELDS and isinstance(v, dict):
                continue  # already per-language ({en, ko})
            else:
                _walk(v, out)
    elif isinstance(x, list):
        for v in x:
            _walk(v, out)


def strings(run_dir):
    """Every translatable string in the run, in file order."""
    out = {}
    for f in FILES:
        p = os.path.join(run_dir, f)
        if os.path.exists(p):
            _walk(core.read_json(p), out)
    run = core.load_run(run_dir)
    sc = run.get("scope") or {}
    for k in ("industry", "geography"):
        for v in sc.get(k) or []:
            if isinstance(v, str) and v.strip():
                out.setdefault(v, "")
    if sc.get("problem"):
        out.setdefault(sc["problem"], "")
    return out


def path(run_dir, lang, todo=False):
    return os.path.join(run_dir, "work", "i18n", "%s%s.json" % (lang, ".todo" if todo else ""))


def load(run_dir):
    """{lang: {original: translation}} for every finished dictionary in the run."""
    d = os.path.join(run_dir, "work", "i18n")
    out = {}
    if not os.path.isdir(d):
        return out
    for f in sorted(os.listdir(d)):
        lang = f[:-5]
        if not f.endswith(".json") or "." in lang or lang not in core.UI_LANGS:
            continue
        data = core.read_json(os.path.join(d, f), default={}) or {}
        tr = data.get("strings") if isinstance(data.get("strings"), dict) else data
        out[lang] = {k: v for k, v in tr.items() if isinstance(k, str) and isinstance(v, str) and v.strip()}
    return out


def missing(run_dir, lang):
    have = load(run_dir).get(lang, {})
    return {k: "" for k in strings(run_dir) if k not in have}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="translate.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("todo", "merge", "status"))
    ap.add_argument("run")
    ap.add_argument("--lang", default=None, help="default: language.ui in config.json")
    a = ap.parse_args(argv)
    lang = a.lang or core.lang("ui")
    if lang not in core.UI_LANGS:
        sys.exit("[translate] --lang must be one of %s" % ", ".join(core.UI_LANGS))
    _, run_dir = core.find_run(a.run)
    if a.cmd == "todo":
        todo = missing(run_dir, lang)
        p = path(run_dir, lang, todo=True)
        core.write_json(p, {"lang": lang, "how": "Fill each empty value with the %s translation of its key. "
                            "Faithful: no softening, no summarising; keep names, numbers, URLs and refs. "
                            "Then: translate.py merge %s" % (lang, a.run), "strings": todo})
        print("[translate] %d strings to translate -> %s" % (len(todo), core.rel(p)))
        return 0
    if a.cmd == "merge":
        p = path(run_dir, lang, todo=True)
        todo = (core.read_json(p, default={}) or {}).get("strings") or {}
        have = load(run_dir).get(lang, {})
        added = {k: v for k, v in todo.items() if isinstance(v, str) and v.strip()}
        have.update(added)
        core.write_json(path(run_dir, lang), {"lang": lang, "strings": have})
        left = len(missing(run_dir, lang))
        if os.path.exists(p) and not left:
            os.remove(p)
        print("[translate] merged %d; %d still untranslated. Re-run close to redraw the pages." % (len(added), left))
        return 0
    allx = strings(run_dir)
    have = load(run_dir).get(lang, {})
    print("[translate] %s: %d of %d strings translated" % (lang, sum(1 for k in allx if k in have), len(allx)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
