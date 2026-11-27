#!/bin/bash
# dealgate — first real run. Double-click in Finder (or: bash trial.command).
# Checks the setup, prepares a trial thesis from the Seed + Series A presets, and opens the app.
cd "$(dirname "$0")" || exit 1

echo ""
echo "=== dealgate trial ==="
echo ""

# 1. Python
if ! command -v python3 >/dev/null 2>&1; then
  echo "python3 not found. Install Python 3.8+ (python.org or 'xcode-select --install') and run this again."
  read -r -p "Press Enter to close." _; exit 1
fi
echo "python:      $(python3 --version 2>&1)"

# 2. Claude Code — runs the research agents. Without it the app shows the command to paste instead.
if command -v claude >/dev/null 2>&1; then
  echo "Claude Code: found ($(command -v claude))"
else
  echo "Claude Code: NOT found — the app will still open; each run then shows a command"
  echo "             to paste into Claude Code yourself."
fi

# 3. Self-test (about 5 seconds). Runs with Claude Code hidden so nothing real is launched.
printf "self-test:   "
PY="$(command -v python3)"
if PATH=/usr/bin:/bin "$PY" system/tests/test_core.py >/tmp/dealgate-selftest.log 2>&1; then
  echo "$(grep -E '^Ran ' /tmp/dealgate-selftest.log) — OK"
else
  echo "FAILED — see /tmp/dealgate-selftest.log"
  tail -20 /tmp/dealgate-selftest.log
  read -r -p "Press Enter to close." _; exit 1
fi

# 4. A trial thesis: Seed + Series A checkpoints, your filters copied from the default thesis.
if [ -f theses/trial.json ]; then
  echo "thesis:      'trial' already exists — kept as it is"
else
  python3 system/scripts/thesis.py new trial --preset seed series-a --base default >/dev/null \
    && echo "thesis:      created 'trial' (Seed + Series A checkpoints, sides blank)"
fi

cat <<'EOF'

What to do in the app (it opens in your browser):
  1. Evaluate tab -> Thesis: trial
  2. Companies, one per line, with the round they are raising if you know it:
       <a company you already know well> | Series A
       <a company you have never looked at> | Seed
  3. Start evaluation. Leave the app open; a run takes a while (the log shows progress).
  4. Open the matrix: read the questions for the meeting, click cells, make a few calls.

Afterwards, note three things:
  - Did the cells fill, or are most of them "no evidence found"?
  - How long did it take, and was it worth that time?
  - Did the matrix or the questions change what you thought about either company?

Stop the app with Ctrl+C in this window.

EOF

python3 app.py "$@"
