#!/usr/bin/env python3
"""themes.py — the coordinate menu used to write thesis criteria. A combination across four axes.

Asking someone who knows almost nothing about a company to write a paragraph on
"why this is a deal" asks them to manufacture conviction they do not have. So the
first move is to place **what kind of bet this is** as coordinates, and to treat each
hypothesis's **killing question** as the thing research has to dig into.

    A when it wins (timing) · B why it wins (edge) · C why it keeps winning (moat)
    · D who and how (meta)

The point is the separation of B and C. An edge with no moat gets copied the moment
it works. Placing the coordinates triggers the `check` below, which makes that hole
visible instead of leaving it implicit.

    python3 system/scripts/themes.py               # full menu
    python3 system/scripts/themes.py show A1 B1 C5 D1
"""
import argparse
import json
import os
import sys

import core as S

MENU = S.THEMES_PATH
AXIS_LABEL = {"market": "market", "product": "product & tech", "team": "team", "deal": "deal"}
AXIS_ORDER = ["product", "market", "team", "deal"]


def load():
    if not os.path.exists(MENU):
        sys.exit("[themes] %s not found." % MENU)
    with open(MENU, "r", encoding="utf-8") as f:
        return json.load(f).get("axes", [])


def flat(axes):
    out = {}
    for ax in axes:
        for h in ax["hypotheses"]:
            out[h["id"]] = (ax, h)
    return out


def wrap(text, indent, width=88):
    """Soft-wrap at word boundaries. Good enough for terminal output."""
    words, line, lines = (text or "").split(" "), "", []
    for w in words:
        if line and len(line) + len(w) + 1 > width:
            lines.append(line); line = w
        else:
            line = (line + " " + w).strip()
    if line:
        lines.append(line)
    return ("\n" + indent).join(lines)


def cmd_menu(args):
    axes = load()
    print("[coordinates] Not one pick — a combination of axes. A deal usually holds several.")
    for ax in axes:
        print("\n── %s · %s %s" % (ax["id"], ax["name"], "─" * max(2, 46 - len(ax["name"]))))
        for h in ax["hypotheses"]:
            tag = "  (meta)" if h.get("meta") else ""
            print("  %-4s %-26s %s%s" % (h["id"], h["name"], h["bet"], tag))
        if ax.get("trap"):
            print("     " + wrap("TRAP " + ax["trap"].replace("**", ""), "       "))
    print("\n  -- how to pick --")
    print("  - usually one from each of A + B + C + D, or just the two or three strong axes.")
    print("  - nothing fits? write your own as \"other\". Do not force a fit.")
    print("  - then: themes.py show A1 B1 C5 D1")
    return 0


def check(picked, axes_present):
    """Name the structural holes the coordinates imply. This is why the tool exists."""
    out = []
    has = lambda a: a in axes_present

    if has("B") and not has("C"):
        out.append(("WARN", "There is an edge (B) but no moat (C) — meaning it gets copied the "
                            "moment it works. Decide whether this deal genuinely has no moat or "
                            "you have not found it yet. Good deals hold both."))
    if has("C") and not has("B"):
        out.append(("WARN", "There is a moat (C) but no early edge (B). A moat is the story after "
                            "you win. With no answer to what wins the first fight, the moat is "
                            "never reached."))
    if has("B") and has("C"):
        out.append(("OK", "Both B (why it wins now) and C (why it keeps winning) are present."))
    if not has("A"):
        out.append(("WARN", "No why-now (A). With no answer to why this failed five years ago and "
                            "works now, the deal cannot explain its own timing."))
    if has("A"):
        out.append(("!", "You picked A, so **name the date.** At the resolution of \"X shipped in "
                         "2023 and cut unit cost 90%\". No date means no A — it is hindsight."))
    if has("C"):
        out.append(("!", "Every moat needs **both** a benefit (cost down or price up) and a barrier "
                         "(why nobody follows). If you can only state one, it is not a moat."))
    if not has("D"):
        out.append(("-", "D (who and how) is empty. In an early deal the team is usually the "
                         "heaviest variable — check that leaving it out was deliberate."))
    if any(h.get("meta") for _, h in picked):
        out.append(("-", "D3 is not a theme of its own but a meta-condition. Write down **which** "
                         "of the hypotheses above is the non-consensus one. A good deal everyone "
                         "agrees on is already expensive."))
    return out


def cmd_show(args):
    axes = load()
    table = flat(axes)
    picked = []
    for key in args.ids:
        k = key.upper()
        if k not in table:
            print("[themes] unknown hypothesis: %r  (valid: %s)"
                  % (key, ", ".join(sorted(table))), file=sys.stderr)
            return 1
        picked.append(table[k])

    ids = [h["id"] for _, h in picked]
    print("[coordinates] " + " - ".join(ids))

    seen_axis, probes, axes_present = [], [], set()
    for ax, h in picked:
        axes_present.add(ax["id"])
        if ax["id"] not in seen_axis:
            seen_axis.append(ax["id"])
            print("\n%s. %s" % (ax["id"], ax["name"]))
        print("  %s %s — %s" % (h["id"], h["name"], h["bet"]))
        print("     killing question: " + wrap(h["killer"], "                       "))
        if h.get("note"):
            print("     " + wrap("↳ " + h["note"].replace("**", ""), "       "))
        probes += h.get("probe", [])

    print("\n-- coordinate check --")
    for mark, msg in check(picked, axes_present):
        print("  %s %s" % (mark, wrap(msg.replace("**", ""), "    ")))

    focus = [AXIS_LABEL[p] for p in AXIS_ORDER if p in probes]
    if focus:
        print("\n  axes research should push hardest: " + " - ".join(focus))

    print("\n  -- next --")
    print("  Those killing questions are candidates for `evidence_against` in your thesis.")
    print("  Do not paste them in: rewrite them in your own words (thesis.py new / show).")
    return 0


def main():
    p = argparse.ArgumentParser(prog="themes.py")
    sub = p.add_subparsers(dest="cmd")
    sub.add_parser("menu").set_defaults(fn=cmd_menu)
    s = sub.add_parser("show")
    s.add_argument("ids", nargs="+")
    s.set_defaults(fn=cmd_show)
    args = p.parse_args()
    if not getattr(args, "fn", None):
        args.fn = cmd_menu
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
