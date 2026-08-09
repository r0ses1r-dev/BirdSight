#!/usr/bin/env python3
"""Offline documentation consistency checks for the BirdSight skill.

Verifies (no network, no API key):
  1. SKILL.md frontmatter (name/description) and referenced files exist
  2. scripts/ebird.py ENDPOINTS: 20 unique, well-formed path templates
  3. Every endpoint path appears in SKILL.md, references/endpoints.md and scripts/README.md
  4. Cross-check against the official API doc HTML (ebird_api_doc.html) when available
  5. README.md layout entries exist on disk
  6. No stale references to the old 'limits.md' filename
  7. china-regions.md sanity: CN-11 present, no bogus CN-7x/CN-9x codes
  8. All Python files compile

Run:  python tests/check_docs.py [path-to-ebird_api_doc.html]
Exit: 0 = all pass, 1 = at least one failure.
"""

import os
import py_compile
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ebird  # noqa: E402

FAILURES = []
SKIPS = []
CHECKS = []


def ok(msg):
    print(f"  PASS  {msg}")


def fail(msg):
    FAILURES.append(msg)
    print(f"  FAIL  {msg}")


def skip(msg):
    SKIPS.append(msg)
    print(f"  SKIP  {msg}")


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8") as f:
        return f.read()


def check(name):
    def deco(fn):
        CHECKS.append((name, fn))
        return fn
    return deco


@check("1. SKILL.md frontmatter & referenced files")
def _():
    text = read("SKILL.md")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.DOTALL)
    if not m:
        fail("SKILL.md missing YAML frontmatter block")
        return
    fm = m.group(1)
    for field in ("name:", "description:"):
        if field not in fm:
            fail(f"frontmatter missing '{field}'")
    name_m = re.search(r"^name:\s*(\S+)", fm, re.MULTILINE)
    if name_m:
        name = name_m.group(1)
        if re.fullmatch(r"[a-z0-9-]+", name):
            ok(f"frontmatter name '{name}' is lowercase-safe")
        else:
            fail(f"frontmatter name '{name}' must be lowercase letters/digits/hyphens")
    ok("frontmatter has name + description")
    for rel in re.findall(r"`((?:references|scripts|tests)/[^`]+)`", text):
        if os.path.exists(os.path.join(ROOT, rel)):
            ok(f"referenced file exists: {rel}")
        else:
            fail(f"SKILL.md references missing file: {rel}")


@check("2. scripts/ebird.py ENDPOINTS sanity")
def _():
    eps = ebird.ENDPOINTS
    if len(eps) == 20:
        ok("exactly 20 commands registered")
    else:
        fail(f"expected 20 commands, found {len(eps)}")
    seen = set()
    for name, (tpl, min_args, extra) in eps.items():
        if tpl in seen:
            fail(f"duplicate path template: {tpl}")
        seen.add(tpl)
        if not tpl.startswith("/"):
            fail(f"{name}: template must start with '/': {tpl}")
        if tpl.endswith(".json"):
            fail(f"{name}: deprecated .json suffix in {tpl}")
        n_params = len(re.findall(r"\{(\w+)\}", tpl))
        if min_args > n_params:
            fail(f"{name}: min_args {min_args} > path params {n_params}")
    ok(f"{len(seen)} unique, well-formed path templates")


@check("3. endpoint paths present in all docs")
def _():
    skill = read("SKILL.md")
    endpoints_md = read(os.path.join("references", "endpoints.md"))
    scripts_md = read(os.path.join("scripts", "README.md"))
    for name, (tpl, _, _) in sorted(ebird.ENDPOINTS.items()):
        for label, text in (("SKILL.md", skill),
                            ("references/endpoints.md", endpoints_md),
                            ("scripts/README.md", scripts_md)):
            if tpl in text:
                ok(f"{name}: {tpl} found in {label}")
            else:
                fail(f"{name}: {tpl} missing from {label}")


