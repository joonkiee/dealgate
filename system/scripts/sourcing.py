#!/usr/bin/env python3
"""sourcing.py — the sourcing playbook: where to look, in what order, and what an agent cannot reach.

Read-only over `sourcing/sources.json` and `sourcing/menu.json`. The round
itself (scope, companies, cuts, coverage) is a discover run — see discover.py.

Industry+geography say *what* to look for but not *where*. Hunting a technical
barrier while only reading the press means the bar is "did this get PR", so the
channel order is driven by the coordinate being hunted, and the press comes
last: it is the slowest channel, for cross-checking rather than discovery.

    sourcing.py menu                              # industries / geographies to pick from
    sourcing.py sources --edge B1 --geo KR US     # what to look for, where, in what order
    sourcing.py handoff --geo KR                  # the human-only source checklist
    sourcing.py routine                           # the weekly rhythm + red flags
"""
import argparse
import json
import os
import re
import sys

import core as S
import themes


def _menu_path():
    return os.path.join(S.SOURCING_DIR, "menu.json")


def _sources_path():
    return os.path.join(S.SOURCING_DIR, "sources.json")


def wrap(text, indent, width=86):
    """Soft-wrap at word boundaries so terminal output stays readable."""
    return themes.wrap(text, indent, width)


def load_menu():
    return S.read_json(_menu_path(), default={"industries": [], "geographies": []})


def cmd_menu(args):
    """The per-run picker. Industries are never pinned — chosen each run."""
    m = load_menu()
    print("[menu] -- industries (pick one or more) ---------------------")
    for i, name in enumerate(m.get("industries") or [], 1):
        print("  %2d. %s" % (i, name))
    print("  %2d. other -- free text (anything not on this menu)"
          % (len(m.get("industries") or []) + 1))
    print("\n[menu] -- geographies (pick one or more) -------------------")
    for i, name in enumerate(m.get("geographies") or [], 1):
        print("  %2d. %s" % (i, name))
    print("  %2d. other -- free text" % (len(m.get("geographies") or []) + 1))
    print("\n[menu] stage comes from the thesis's stage filter (thesis.py show).")
    runs = S.list_runs("discover")
    if runs:
        last = S.load_run(S.run_dir("discover", runs[0]))
        sc = last.get("scope") or {}
        print("[menu] last discover run (%s): %s / %s" % (
            runs[0], ", ".join(sc.get("industry") or []) or "—",
            ", ".join(sc.get("geography") or []) or "—"))
        print("       Reference only, not a default -- this run is chosen fresh.")
    return 0


# ---------------------------------------------------------- sourcing channels ----

def load_sources():
    return S.read_json(_sources_path())


# `menu.json` labels carry a parenthetical hint for the human reading the menu
# ("China (confirmed USD structures only)"). Those labels get handed straight
# back to --geo, so the resolver has to survive them -- it did not, and three of
# the fifteen menu entries failed.
GLOBAL_TOKENS = ("global", "region-agnostic", "any", "all", "worldwide")


def _bare(name):
    """Drop a parenthetical hint: 'China (USD only)' -> 'china'."""
    return re.sub(r"\s*\(.*?\)\s*", " ", name or "").strip().lower()


def resolve_region(data, token):
    """Match a region by code or name, case-insensitively.

    People type 'korea', 'KR', 'South Korea' and whatever the menu printed,
    interchangeably, and a sourcing round should not fail on capitalisation or
    on a parenthetical the menu added. A prefix match is allowed so 'southeast'
    finds Southeast Asia, but only when it is unambiguous.

    Returns the region dict, the string "global" for a region-agnostic request,
    or None when nothing matches.
    """
    raw = (token or "").strip().lower()
    t = _bare(token)
    if not raw:
        return None
    if t in GLOBAL_TOKENS or raw in GLOBAL_TOKENS:
        # Not a region and not an error: the always-on layers are the whole point.
        return "global"
    for r in data["regions"]:
        names = (r["id"].lower(), r["name"].lower(), _bare(r["name"]))
        if raw in names or t in names:
            return r
    for probe in (t, raw):
        hits = [r for r in data["regions"]
                if r["name"].lower().startswith(probe) or _bare(r["name"]).startswith(probe)]
        if len(hits) == 1:
            return hits[0]
        hits = [r for r in data["regions"]
                if probe in r["name"].lower() or probe in _bare(r["name"])]
        if len(hits) == 1:
            return hits[0]
    return None


