# Example — synthetic, end to end

`sample/` is a complete run of both modes on **invented** data. Every company, figure and source
in it is fictional (`example.com` links). It is here to show the shape of the output.

- `sample/runs/discover/2026-11-04-d1/landscape.html` — a discover run (robotics, Korea + Singapore)
- `sample/runs/evaluate/2026-11-04-e1/matrix.html` — three of those companies evaluated against
  `sample/theses/sample.json`, with two calls already recorded in `decider.json`

The folder is a self-contained data root. To run the scripts against it:

```bash
DEALGATE_ROOT=system/examples/sample python3 system/scripts/evaluate.py check 2026-11-04-e1
DEALGATE_ROOT=system/examples/sample python3 system/scripts/evaluate.py close 2026-11-04-e1
```

Safe to delete.
