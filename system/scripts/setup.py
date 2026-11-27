#!/usr/bin/env python3
"""setup.py — onboarding: make this repository the person's, not its author's.

Two things decide how everything behaves:

  config.json        who the decider is, which languages, which thesis is default
  theses/<name>.json the thesis both modes read (edited with thesis.py)

Both ship with someone else's answers. This script says plainly which parts are
still a shipped default, and records when a person rules on one — including
ruling to keep it. It never blocks anything: unconfigured is a legitimate
state, it just must not be a silent one.

    setup.py status
    setup.py decider --name "Jun" --role "Investor"
    setup.py language --conversation ko --artifacts ko --briefs en --ui ko
    setup.py default-thesis growth-ai
"""
import argparse
import os
import sys

import core
import thesis as T

CONCERNS = ("decider", "language")


def load_cfg():
    return core.read_json(core.CONFIG_PATH, default={})


def save_cfg(cfg):
    core.write_json(core.CONFIG_PATH, cfg)
    core.reset_cache()


def mark(cfg, which):
    prov = cfg.setdefault("_provenance", {})
    rv = set(prov.get("reviewed") or [])
    rv.update(which)
    prov["reviewed"] = [c for c in CONCERNS if c in rv]
    prov["last_reviewed_at"] = core.now_iso()


def pending(cfg):
    rv = set(((cfg.get("_provenance") or {}).get("reviewed")) or [])
    return [c for c in CONCERNS if c not in rv]


def cmd_status(args):
    cfg = load_cfg()
    c = core.load_config()
    d, lang = c["decider"], c["language"]
    print("[setup] config.json")
    print("  decider:        %s" % (("%s (%s)" % (d["name"], d["role"])) if d["name"]
                                    else "[no name] — addressed as '%s'" % d["role"]))
    print("  language:       conversation=%s  artifacts=%s  briefs=%s"
          % (lang["conversation"], lang["artifacts"], lang["briefs"]))
    print("  default thesis: %s" % c["default_thesis"])
    left = pending(cfg)
    print("  state:          %s" % ("ruled on" if not left else "shipped default: " + ", ".join(left)))

    print("\n[setup] theses")
    rc = 0 if not left else 1
    if os.path.isdir(core.THESES_DIR):
        for f in sorted(os.listdir(core.THESES_DIR)):
            if f.endswith(".json"):
                th = core.read_json(os.path.join(core.THESES_DIR, f))
                p = T.pending(th)
                print("  %-18s %s" % (th.get("name"), "ruled on" if not p else "pending: " + ", ".join(p)))
                rc = rc or (1 if p else 0)
    print("")
    if rc:
        print("[setup] some of this is still someone else's. Run /init (config) or /thesis.")
        print("        Keeping a value after looking at it counts as deciding it.")
    else:
        print("[setup] configured. Nothing inherited by accident.")
    return rc


def cmd_decider(args):
    cfg = load_cfg()
    d = cfg.setdefault("decider", {})
    if args.name is not None:
        d["name"] = args.name
    if args.role is not None:
        d["role"] = args.role
    mark(cfg, ["decider"])
    save_cfg(cfg)
    print("[setup] decider: %s (%s)" % (d.get("name") or "[no name]", d.get("role") or "-"))
    return 0


def cmd_language(args):
    cfg = load_cfg()
    lang = cfg.setdefault("language", {})
    for key in ("conversation", "artifacts", "briefs", "ui"):
        val = getattr(args, key)
        if val is not None:
            if key == "ui" and val not in core.UI_LANGS:
                sys.exit("[setup] --ui must be one of %s" % ", ".join(core.UI_LANGS))
            lang[key] = val
    mark(cfg, ["language"])
    save_cfg(cfg)
    print("[setup] language: conversation=%s artifacts=%s briefs=%s ui=%s"
          % (lang.get("conversation"), lang.get("artifacts"), lang.get("briefs"), lang.get("ui", "en")))
    print("        (source language is never set here — sources are read as published)")
    return 0


def cmd_keep(args):
    cfg = load_cfg()
    mark(cfg, list(CONCERNS))
    save_cfg(cfg)
    print("[setup] recorded: decider and language kept as they are, by choice.")
    return 0


def cmd_default_thesis(args):
    T.load(args.name)  # exits if missing
    cfg = load_cfg()
    cfg["default_thesis"] = args.name
    save_cfg(cfg)
    print("[setup] default thesis: %s" % args.name)
    return 0


def main():
    ap = argparse.ArgumentParser(prog="setup.py")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status").set_defaults(fn=cmd_status)
    p = sub.add_parser("decider"); p.add_argument("--name"); p.add_argument("--role")
    p.set_defaults(fn=cmd_decider)
    p = sub.add_parser("language")
    for k in ("conversation", "artifacts", "briefs", "ui"):
        p.add_argument("--" + k)
    p.set_defaults(fn=cmd_language)
    sub.add_parser("keep", help="record that the current decider/language were kept on purpose").set_defaults(fn=cmd_keep)
    p = sub.add_parser("default-thesis"); p.add_argument("name"); p.set_defaults(fn=cmd_default_thesis)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