def _pick_regions(data, geos, label, sep):
    """Regions for --geo, or None after printing an unknown one to stderr."""
    picked = []
    asked_global = False
    for g in geos or []:
        r = resolve_region(data, g)
        if r == "global":
            # Region-agnostic: the always-on layers ARE the answer. This has to be
            # distinguished from "no --geo at all", which means every region --
            # otherwise asking for global prints all fourteen.
            asked_global = True
            continue
        if r is None:
            print("[%s] unknown region: %r\n          available: %s"
                  % (label, g, sep.join("%s(%s)" % (x["name"], x["id"]) for x in data["regions"])),
                  file=sys.stderr)
            return None
        picked.append(r)
    if not picked and not asked_global:
        picked = data["regions"]   # no --geo: every region, file order, deliberately
    return picked


def cmd_sources(args):
    """The per-region sourcing playbook: layers L1-L4 and the screening order.

    The point: L4 is the earliest signal. L1 alone is always late -- use it only as a
    map of where to dig.
    """
    data = load_sources()
    layers = {l["id"]: l for l in data["layers"]}
    picked = _pick_regions(data, args.geo, "sources", " · ")
    if picked is None:
        return 1

    # the always-on layer stays on for every geography
    ao = data["always_on"]
    print("[always-on] region-agnostic -- keep these running (deep-tech origin)")
    print("       %s" % wrap(ao["_note"], "       "))
    for s in ao["sources"]:
        u = ("  %s" % s["url"]) if s.get("url") else ""
        print("   · %-28s %s%s" % (s["name"], s.get("use", ""), u))
    print()

    if args.edge:
        e2l = data.get("edge_to_layer", {})
        print("[coordinates] hunting: %s" % " / ".join(x.upper() for x in args.edge))
        for e in args.edge:
            hits = e2l.get(e.upper())
            if hits:
                print("   %s → %s" % (e.upper(), " · ".join(hits)))
        print("   (layers/source types strongest for these coordinates -- dig here first.)\n")

    for r in picked:
        print("=" * 74)
        print("%s %s" % (r["flag"], r["name"]))
        print("  role: %s" % wrap(r["role"], "        "))
        for c in r.get("character", []):
            print("   · %s" % wrap(c, "     "))
        if r.get("access_principle"):
            print("  PRECONDITION: %s" % wrap(r["access_principle"], "     "))

        print("\n  -- screening procedure (in this order) --")
        for i, step in enumerate(r.get("screening", []), 1):
            print("  %d. %s" % (i, wrap(step, "     ")))

        print("\n  -- sources --")
        for lid in ("L4", "L2", "L1", "L3"):   # earliest signal first
            items = r["sources"].get(lid) or []
            if not items:
                continue
            L = layers[lid]
            print("  [%s] %s — %s" % (lid, L["name"], L["timing"]))
            for s in items:
                line = "     %s %s" % (ACCESS_MARK.get(s.get("access", "agent"), " "), s["name"])
                if s.get("use"):
                    line += "\n         %s" % wrap(s["use"], "         ")
                if s.get("confidence"):
                    # An unverified source must say so where it is read. Burying
                    # this in `use` is the mistake `access` already taught us.
                    line += "\n         (?) %s" % wrap(s["confidence"], "             ")
                if s.get("url"):
                    line += "\n         %s" % s["url"]
                print(line)

        blocked = human_only(r)
        if blocked:
            print("\n  -- not reachable by an agent (%d) --" % len(blocked))
            for s in blocked:
                print("     %s %s%s" % (ACCESS_MARK[s["access"]], s["name"],
                                        "  [%s]" % s["checked"] if s.get("checked") else ""))
            print("     %s" % wrap(
                "A sweep that skips these is not a thin round, it is a round missing a "
                "layer. Run `sourcing.py handoff` at the end and hand the list to a person.",
                "     "))

        if r.get("key_signals"):
            print("\n  key signals: %s" % wrap(" / ".join(r["key_signals"]), "               "))
        for f in r.get("filters", []):
            print("  filter: %s" % wrap(f, "          "))
        for j in r.get("judgment", []):
            print("  [JUDGMENT] %s" % wrap(j, "             "))
        print()

    print("=" * 74)
    print("  -- rules --")
    print("  - L1 alone is always late. The edge is in L2 and L4 -- L1 is only a map.")
    print("  - Record found_via.layer (L1-L4) and found_via.detail (how you caught it) per company.")
    print("  - Cut only on an ENABLED hard filter or a mechanical reason, and log every cut.")
    print("  - Anything marked [JUDGMENT] is for a person. An agent does not settle it.")
    print("  - If a URL is dead, replace it on the spot and fix sourcing/sources.json.")
    return 0


# How reachable each source is. `partial` still needs a person for the part that
# matters, so the handoff list includes it.
ACCESS_MARK = {"agent": "-", "partial": "~", "human": "!"}
ACCESS_WORD = {"partial": "degraded", "human": "closed to agents"}


