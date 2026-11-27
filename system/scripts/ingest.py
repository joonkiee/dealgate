#!/usr/bin/env python3
"""ingest.py — inventory the OPTIONAL private material for an evaluate run.

The default assumption is that the person knows little about the company and
evaluation runs on public sources. `runs/evaluate/<run>/input/` is for the
exception: a deck, a data room extract, a forwarded thread — likely when the
company is already known.

If the folder is empty (the normal case) this says so and does nothing. If it
has files, it writes `input/INVENTORY.md`: what is there, which coordinate
probe (market / product / team / deal) it most likely informs, and — the part
that matters — **which files have no extractable text**, so the screener never
silently "reads" an image-only PDF and draws a conclusion from nothing.

Anything the company supplied is self-reported. Evidence items citing it use
`source: "input:<file>"` and grade `self-reported`.

    python3 system/scripts/ingest.py <evaluate-run-id>
"""
import argparse
import os
import re
import sys

import core as S

SKIP_NAMES = {".DS_Store", "INVENTORY.md"}
SKIP_PREFIX = ("~$", ".")

# filename keyword -> the coordinate probe (hypothesis-themes.json `probe`) it most likely informs.
# Matched on word boundaries and scored, not first-substring-wins: "leadership
# team" must not land in product because it contains "ip".
ROUTING = [
    ("team",    ["team", "teams", "founder", "founders", "leadership", "esop", "option plan",
                 "people", "hr", "org chart", "employment", "background", "cv", "bios"]),
    ("market",  ["market", "markets", "competitive", "competitor", "competitors", "landscape",
                 "tam", "policy", "industry", "commercial", "demand", "drivers"]),
    ("product", ["technology", "technical", "patent", "patents", "trademark", "trademarks",
                 "ip", "intellectual", "engineering", "pilot", "product", "validation",
                 "spec", "science", "scientific", "publication", "publications",
                 "deployment", "roadmap", "biosafety", "regulatory", "whs", "safety"]),
    ("deal",    ["financial", "financials", "cap table", "capital", "raise", "valuation",
                 "model", "revenue", "customer", "customers", "pipeline", "contract",
                 "contracts", "agreement", "agreements", "tax", "invoice", "term sheet",
                 "shareholder", "shareholders", "constitution", "licence", "license",
                 "lease", "insurance", "mou", "loi", "los", "letter of support"]),
]
ROUTING_RE = [(m, [re.compile(r"(?<![a-z0-9])%s(?![a-z0-9])" % re.escape(k)) for k in keys])
              for m, keys in ROUTING]

TEXTY = {".md", ".txt", ".csv", ".json", ".eml", ".html", ".htm"}
OFFICE = {".docx", ".doc", ".xlsx", ".xls", ".pptx", ".ppt"}
IMAGES = {".png", ".jpg", ".jpeg", ".gif", ".tiff", ".bmp", ".heic"}


def route(rel):
    """Best-scoring module wins; ties break by ROUTING order. Guesses only —
    the inventory says so."""
    low = rel.lower()
    best, best_score = "unrouted", 0
    for module, pats in ROUTING_RE:
        score = sum(1 for p in pats if p.search(low))
        if score > best_score:
            best, best_score = module, score
    return best


def pdf_text_check(path):
    """Return (status, note). Image-only PDFs are the trap worth catching."""
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(path)
        pages = min(len(doc), 5)
        chars = 0
        for i in range(pages):
            chars += len(doc[i].get_text().strip())
        total = len(doc)
        doc.close()
        if chars < 40 * pages:
            return ("image-only", "only %d chars of text across the first %d pages - "
                                  "looks like a scan. The screener must *look* at it with Read "
                                  "(%d pages total)." % (chars, pages, total))
        return ("text", "text extracts cleanly (%d pages)" % total)
    except ImportError:
        pass
    except Exception as e:
        return ("unknown", "could not read: %s" % e)
    try:
        import pypdf
        r = pypdf.PdfReader(path)
        chars = sum(len((r.pages[i].extract_text() or "").strip())
                    for i in range(min(len(r.pages), 5)))
        if chars < 200:
            return ("image-only", "only %d chars of text - looks like a scan." % chars)
        return ("text", "text extracts cleanly (%d pages)" % len(r.pages))
    except Exception as e:
        return ("unknown", "could not read: %s" % e)


