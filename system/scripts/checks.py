"""checks.py — states the page shows, worked out in code from evidence.json. No agent writes them.

  * claim_checks: every claim the company makes about itself (a self-reported item: its deck, its
    site, a founder interview) with where the public record stands on it —
        conflict   another item measures the same thing differently (a `conflicts` entry names it)
        confirmed  an independent item says it `confirms` the claim (and the verifier did not block it)
        open       nothing independent bears on it yet
    These describe the evidence, never the company: a confirmed claim is not a merit, an open
    one is not a risk. They keep the claim's own side (for / against) and thesis order.
  * thin_cells: cells whose evidence is thin, so a second look is worth one more pass — empty,
    only the company's word, one source, or a claim the verifier blocked.
  * updates: which cells new material changed, and which calls the person made before it arrived.
"""
from schema import cell_items as _items, refs_list as _refs

CLAIM_STATES = ("conflict", "confirmed", "open")
THIN_REASONS = ("empty", "company_only", "one_source", "blocked")


def claim_checks(ev):
    """[{company, criterion, side, ref, claim, source, date, state, by: [refs], blocked}] in cell order."""
    cells = ev.get("cells") or []
    confirmed_by, in_conflict = {}, {}
    known = {(c.get("company"), it.get("ref")) for c in cells for _, it in _items(c)}
    for cell in cells:
        co = cell.get("company")
        for _, it in _items(cell):
            if it.get("grade") == "independent" and (it.get("verifier") or {}).get("status") != "blocker":
                for r in _refs(it.get("confirms")):
                    confirmed_by.setdefault((co, r), []).append(it.get("ref"))
        for c in cell.get("conflicts") or []:
            a, b = c.get("a"), c.get("b")
            if (co, a) in known and (co, b) in known:  # both sides real items of this company
                in_conflict.setdefault((co, a), []).append(b)
                in_conflict.setdefault((co, b), []).append(a)
    out = []
    for cell in cells:
        co = cell.get("company")
        for side, it in _items(cell):
            if it.get("grade") != "self-reported":
                continue
            k = (co, it.get("ref"))
            state = "conflict" if k in in_conflict else "confirmed" if k in confirmed_by else "open"
            out.append({"company": co, "criterion": cell.get("criterion"), "side": side, "ref": it.get("ref"),
                        "claim": it.get("claim"), "source": it.get("source"), "date": it.get("date"),
                        "state": state, "by": in_conflict.get(k) or confirmed_by.get(k) or [],
                        "blocked": (it.get("verifier") or {}).get("status") == "blocker"})
    return out


def _source_key(s):
    s = (s or "").strip().lower()
    if s.startswith("input:"):
        return s.split("#")[0].split(" ")[0]
    for pre in ("https://", "http://"):
        if s.startswith(pre):
            s = s[len(pre):]
    return s.split("/")[0].replace("www.", "")


def thin_cells(ev, columns):
    """columns: {company: [criterion ids that apply]}. Returns [{company, criterion, reasons}]."""
    by = {(c.get("company"), c.get("criterion")): c for c in ev.get("cells") or []}
    out = []
    for co, crits in columns.items():
        for cr in crits:
            cell = by.get((co, cr)) or {}
            its = [it for _, it in _items(cell)]
            why = []
            if not its:  # a gap saying "nothing found" is still a cell worth a second look
                why.append("empty")
            else:
                if not any(it.get("grade") == "independent" for it in its):
                    why.append("company_only")
                if len({_source_key(it.get("source")) for it in its}) == 1:
                    why.append("one_source")
                if any((it.get("verifier") or {}).get("status") == "blocker" for it in its):
                    why.append("blocked")
            if why:
                out.append({"company": co, "criterion": cr, "reasons": why})
    return out


def snapshot(ev):
    """{company: [refs]} — taken when new material arrives, so the page can tell what it added."""
    out = {}
    for cell in ev.get("cells") or []:
        out.setdefault(cell.get("company"), []).extend(it.get("ref") for _, it in _items(cell) if it.get("ref"))
    return out


def updates(run, ev, decider):
    """What each material update added: {"last": {...} | None, "cells": {key: [new refs]},
    "after_call": [keys]} — a key is company::criterion. An update's refs are the ones on record
    when it was merged (`refs_after`, stamped at the close that followed it) minus those before it,
    so a later recheck is not counted as new material. A call made before that merge, in a cell
    the update changed, is listed so the person can look again; the call itself is never touched."""
    ups = [u for u in run.get("updates") or [] if isinstance(u, dict)]
    now = snapshot(ev)
    cells, at_by_cell = {}, {}
    for u in ups:
        before = {co: set(refs) for co, refs in (u.get("refs_before") or {}).items()}
        after = u.get("refs_after") or now
        added = {co: set(after.get(co) or []) - refs for co, refs in before.items()}
        for cell in ev.get("cells") or []:
            co = cell.get("company")
            new = [it.get("ref") for _, it in _items(cell) if it.get("ref") in added.get(co, ())]
            if new:
                k = "%s::%s" % (co, cell.get("criterion"))
                cells[k] = sorted(set(cells.get(k, [])) | set(new))
                at_by_cell[k] = u.get("merged_at") or u.get("at")
    after = []
    for k, at in at_by_cell.items():
        call = ((decider or {}).get("cells") or {}).get(k) or {}
        if call.get("call") and call.get("at") and at and call["at"] <= at:
            after.append(k)
    last = ups[-1] if ups else None
    return {"last": ({"at": last.get("at"), "files": last.get("files") or []} if last else None),
            "cells": cells, "after_call": sorted(after)}
