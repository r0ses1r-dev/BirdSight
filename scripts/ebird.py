#!/usr/bin/env python3
"""eBird API v2 command-line wrapper (stdlib only, Python 3.8+).

Thin wrapper over the 20 verified eBird API v2 endpoints. No third-party
dependencies: urllib + json + csv from the standard library.

Usage examples:
  export EBIRD_API_KEY=yourkey
  python ebird.py obs CN-11 --back 14 --sppLocale zh
  python ebird.py geo-recent --lat 39.9 --lng 116.4 --dist 10
  python ebird.py geo-recent-notable --lat 39.9 --lng 116.4
  python ebird.py geo-species --lat 39.9 --lng 116.4 --species plured1
  python ebird.py nearest --lat 39.9 --lng 116.4 --species plured1
  python ebird.py obs-species CN-11 plured1            # positional species
  python ebird.py obs-species CN-11 --species plured1  # flag species (v2 fix)
  python ebird.py lists CN-11
  python ebird.py lists-date CN-11 --y 2026 --m 7 --d 18
  python ebird.py top100 CN-11 --y 2026 --m 7 --d 18
  python ebird.py stats CN-11 --y 2026 --m 7 --d 18
  python ebird.py spplist CN-11
  python ebird.py hotspot-geo --lat 39.9 --lng 116.4
  python ebird.py hotspot-info L5589260
  python ebird.py hotspot-region CN-11 --fmt json
  python ebird.py region-info CN-11
  python ebird.py region-list subnational1 CN
  python ebird.py adjacent CN-11
  python ebird.py taxon --species plured1 --locale zh
  python ebird.py tax-versions

Flags accept both "--flag value" and "--flag=value" forms.

Client-side flags (not sent to the API):
  --key <key>       API key (overrides EBIRD_API_KEY env var)
  --timeout <secs>  per-request timeout in seconds (default 30)
  --retries <n>     retries on 429/5xx and network errors (default 3)

Key resolution order: --key > EBIRD_API_KEY env var. Exit code 0 on success,
1 on HTTP/network error (e.g. 401 bad key, 429 rate limit), 2 on usage error.
"""

import csv
import io
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://api.ebird.org/v2"

# Windows consoles may default to a non-UTF-8 codepage; force UTF-8 output
# so Chinese common names and CSV text survive regardless of locale.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except (AttributeError, OSError):
    pass

# command -> (path template, min positional args, extra names that may consume flags)
ENDPOINTS = {
    "obs":                 ("/data/obs/{regionCode}/recent", 1, []),
    "obs-notable":         ("/data/obs/{regionCode}/recent/notable", 1, []),
    # min_args is 1 (regionCode): speciesCode may come from --species flag.
    "obs-species":         ("/data/obs/{regionCode}/recent/{speciesCode}", 1, ["species"]),
    "geo-recent":          ("/data/obs/geo/recent", 0, []),
    "geo-recent-notable":  ("/data/obs/geo/recent/notable", 0, []),
    "geo-species":         ("/data/obs/geo/recent/{speciesCode}", 0, ["species"]),
    "nearest":             ("/data/nearest/geo/recent/{speciesCode}", 0, ["species"]),
    "lists":               ("/product/lists/{regionCode}", 1, []),
    "lists-date":          ("/product/lists/{regionCode}/{y}/{m}/{d}", 1, ["y", "m", "d"]),
    "top100":              ("/product/top100/{regionCode}/{y}/{m}/{d}", 1, ["y", "m", "d"]),
    "stats":               ("/product/stats/{regionCode}/{y}/{m}/{d}", 1, ["y", "m", "d"]),
    "spplist":             ("/product/spplist/{regionCode}", 1, []),
    "hotspot-geo":         ("/ref/hotspot/geo", 0, []),
    "hotspot-info":        ("/ref/hotspot/info/{locId}", 1, []),
    "hotspot-region":      ("/ref/hotspot/{regionCode}", 1, []),
    "region-info":         ("/ref/region/info/{regionCode}", 1, []),
    "region-list":         ("/ref/region/list/{regionType}/{parentRegionCode}", 2, []),
    "adjacent":            ("/ref/adjacent/{regionCode}", 1, []),
    "taxon":               ("/ref/taxonomy/ebird", 0, []),
    "tax-versions":        ("/ref/taxonomy/versions", 0, []),
}

def fail(msg, code=2):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(code)


