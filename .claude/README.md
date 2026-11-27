# .claude/ — generated

`commands/` and `agents/` here are **generated** from `prompts/` by
`system/scripts/sync_runtimes.py`. Edits are overwritten.

Edit `prompts/commands/<name>.md` or `prompts/agents/<name>.md`, then run:

```
python3 system/scripts/sync_runtimes.py
```

`settings.json` is **not** generated — it holds your own permission
choices, so it stays yours. But its allowlist names every pipeline
script, which means a NEW script silently drops off it and costs an
approval prompt on every run. (`setup.py` and `sync_runtimes.py` both
went missing that way.)

So the sync script **audits** it and prints the exact lines to paste:

```
python3 system/scripts/sync_runtimes.py --check
```

It never edits `settings.json` and never fails on it — leaving a script
out is a legitimate choice, it just should not be an invisible one.

## Some subcommands are left off the allowlist on purpose

`evaluate.py decide` (imports the person's calls), `thesis.py review` and
`thesis.py filter` (record the person ruling on their thesis), `setup.py`
writers and `followup.py record` (the person's look-back) are the person's
acts. They are allowlisted per read-only subcommand only, so each of those
asks every time. An agent should not perform any of them without a human
seeing the prompt.

**Do not “fix” this with a `script.py:*` wildcard.** If the prompts are
too frequent, add the specific read-only subcommand you want.
