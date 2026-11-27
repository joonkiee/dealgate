#!/usr/bin/env python3
"""sync_runtimes.py — generate per-runtime agent/command files from prompts/.

`prompts/` is the single source of truth:

    prompts/RULES.md          -> CLAUDE.md, AGENTS.md
    prompts/commands/<n>.md   -> .claude/commands/<n>.md
                                 .agents/skills/source-command-<n>/SKILL.md
    prompts/agents/<n>.md     -> .claude/agents/<n>.md
                                 .codex/agents/<n>.toml

Nothing under .claude/, .codex/ or .agents/ should be edited by hand — it is
overwritten. Edit prompts/ and re-run this script.

    python3 system/scripts/sync_runtimes.py            # write
    python3 system/scripts/sync_runtimes.py --check     # verify, exit 1 if stale

It also AUDITS `.claude/settings.json` -- the one file under .claude/ it does not
generate, because the permission allowlist is the user's own. The allowlist names
every pipeline script, so a new script silently drops off it; the audit reports
what is missing and never changes the exit code.

Why a generator: the same prompt body previously lived in three places and had
already drifted (.agents/skills carried 10 of 15 commands, and AGENTS.md was a
one-line-different copy of CLAUDE.md). One source, derived outputs.
"""
import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

HOOK_CONFIG = {
    "claude": "`.claude/settings.json`",
    "codex": "`.codex/hooks.json`",
}


def rel(*parts):
    return os.path.join(ROOT, *parts)