def parse_kv(args):
    """Turn [--back,14,--fmt,json,...] into (query dict, positionals list).

    Supports both "--flag value" and "--flag=value" forms.
    """
    query, positionals = {}, []
    i = 0
    while i < len(args):
        a = args[i]
        if a.startswith("--"):
            body = a[2:]
            if not body:
                fail("malformed flag '--'")
            if "=" in body:
                k, v = body.split("=", 1)
                if not k:
                    fail(f"malformed flag '{a}'")
                query[k] = v
                i += 1
            else:
                if i + 1 >= len(args) or args[i + 1].startswith("--"):
                    fail(f"missing value for {a}")
                query[body] = args[i + 1]
                i += 2
        else:
            positionals.append(a)
            i += 1
    return query, positionals


def _retry_delay(exc, attempt):
    """Seconds to wait before retrying; honors the Retry-After header."""
    headers = getattr(exc, "headers", None)
    if headers:
        raw = headers.get("Retry-After")
        if raw:
            try:
                return max(0.0, float(raw))
            except (TypeError, ValueError):
                pass  # HTTP-date form: fall back to exponential backoff
    return 0.5 * (2 ** attempt)


def fetch(url, headers, timeout=30.0, max_retries=3):
    last_err = None
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8-sig")
                try:
                    return json.loads(raw)
                except ValueError:
                    return raw  # CSV body
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < max_retries:
                time.sleep(_retry_delay(e, attempt))
                last_err = e
                continue
            body = ""
            try:
                body = e.read().decode("utf-8", "replace").strip()[:500]
            except Exception:
                pass
            err = {"error": f"HTTP {e.code} {e.reason}"}
            if body:
                err["detail"] = body
            print(json.dumps(err, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        except urllib.error.URLError as e:
            last_err = e
            if attempt < max_retries:
                time.sleep(0.5 * (2 ** attempt))
                continue
    print(f"error: request failed after retries: {last_err}", file=sys.stderr)
    sys.exit(1)


def fetch_csv(url, headers, **kwargs):
    """Fetch and normalize CSV into a list of dicts."""
    raw = fetch(url, headers, **kwargs)
    if isinstance(raw, (dict, list)):
        return raw  # server returned JSON despite fmt=csv
    reader = csv.DictReader(io.StringIO(raw))
    return list(reader)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        fail("usage: python ebird.py <command> [args...] -- see header for the command list")
    command = argv[0]
    if command in ("-h", "--help", "help"):
        help_text = ["Available commands:"]
        for name, (path, need, extra) in ENDPOINTS.items():
            help_text.append(f"  {name:20s} {path}")
        print("\n".join(help_text))
        print("\nAll commands accept --key <key> and query flags (e.g. --back 14 --sppLocale zh).")
        print("Flags accept both '--flag value' and '--flag=value' forms.")
        sys.exit(0)

    if command not in ENDPOINTS:
        fail(f"unknown command '{command}'; use 'help' to list commands")

    path_tpl, min_args, extra_args = ENDPOINTS[command]
    query, positionals = parse_kv(argv[1:])

    # resolve API key and client-side options
    key = query.pop("key", None) or os.environ.get("EBIRD_API_KEY")
    if not key:
        fail("no API key: pass --key <key> or set EBIRD_API_KEY")
    try:
        timeout = float(query.pop("timeout", 30))
        max_retries = int(query.pop("retries", 3))
    except ValueError as e:
        fail(f"invalid client flag value: {e}")
    if timeout <= 0:
        fail("--timeout must be > 0")
    if max_retries < 0:
        fail("--retries must be >= 0")

    # fill path params from positionals, then from flags
    required = [seg for seg in path_tpl.split("/") if seg.startswith("{")]
    if len(positionals) < min_args:
        fail(f"'{command}' needs at least {min_args} positional arg(s): {path_tpl}")
    params, consumed = {}, set()
    for j, name in enumerate(required):
        pname = name.strip("{}")
        alias = "species" if pname == "speciesCode" else pname
        if j < len(positionals):
            params[pname] = positionals[j]
            consumed.add(alias)
        elif pname in query:
            params[pname] = query.pop(pname)
            consumed.add(alias)
        elif alias in query:
            params[pname] = query.pop(alias)
            consumed.add(alias)
        else:
            fail(f"missing path param {{{pname}}} for '{command}' (pass it positionally or via --{alias})")

    # extra_args are flags consumed as path params (e.g. --species, --y/--m/--d)
    for name in extra_args:
        if name not in query and name not in consumed:
            fail(f"missing required flag --{name} for '{command}'")

    path = path_tpl.format(**params)
    url = BASE + path
    if query:
        url += "?" + urllib.parse.urlencode(query)

    headers = {"X-eBirdApiToken": key, "Accept": "application/json"}
    is_hotspot = command.startswith("hotspot")
    if is_hotspot:
        data = fetch_csv(url, headers, timeout=timeout, max_retries=max_retries)
    else:
        data = fetch(url, headers, timeout=timeout, max_retries=max_retries)

    if isinstance(data, str):
        print(data)  # raw CSV
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
