#!/usr/bin/env python3
"""Fetch an official API that needs a free key, without the key ever appearing in a prompt or log.

The person pastes free API keys in the app (Settings -> Free API keys); the app passes them to
headless runs as environment variables (DEALGATE_KEY_<NAME>). An agent cannot read those, and
WebFetch cannot send them, so this script does the one thing needed: put the key into the request,
fetch, and print the response with the key masked.

    python3 system/scripts/apifetch.py --key "OpenDART" \
        "https://opendart.fss.or.kr/api/list.json?crtfc_key={key}&corp_name=..."
    python3 system/scripts/apifetch.py --key "Companies House" --auth basic \
        "https://api.company-information.service.gov.uk/search/companies?q=..."
    python3 system/scripts/apifetch.py --list        # which keys are available to this run

Exit 3 when the key is not set: skip that source and say so in coverage; never ask for the key.
Read-only: GET only, https only (redirects too, and only on the same host), response capped.
"""
import argparse
import base64
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

LIMIT = 200_000
ENV_PREFIX = "DEALGATE_KEY_"


def env_name(name):
    """The environment variable a key name travels in (the app and the lane briefs use this too)."""
    return ENV_PREFIX + re.sub(r"[^A-Z0-9]", "_", name.upper())


def key_ok(key):
    """A key is one printable ASCII token. Spaces or control characters would end up in a header
    or a URL, where http.client rejects them with an error message that quotes the value."""
    return bool(key) and len(key) <= 300 and all(32 < ord(c) < 127 for c in key)


class SameHostRedirects(urllib.request.HTTPRedirectHandler):
    """Follow a redirect only to https on the same host. urllib would otherwise carry the
    Authorization header (and any key the server echoed into the Location) to whatever the
    redirect names, including plain http or another site."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        old, new = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if new.scheme != "https" or (new.hostname or "") != (old.hostname or "") or new.port != old.port:
            raise urllib.error.HTTPError(req.full_url, code, "redirect to %s://%s refused (https on the "
                                         "same host only)" % (new.scheme, new.hostname or ""), headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _masker(key):
    forms = {key, urllib.parse.quote(key, safe=""), urllib.parse.quote_plus(key),
             base64.b64encode((key + ":").encode()).decode()}
    forms = sorted((f for f in forms if f), key=len, reverse=True)

    def mask(s):
        for f in forms:
            s = s.replace(f, "***")
        return s
    return mask


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", nargs="?")
    ap.add_argument("--key", help="key name as written in sources.json (`key` field)")
    ap.add_argument("--auth", choices=["query", "basic", "bearer", "header"], default="query",
                    help="query: {key} in the URL (default); basic: key as the basic-auth user; "
                         "bearer: Authorization: Bearer; header: --header-name: key")
    ap.add_argument("--header-name", default="", help="header to carry the key with --auth header")
    ap.add_argument("--list", action="store_true", help="list the key names set for this run")
    a = ap.parse_args(argv)
    if a.list:
        names = sorted(k[len(ENV_PREFIX):] for k in os.environ if k.startswith(ENV_PREFIX))
        print("\n".join(names) if names else "(no keys set)")
        return 0
    if not a.url or not a.key:
        ap.error("give a URL and --key")
    parts = urllib.parse.urlsplit(a.url)
    if parts.scheme != "https" or not parts.hostname:
        sys.exit("[apifetch] https URLs only")
    if a.auth == "query" and "{key}" not in a.url:
        ap.error("--auth query needs {key} in the URL (or choose --auth basic|bearer|header)")
    if a.auth == "header" and not re.match(r"^[A-Za-z0-9-]+$", a.header_name or ""):
        ap.error("--auth header needs --header-name (letters, digits and -)")
    key = os.environ.get(env_name(a.key), "").strip()
    if not key:
        print("[apifetch] no %r key set for this run. Skip this source and note it in coverage "
              "(the person can add a free key in Settings)." % a.key)
        return 3
    if not key_ok(key):
        print("[apifetch] the %r key saved in Settings is not a single printable token. Skip this "
              "source and note it in coverage (the person can re-enter the key)." % a.key)
        return 3
    url = a.url.replace("{key}", urllib.parse.quote(key, safe=""))
    req = urllib.request.Request(url, headers={"User-Agent": "dealgate/1.0 (research)"})
    if a.auth == "basic":
        req.add_header("Authorization", "Basic " + base64.b64encode((key + ":").encode()).decode())
    elif a.auth == "bearer":
        req.add_header("Authorization", "Bearer " + key)
    elif a.auth == "header":
        req.add_header(a.header_name, key)
    mask = _masker(key)
    opener = urllib.request.build_opener(SameHostRedirects)
    try:
        with opener.open(req, timeout=60) as r:
            body = r.read(LIMIT + 1)
            status = r.status
    except urllib.error.HTTPError as e:
        print("[apifetch] HTTP %s from %s: %s" % (e.code, a.url, mask(str(e.reason))))
        try:
            print(mask(e.read(4000).decode("utf-8", "replace")))
        except Exception:  # no body (a refused redirect) or the connection dropped
            pass
        return 1
    except Exception as e:  # network, TLS, timeout
        print("[apifetch] failed: %s" % mask(str(e)))
        return 1
    text = body[:LIMIT].decode("utf-8", "replace")
    print("[apifetch] HTTP %s, %d bytes%s" % (status, len(body[:LIMIT]), " (cut)" if len(body) > LIMIT else ""))
    print(mask(text))
    return 0


if __name__ == "__main__":
    sys.exit(main())
