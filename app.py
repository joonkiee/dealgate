#!/usr/bin/env python3
"""Start the local dealgate app:  python3 app.py  [--port 8765] [--no-browser] [--phone]

Everything stays on this machine. Runs are executed by your own Claude Code CLI
(`claude`), signed in with your Claude plan — no API key needed.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "system", "app"))
import server  # noqa: E402

if __name__ == "__main__":
    ap = argparse.ArgumentParser(prog="app.py")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--phone", action="store_true",
                    help="also open the app to your phone (Tailscale or the same Wi-Fi), with a private link")
    a = ap.parse_args()
    server.serve(a.port, not a.no_browser, phone=a.phone)