def classify(path, rel):
    ext = os.path.splitext(rel)[1].lower()
    size = os.path.getsize(path)
    if ext == ".pdf":
        status, note = pdf_text_check(path)
    elif ext in TEXTY:
        status, note = "text", "readable as-is"
    elif ext in OFFICE:
        status, note = "office", "readable with the Read tool"
    elif ext in IMAGES:
        status, note = "image", "image - needs to be looked at"
    else:
        status, note = "unknown", "unrecognised format"
    return {"rel": rel, "ext": ext or "(none)", "size": size,
            "status": status, "note": note, "module": route(rel)}


def human(size):
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return "%.0f%s" % (size, unit) if unit == "B" else "%.1f%s" % (size, unit)
        size /= 1024.0


def main():
    ap = argparse.ArgumentParser(prog="ingest.py")
    ap.add_argument("run")
    args = ap.parse_args()
    mode, ddir = S.find_run(args.run)
    if mode != "evaluate":
        sys.exit("[ingest] %s is a discover run — private material belongs to an evaluate run" % args.run)
    return build(args.run, ddir)


def build(run_id, ddir):
    """Write input/INVENTORY.md for an evaluate run. Returns (n_files, n_unreadable)."""
    indir = os.path.join(ddir, "input")
    os.makedirs(indir, exist_ok=True)

    files = []
    for root, dirs, names in os.walk(indir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for n in sorted(names):
            if n in SKIP_NAMES or n.startswith(SKIP_PREFIX):
                continue
            full = os.path.join(root, n)
            files.append(classify(full, os.path.relpath(full, indir)))

    if not files:
        print("[ingest] %s/input/ is empty - that is the normal path. Evaluation runs on public sources." % run_id)
        print("         If you have private material, drop it in that folder and re-run.")
        return (0, 0)

    by_module = {}
    for f in files:
        by_module.setdefault(f["module"], []).append(f)
    unreadable = [f for f in files if f["status"] in ("image-only", "image", "unknown")]

    out = [
        "# Private-material inventory - %s\n" % run_id,
        "> Generated by `system/scripts/ingest.py`. This is an **optional** path - "
        "if the folder is empty the pipeline runs on public sources alone.\n>\n"
        "> The screener treats what is here as evidence to cross-check against the public "
        "record. Anything the company supplied is an interested party's statement: cite it "
        "as `input:<file>` and grade it `self-reported`, never `independent`.\n\n",
        "**%d files - %d need attention**\n\n" % (len(files), len(unreadable)),
    ]

    if unreadable:
        out.append("## Files whose text will not extract (handle these first)\n\n"
                   "> If the screener believes it 'read' one of these, the claim is built on "
                   "nothing. Look at the file with the Read tool, or - if that fails - record a "
                   "gap that says **'could not read'** and draw no claim from it.\n\n")
        for f in unreadable:
            out.append("- `%s` — %s\n" % (f["rel"], f["note"]))
        out.append("\n")

    order = ["market", "product", "team", "deal", "unrouted"]
    label = {"market": "Market", "product": "Product & tech", "team": "Team", "deal": "Deal",
             "unrouted": "Unrouted"}
    out.append("## Likely probe (guessed from filenames — a hint, not a rule)\n\n")
    for m in order:
        group = by_module.get(m)
        if not group:
            continue
        out.append("### %s (%d)\n\n" % (label[m], len(group)))
        out.append("| File | Type | Size | Readable |\n|---|---|---|---|\n")
        for f in group:
            flag = "⚠ " if f["status"] in ("image-only", "image", "unknown") else ""
            out.append("| `%s` | %s | %s | %s%s |\n"
                       % (f["rel"], f["ext"], human(f["size"]), flag, f["note"]))
        out.append("\n")

    inv = os.path.join(indir, "INVENTORY.md")
    S.write_text(inv, "".join(out))
    print("[ingest] wrote %s - %d files, %d need attention." % (inv, len(files), len(unreadable)))
    for f in unreadable[:10]:
        print("   ⚠ %s — %s" % (f["rel"], f["note"]))
    if len(unreadable) > 10:
        print("   ... and %d more" % (len(unreadable) - 10))
    return (len(files), len(unreadable))


if __name__ == "__main__":
    main()
    sys.exit(0)