def human_only(region_or_ao):
    """Sources an agent cannot fully use, earliest layer first."""
    out = []
    src = region_or_ao.get("sources")
    if isinstance(src, list):                     # always_on shape
        groups = [("--", src)]
    else:
        groups = [(lid, src.get(lid) or []) for lid in ("L4", "L2", "L1", "L3")]
    for lid, items in groups:
        for s in items:
            if s.get("access", "agent") != "agent":
                d = dict(s)
                d["layer"] = lid
                out.append(d)
    return out


def cmd_handoff(args):
    """The human-only source checklist for a round.

    The sweep cannot reach every source. Two consecutive rounds in the original
    repo lost the same layers — accelerator batches, patent registries, revenue
    databases — because 'blocked' was buried in prose instead of being a field.
    This turns that into an explicit handoff rather than a silent gap.
    """
    data = load_sources()
    picked = _pick_regions(data, args.geo, "handoff", " / ")
    if picked is None:
        return 1

    lines = ["## Human-only sources — what the sweep could not reach", ""]
    lines.append("> An agent cannot use these, or can only use them degraded. "
                 "They are not optional extras: this is where the earliest signals sit.")
    lines.append("> `!` closed to agents  ·  `~` reachable but degraded")
    lines.append("")

    total = 0
    ao = human_only({"sources": data["always_on"]["sources"]})
    if ao:
        lines.append("### Always-on (region-agnostic)")
        lines.append("")
        for s in ao:
            total += 1
            lines.append("- [ ] `%s` **%s**%s — %s" % (
                ACCESS_MARK[s["access"]], s["name"],
                (" <%s>" % s["url"]) if s.get("url") else "",
                ACCESS_WORD[s["access"]]))
            if s.get("use"):
                lines.append("      %s" % s["use"])
            if s.get("confidence"):
                lines.append("      **(?) %s**" % s["confidence"])
        lines.append("")

    for r in picked:
        blocked = human_only(r)
        if not blocked:
            continue
        lines.append("### %s %s" % (r.get("flag", ""), r["name"]))
        lines.append("")
        for s in blocked:
            total += 1
            lines.append("- [ ] `%s` `%s` **%s**%s — %s%s" % (
                ACCESS_MARK[s["access"]], s["layer"], s["name"],
                (" <%s>" % s["url"]) if s.get("url") else "",
                ACCESS_WORD[s["access"]],
                (", last checked %s" % s["checked"]) if s.get("checked") else ""))
            if s.get("use"):
                lines.append("      %s" % s["use"])
            if s.get("confidence"):
                lines.append("      **(?) %s**" % s["confidence"])
        lines.append("")

    if total == 0:
        lines = ["## Human-only sources", "",
                 "_None for this scope — every source is agent-reachable._", ""]
    else:
        lines.append("**%d source%s need a person.** Access changes without warning: when you "
                     "check one, update its `access` and `checked` in `sourcing/sources.json`."
                     % (total, "" if total == 1 else "s"))
        lines.append("")

    body = "\n".join(lines)

    if args.append:
        path = args.append if os.path.isabs(args.append) \
            else os.path.join(S.PROJECT_ROOT, args.append)
        if not os.path.exists(path):
            print("[handoff] file not found: %s" % path, file=sys.stderr)
            return 1
        with open(path, "a", encoding="utf-8") as f:
            f.write("\n---\n\n" + body + "\n")
        print("[handoff] %d human-only source(s) appended to %s"
              % (total, os.path.relpath(path, S.PROJECT_ROOT)))
        return 0

    print(body)
    return 0


def cmd_routine(args):
    data = load_sources()
    w = data.get("weekly_routine", {})
    print("[routine] the weekly rhythm -- sourcing is a routine, not an event\n")
    for d in w.get("days", []):
        print("  %s  %-52s → %s" % (d["day"], d["task"], d["output"]))
    print("\n  %s" % wrap(w.get("_note", ""), "  "))
    print("\n[checklist] red flags to clear before promoting to a deep dive")
    for c in data.get("red_flags", []):
        print("  □ %s" % c)
    return 0


# ── lanes: the ways in, each swept by its own sourcer, blind to the others ──────────

def lane_defs(data=None):
    data = data or load_sources()
    return data.get("lanes") or {"order": [], "quick": [], "defs": {}}


def lanes_for_depth(depth, data=None):
    L = lane_defs(data)
    return list(L["quick"]) if depth == "quick" else list(L["order"])