def read(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def split_front(text, path):
    """Return (frontmatter dict preserving order, body)."""
    if not text.startswith("---"):
        sys.exit("[sync] %s: missing frontmatter" % path)
    end = text.find("\n---", 3)
    if end < 0:
        sys.exit("[sync] %s: unterminated frontmatter" % path)
    raw = text[3:end].strip("\n")
    body = text[end + 4:].lstrip("\n")
    fm = []
    for line in raw.splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if ":" not in line:
            sys.exit("[sync] %s: bad frontmatter line: %r" % (path, line))
        k, v = line.split(":", 1)
        fm.append((k.strip(), v.strip()))
    return fm, body


def get(fm, key, default=None):
    for k, v in fm:
        if k == key:
            return v
    return default


def toml_escape(s):
    # instructions = """...""" — only a literal triple-quote would break out.
    return s.replace('"""', '\\"\\"\\"')


# ── targets ───────────────────────────────────────────────────────────────────

def build_rules():
    src = read(rel("prompts", "RULES.md"))
    out = {}
    for runtime, fname in (("claude", "CLAUDE.md"), ("codex", "AGENTS.md")):
        t = src.replace("{{HOOK_CONFIG}}", HOOK_CONFIG[runtime])
        # The first heading names the file the runtime actually loads.
        t = re.sub(r"^# [^\n]*", "# %s — %s" % (fname, FIRST_HEADING_TAIL), t, count=1)
        out[fname] = t
    return out


FIRST_HEADING_TAIL = ""  # filled in main() from the source heading


def redepth(body, levels):
    """Re-point `../../` links for a target that sits at a different depth.

    A command prompt's relative links are authored for `.claude/commands/<n>.md`,
    two levels below the repo root. A generic-agent skill lands three levels down
    (`.agents/skills/<n>/SKILL.md`), so the same link would miss. Only `../../`
    at the start of a link target is rewritten — nothing else in the body.
    """
    if levels <= 2:
        return body
    return re.sub(r"\]\((\.\./){2}(?!\.)", "](" + "../" * levels, body)


def build_commands():
    out = {}
    d = rel("prompts", "commands")
    for name in sorted(os.listdir(d)):
        if not name.endswith(".md"):
            continue
        stem = name[:-3]
        fm, body = split_front(read(os.path.join(d, name)), name)
        desc = get(fm, "description", "")
        hint = get(fm, "argument-hint")

        # 1) Claude Code slash command — frontmatter as authored
        lines = ["---", "description: %s" % desc]
        if hint:
            lines.append("argument-hint: %s" % hint)
        lines += ["---", "", body.rstrip(), ""]
        out[os.path.join(".claude", "commands", name)] = "\n".join(lines)

        # 2) Generic agent skill — wrapper header, quoted frontmatter
        skill = (
            '---\nname: "source-command-%s"\ndescription: "%s"\n---\n\n'
            "# source-command-%s\n\n"
            "Use this skill when the user asks to run the migrated source command `%s`.\n\n"
            "## Command Template\n\n%s\n"
        ) % (stem, desc.replace('"', '\\"'), stem, stem,
             redepth(body.rstrip(), 3))
        out[os.path.join(".agents", "skills", "source-command-%s" % stem, "SKILL.md")] = skill
    return out


def build_agents():
    out = {}
    d = rel("prompts", "agents")
    for name in sorted(os.listdir(d)):
        if not name.endswith(".md"):
            continue
        stem = name[:-3]
        fm, body = split_front(read(os.path.join(d, name)), name)
        desc = get(fm, "description", "")
        tools = get(fm, "tools", "")

        # 1) Claude Code subagent
        md = "---\nname: %s\ndescription: %s\ntools: %s\n---\n\n%s\n" % (
            stem, desc, tools, body.rstrip())
        out[os.path.join(".claude", "agents", name)] = md

        # 2) Codex agent
        toml = '# GENERATED from prompts/agents/%s — do not edit.\nname = "%s"\ndescription = "%s"\ninstructions = """\n%s"""\n' % (
            name, stem, desc.replace('"', '\\"'), toml_escape(body.rstrip() + "\n"))
        out[os.path.join(".codex", "agents", "%s.toml" % stem)] = toml
    return out


READMES = {
    os.path.join(".claude", "README.md"): (
        "# .claude/ — generated\n\n"
        "`commands/` and `agents/` here are **generated** from `prompts/` by\n"
        "`system/scripts/sync_runtimes.py`. Edits are overwritten.\n\n"
        "Edit `prompts/commands/<name>.md` or `prompts/agents/<name>.md`, then run:\n\n"
        "```\npython3 system/scripts/sync_runtimes.py\n```\n\n"
        "`settings.json` is **not** generated — it holds your own permission\n"
        "choices, so it stays yours. But its allowlist names every pipeline\n"
        "script, which means a NEW script silently drops off it and costs an\n"
        "approval prompt on every run. (`setup.py` and `sync_runtimes.py` both\n"
        "went missing that way.)\n\n"
        "So the sync script **audits** it and prints the exact lines to paste:\n\n"
        "```\npython3 system/scripts/sync_runtimes.py --check\n```\n\n"
        "It never edits `settings.json` and never fails on it — leaving a script\n"
        "out is a legitimate choice, it just should not be an invisible one.\n\n"
        "## Some subcommands are left off the allowlist on purpose\n\n"
        "`evaluate.py decide` (imports the person's calls), `thesis.py review` and\n"
        "`thesis.py filter` (record the person ruling on their thesis), `setup.py`\n"
        "writers and `followup.py record` (the person's look-back) are the person's\n"
        "acts. They are allowlisted per read-only subcommand only, so each of those\n"
        "asks every time. An agent should not perform any of them without a human\n"
        "seeing the prompt.\n\n"
        "**Do not \u201cfix\u201d this with a `script.py:*` wildcard.** If the prompts are\n"
        "too frequent, add the specific read-only subcommand you want.\n"
    ),
    os.path.join(".codex", "README.md"): (
        "# .codex/ — generated\n\n"
        "`agents/*.toml` are **generated** from `prompts/agents/` by\n"
        "`system/scripts/sync_runtimes.py`. Edits are overwritten.\n\n"
        "`hooks.json` is **not** generated — it is hand-maintained.\n"
    ),
    os.path.join(".agents", "README.md"): (
        "# .agents/ — generated\n\n"
        "`skills/` are **generated** from `prompts/commands/` by\n"
        "`system/scripts/sync_runtimes.py`. Edits are overwritten.\n"
    ),
}


# ── permissions audit (read-only) ─────────────────────────────────────────────
#
# `.claude/settings.json` is the one file under .claude/ that is NOT generated:
# it is the user's, holding their own permission choices. But its allowlist
# enumerates every pipeline script BY NAME, so adding a script silently leaves
# it off -- which is exactly how `setup.py` and `sync_runtimes.py` came to be
# missing from it.
#
# This script cannot fix that for you (the file is yours, and "I chose not to
# allowlist that" is a legitimate state). What it can do is refuse to let the
# drift stay invisible: it reports what is missing and the exact line to paste.
# Never changes the exit code.

SETTINGS = os.path.join(".claude", "settings.json")
PERM_TEMPLATE = '"Bash(python3 system/scripts/%s:*)"'
# A library, not a command -- nothing ever runs it directly.
NOT_A_COMMAND = ("core.py", "schema.py", "guard_hook.py")  # guard_hook runs from the hook config


def runnable_scripts():
    """Scripts a person or an agent actually invokes, i.e. those with a main."""
    d = rel("system", "scripts")
    out = []
    for name in sorted(os.listdir(d)):
        if not name.endswith(".py") or name in NOT_A_COMMAND:
            continue
        body = read(os.path.join(d, name))
        if "__main__" in body:
            out.append(name)
    return out


def audit_permissions():
    """(missing, orphaned) against .claude/settings.json. Read-only."""
    full = rel(SETTINGS)
    if not os.path.exists(full):
        return None, None
    try:
        data = json.loads(read(full))
    except ValueError:
        return None, None
    allow = ((data.get("permissions") or {}).get("allow")) or []
    text = "\n".join(a for a in allow if isinstance(a, str))

    missing = [s for s in runnable_scripts() if ("system/scripts/" + s) not in text]
    present = re.findall(r"system/scripts/([A-Za-z0-9_]+\.py)", text)
    have = set(os.listdir(rel("system", "scripts")))
    orphaned = sorted(set(s for s in present if s not in have))
    return missing, orphaned


def report_permissions():
    missing, orphaned = audit_permissions()
    if missing is None:
        print("[perms] %s missing or unreadable — skipped." % SETTINGS)
        return
    if not missing and not orphaned:
        print("[perms] %s allowlist covers all %d runnable scripts."
              % (SETTINGS, len(runnable_scripts())))
        return
    print("")
    print("[perms] %s is hand-maintained and has drifted." % SETTINGS)
    if missing:
        print("        Not in the allowlist (each one costs an approval prompt per run):")
        for s in missing:
            print("          " + PERM_TEMPLATE % s + ",")
        print("        Paste those into permissions.allow. Leaving them out is fine too —")
        print("        this is a report, not a requirement, and the file is yours.")
    if orphaned:
        print("        Allowlisted but no longer exists:")
        for s in orphaned:
            print("          system/scripts/%s" % s)


def main():
    global FIRST_HEADING_TAIL
    ap = argparse.ArgumentParser(prog="sync_runtimes.py")
    ap.add_argument("--check", action="store_true",
                    help="verify generated files match prompts/; exit 1 if stale")
    args = ap.parse_args()

    src = read(rel("prompts", "RULES.md"))
    m = re.match(r"^# [^—\n]*—\s*(.*)", src)
    FIRST_HEADING_TAIL = m.group(1).strip() if m else "rules for working in this repo"

    files = {}
    files.update(build_rules())
    files.update(build_commands())
    files.update(build_agents())
    files.update(READMES)

    stale, written = [], 0
    # Generated trees are owned by this script: anything there that prompts/ no
    # longer produces is stale (a deleted command must not linger as a slash command).
    owned = [(os.path.join(".claude", "commands"), ".md"), (os.path.join(".claude", "agents"), ".md"),
             (os.path.join(".codex", "agents"), ".toml"), (os.path.join(".agents", "skills"), "SKILL.md")]
    orphans = []
    for d, suffix in owned:
        full_d = rel(d)
        if not os.path.isdir(full_d):
            continue
        for dirpath, _, names in os.walk(full_d):
            for n in names:
                rp = os.path.relpath(os.path.join(dirpath, n), ROOT)
                if n.endswith(suffix) and rp not in files:
                    orphans.append(rp)
    for rp in sorted(orphans):
        if args.check:
            stale.append(rp + "  (orphan)")
        else:
            os.remove(rel(rp))
            parent = os.path.dirname(rel(rp))
            if parent.startswith(rel(".agents", "skills")) and not os.listdir(parent):
                os.rmdir(parent)
            written += 1
    for path, content in sorted(files.items()):
        full = rel(path)
        old = read(full) if os.path.exists(full) else None
        if old == content:
            continue
        if args.check:
            stale.append(path)
        else:
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(content)
            written += 1

    if args.check:
        if stale:
            print("[sync] stale (%d) — run: python3 system/scripts/sync_runtimes.py" % len(stale))
            for p in stale:
                print("        " + p)
            return 1
        print("[sync] up to date (%d generated files)" % len(files))
        report_permissions()
        return 0

    print("[sync] %d/%d files written" % (written, len(files)))
    report_permissions()
    return 0


if __name__ == "__main__":
    sys.exit(main())
