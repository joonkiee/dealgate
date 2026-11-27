"""names.py — the name a person sees for a run: date + what it was about.

The run id (2026-11-07-d1) stays the folder name and the key every file uses. The title is only
what the app and the pages show, so it can change without breaking anything:

    261107 발굴 · AI 인프라·파운데이션 모델 외 1 · 한국 외 2
    261107 평가 · Diden Robotics
    261107 평가 · Diden Robotics (2)        <- same day, same subject

A title the person typed (`title_by: "person"`) is never replaced.
"""
import os

import core
import sourcing

WORD = {"discover": {"en": "Discover", "ko": "발굴"}, "evaluate": {"en": "Evaluate", "ko": "평가"}}
MORE = {"en": "+%d", "ko": "외 %d"}
AFTER = {"en": "after contact", "ko": "미팅 후"}


def _date(run):
    d = (run.get("id") or "")[:10]  # YYYY-MM-DD from the id
    return d[2:4] + d[5:7] + d[8:10] if len(d) == 10 else ""


def _label(x, lang):
    if lang == "ko":
        return (sourcing.load_menu().get("labels_ko") or {}).get(x, x)
    return x


def _short(items, lang):
    items = [i for i in items or [] if i]
    if not items:
        return ""
    head = _label(items[0], lang).split(" (")[0]
    return head + (" " + MORE[lang] % (len(items) - 1) if len(items) > 1 else "")


def subject(run, path, lang):
    if run.get("mode") == "discover":
        sc = run.get("scope") or {}
        what = _short(sc.get("industry"), lang)
        if not what and sc.get("problem"):
            p = sc["problem"].strip()
            what = p if len(p) <= 28 else p[:27].rstrip() + "…"
        return " · ".join(x for x in (what, _short(sc.get("geography"), lang)) if x)
    comps = core.read_json(os.path.join(path, "companies.json"), default={"companies": []}).get("companies") or []
    names = [c.get("name") for c in comps if c.get("name")]
    if run.get("identify") and run["identify"].get("status") != "confirmed":
        names = [run["identify"].get("query") or (names[0] if names else "")]
    s = names[0] + (" " + MORE[lang] % (len(names) - 1) if len(names) > 1 else "") if names else ""
    if run.get("basis") == "materials":
        s += " (%s)" % AFTER[lang]
    return s


def auto_title(run, path, lang=None):
    lang = lang if lang in ("en", "ko") else ("ko" if core.lang("ui") == "ko" else "en")
    parts = [_date(run), WORD.get(run.get("mode"), {}).get(lang, "")]
    head = " ".join(p for p in parts if p)
    sub = subject(run, path, lang)
    return head + (" · " + sub if sub else "")


def titles(run, path):
    """The title in each reader's language: the automatic one in both, or the person's own as typed.
    The stored title keeps its number suffix ("(2)") in both."""
    if run.get("title_by") == "person" and run.get("title"):
        return {"en": run["title"], "ko": run["title"]}
    cur = run.get("title") or ""
    suffix = cur[len(auto_title(run, path)):] if cur.startswith(auto_title(run, path)) else ""
    return {lang: auto_title(run, path, lang) + suffix for lang in ("en", "ko")}


def taken(except_id):
    out = set()
    for mode in core.MODES:
        for rid in core.list_runs(mode):
            if rid == except_id:
                continue
            t = (core.load_run(core.run_dir(mode, rid)).get("title") or "").strip()
            if t:
                out.add(t)
    return out


def assign(path, run=None, save=True):
    """Give the run its automatic title (numbered when another run has the same one), unless the
    person named it. Returns the title."""
    run = run or core.load_run(path)
    if run.get("title_by") == "person" and run.get("title"):
        return run["title"]
    base, used = auto_title(run, path), taken(run.get("id"))
    title, n = base, 2
    while title in used:
        title, n = "%s (%d)" % (base, n), n + 1
    if run.get("title") != title:
        run["title"] = title
        if save:
            core.save_run(path, run)
    return title


def rename(path, title):
    """The person's own name for the run; empty goes back to the automatic one."""
    run = core.load_run(path)
    title = " ".join(str(title or "").split())[:120]
    if title:
        run["title"], run["title_by"] = title, "person"
        core.save_run(path, run)
        return title
    run.pop("title_by", None)
    run.pop("title", None)
    return assign(path, run)