def lane_sources(data, regions, lane):
    """[(region name, source)] in this lane for these regions, always-on first. Only the
    places to look and how to reach them: no regional character, no 'key signals' — those
    would tell the sourcer what to expect, which is exactly the frame lanes avoid."""
    out = [("Always-on", s) for s in data["always_on"]["sources"] if s.get("lane") == lane]
    for g in regions:
        r = resolve_region(data, g)
        if not isinstance(r, dict):
            continue
        for lid in ("L4", "L2", "L1", "L3"):
            for s in r["sources"].get(lid) or []:
                if s.get("lane") == lane:
                    out.append((r["name"], dict(s, layer=lid)))
    return out


def lane_brief(run, lane, data=None):
    """The brief one lane's sourcer gets. Plain text, deliberately free of expectations."""
    data = data or load_sources()
    L = lane_defs(data)
    d = L["defs"][lane]
    sc = run.get("scope") or {}
    regions = sc.get("geography") or []
    lines = ["# Lane: %s" % d["en"], "", d["finds"]["en"], "",
             "Scope: industries %s; regions %s." % (", ".join(sc.get("industry") or []) or "any",
                                                    ", ".join(regions) or "any")]
    if sc.get("problem"):
        lines.append("Problem the person wants solved (search from it, not from an industry label): %s"
                     % sc["problem"])
    if run.get("hunt"):
        lines.append("Hunt coordinates the person switched on for this run: %s" % " ".join(run["hunt"]))
    lines.append("")
    if lane == "offframe":
        lines.append("What these regions are usually said to be good at. This is the frame to step "
                     "OUTSIDE of: look for credible companies that do not fit it.")
        for g in regions:
            r = resolve_region(data, g)
            if isinstance(r, dict):
                lines.append("- %s: %s" % (r["name"], r.get("role", "")))
                for k in (r.get("key_signals") or [])[:4]:
                    lines.append("    usual signal: %s" % (k if isinstance(k, str) else json.dumps(k, ensure_ascii=False)))
        lines.append("")
        lines.append("Start from general search, local-language press and round databases read "
                     "against the grain (sectors and founder backgrounds the usual signals miss).")
        srcs = []
        for g in regions:
            r = resolve_region(data, g)
            if isinstance(r, dict):
                for lid in ("L1", "L3"):
                    srcs += [(r["name"], dict(s, layer=lid)) for s in r["sources"].get(lid) or []]
    else:
        srcs = lane_sources(data, regions, lane)
        lines.append("Places to look in this lane (earliest signal first is fine; any order):")
    for reg, s in srcs:
        lines.append("- [%s · %s · access %s] %s%s" % (reg, s.get("layer", "--"), s.get("access", "?"),
                                                     s["name"], ("  " + s["url"]) if s.get("url") else ""))
        if s.get("use"):
            lines.append("    " + s["use"])
        ar = s.get("agent_route") if isinstance(s.get("agent_route"), dict) else {}
        route = ar.get("en", "")
        key = s.get("key")
        # The key name only, never where its value lives: the agent calls apifetch.py, which reads it.
        need = ('  [needs the free %s key: python3 system/scripts/apifetch.py --key "%s" ...; '
                'exit 3 = not set, skip]' % (key, key)) if key else ""
        if s.get("access") != "agent" and route and not route.lower().startswith("none found"):
            lines.append("    AGENT ROUTE (try this before handing it to the person): " + route +
                         (("  " + ar["url"]) if ar.get("url") else "") + need)
        elif need:  # an API the agent can use directly, once the person has saved its key
            lines.append("   " + need)
    if not srcs:
        lines.append("- (no listed source for this lane in these regions: use general search in the "
                     "local language and record that in coverage)")
    return "\n".join(lines)


def cmd_lane(args):
    _, path = S.find_run(args.run)
    print(lane_brief(S.load_run(path), args.lane))
    return 0


def main():
    p = argparse.ArgumentParser(prog="sourcing.py")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("menu").set_defaults(fn=cmd_menu)
    sub.add_parser("routine").set_defaults(fn=cmd_routine)

    so = sub.add_parser("sources")
    so.add_argument("--geo", nargs="*", default=[], help="region name or code (KR SEA US ...). omit for all")
    so.add_argument("--edge", nargs="*", default=[],
                    help="hypothesis coordinates (B1 C5 ...) -- points at the layers strongest for them")
    so.set_defaults(fn=cmd_sources)

    la = sub.add_parser("lane", help="the brief for one lane of a discover run")
    la.add_argument("run"); la.add_argument("lane")
    la.set_defaults(fn=cmd_lane)

    ho = sub.add_parser("handoff",
                        help="the human-only source checklist for a scope")
    ho.add_argument("--geo", nargs="*", default=[],
                    help="region name or code. omit for all")
    ho.add_argument("--append", default=None, metavar="ROUND_FILE",
                    help="append the checklist to this round file instead of printing it")
    ho.set_defaults(fn=cmd_handoff)

    args = p.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