@check("4. cross-check vs official API doc HTML")
def _():
    candidates = [
        sys.argv[1] if len(sys.argv) > 1 else None,
        os.environ.get("EBIRD_API_DOC"),
        os.path.join(os.path.dirname(ROOT), "Ebird", "ebird_api_doc.html"),
        os.path.join(ROOT, "references", "ebird_api_doc.html"),
    ]
    html_path = next((p for p in candidates if p and os.path.exists(p)), None)
    if not html_path:
        skip("ebird_api_doc.html not found; pass path as argv[1] or set EBIRD_API_DOC")
        return
    with open(html_path, encoding="utf-8") as f:
        html = f.read()
    heads = re.findall(r'<div class="ep-head">(.*?)</div>', html, re.DOTALL)
    doc_paths = set()
    for h in heads:
        text = re.sub(r"<[^>]+>", "", h).strip()
        text = re.sub(r"^GET\s*", "", text)
        # The official doc HTML wraps "/{m}" and "/{d}" of lists-date in an
        # extra <span>, rendering "//{m}" — collapse duplicate slashes so we
        # compare semantic paths, and flag the typo separately below.
        normalized = re.sub(r"/{2,}", "/", text)
        if normalized != text:
            print(f"  NOTE  API doc HTML path typo (double slash): {text}")
        doc_paths.add(normalized)
    script_paths = {tpl for tpl, _, _ in ebird.ENDPOINTS.values()}
    if len(doc_paths) == 20:
        ok("API doc lists exactly 20 endpoints")
    else:
        fail(f"API doc yields {len(doc_paths)} endpoints, expected 20: {sorted(doc_paths)}")
    only_script = script_paths - doc_paths
    only_doc = doc_paths - script_paths
    if not only_script and not only_doc:
        ok("script ENDPOINTS == API doc endpoints (exact match)")
    for p in sorted(only_script):
        fail(f"in script but NOT in API doc: {p}")
    for p in sorted(only_doc):
        fail(f"in API doc but NOT in script: {p}")


@check("5. README.md layout entries exist")
def _():
    readme = read("README.md")
    for rel in ("SKILL.md", "references/endpoints.md", "references/china-regions.md",
                "references/limitations.md", "scripts/ebird.py", "scripts/README.md",
                "tests/test_ebird.py", "tests/check_docs.py",
                "AUDIT.md", "CHANGELOG.md", "LICENSE"):
        if not os.path.exists(os.path.join(ROOT, rel)):
            fail(f"expected file missing on disk: {rel}")
            continue
        # Accept either the full relative path or the basename (tree layout).
        if rel in readme or os.path.basename(rel) in readme:
            ok(f"{rel} exists and is mentioned in README")
        else:
            fail(f"{rel} exists but is not mentioned in README")


@check("6. no stale 'limits.md' references")
def _():
    for rel in ("SKILL.md", "README.md", os.path.join("references", "endpoints.md"),
                os.path.join("references", "china-regions.md"),
                os.path.join("references", "limitations.md"),
                os.path.join("scripts", "README.md")):
        text = read(rel)
        if "limits.md" in text:
            fail(f"stale 'limits.md' reference in {rel}")
        else:
            ok(f"{rel} clean")


@check("7. china-regions.md sanity")
def _():
    text = read(os.path.join("references", "china-regions.md"))
    for code in ("CN-11", "CN-31", "CN-44"):
        if code in text:
            ok(f"{code} present")
        else:
            fail(f"{code} missing")
    for bogus in ("CN-71", "CN-91", "CN-92"):
        if bogus in text:
            fail(f"bogus code {bogus} still present (eBird uses TW/HK/MO top-level codes)")
        else:
            ok(f"no bogus {bogus}")
    for top in ("TW", "HK", "MO"):
        if f"`{top}`" in text:
            ok(f"top-level code `{top}` documented")
        else:
            fail(f"top-level code `{top}` not documented")


@check("8. python files compile")
def _():
    for rel in (os.path.join("scripts", "ebird.py"),
                os.path.join("tests", "test_ebird.py"),
                os.path.join("tests", "check_docs.py")):
        path = os.path.join(ROOT, rel)
        try:
            py_compile.compile(path, doraise=True)
            ok(f"compiles: {rel}")
        except py_compile.PyCompileError as e:
            fail(f"compile error in {rel}: {e}")


def main():
    print(f"BirdSight offline doc checks — root: {ROOT}\n")
    for name, fn in CHECKS:
        print(f"[{name}]")
        fn()
        print()
    print("=" * 60)
    if FAILURES:
        print(f"RESULT: {len(FAILURES)} FAILURE(S), {len(SKIPS)} skip(s)")
        for f in FAILURES:
            print(f"  - {f}")
        sys.exit(1)
    print(f"RESULT: ALL CHECKS PASSED ({len(SKIPS)} skip(s))")
    sys.exit(0)


if __name__ == "__main__":
    main()
