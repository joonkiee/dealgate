---
name: "source-command-ingest"
description: "Inventory optional private material (deck, data room extract) for an evaluate run — and flag what cannot be read."
---

# source-command-ingest

Use this skill when the user asks to run the migrated source command `ingest`.

## Command Template

Optional. The default is public sources only; an empty `input/` is normal, and **you never ask
for a data room.**

```
python3 system/scripts/ingest.py $ARGUMENTS
```

It writes `<run>/input/INVENTORY.md`: each file, its likely probe (market / product / team /
deal), and — the part that matters — which files have no extractable text. Tell the person in
`language.conversation` how many files were found and which cannot be read.

Rules the screeners follow for this material:
- Cite it as `input:<file>` and grade it `self-reported` — it is the company talking about itself.
- Cross-check it against the public record; where they differ, record a conflict.
- Never draw a claim from a file that could not be read. Record a gap: *could not read*.
