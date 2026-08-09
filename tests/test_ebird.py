#!/usr/bin/env python3
"""Offline unit tests for scripts/ebird.py.

No network, no API key required: urllib.request.urlopen is mocked.
Run:  python tests/test_ebird.py   (stdlib unittest, Python 3.8+)
"""

import contextlib
import io
import json
import os
import sys
import unittest
import urllib.error
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import ebird  # noqa: E402

TEST_KEY = "offline-test-key"


class FakeResp:
    """Minimal stand-in for an http.client.HTTPResponse."""

    def __init__(self, body, status=200):
        self._body = body.encode("utf-8") if isinstance(body, str) else body
        self.status = status

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code, body=b"", headers=None):
    hdrs = headers or {}
    return urllib.error.HTTPError(
        url="https://api.ebird.org/v2/x", code=code, msg=f"status {code}",
        hdrs=hdrs, fp=io.BytesIO(body.encode("utf-8") if isinstance(body, str) else body),
    )


class Result:
    def __init__(self, code, out, err, requests, sleeps):
        self.code, self.out, self.err = code, out, err
        self.requests, self.sleeps = requests, sleeps

    @property
    def url(self):
        return self.requests[-1].full_url if self.requests else None


def run_cli(argv, responses=None, env_key=TEST_KEY):
    """Run ebird.main() with mocked network; capture exit code/stdout/stderr."""
    responses = list(responses if responses is not None else [FakeResp("[]")])
    requests, sleeps = [], []

    def fake_urlopen(req, timeout=None):
        requests.append(req)
        fake_urlopen.timeouts.append(timeout)
        item = responses.pop(0) if responses else FakeResp("[]")
        if isinstance(item, Exception):
            raise item
        return item

    fake_urlopen.timeouts = []
    env = {"EBIRD_API_KEY": env_key} if env_key else {}
    out, err = io.StringIO(), io.StringIO()
    code = 0
    with mock.patch.dict(os.environ, env, clear=True), \
         mock.patch.object(ebird.urllib.request, "urlopen", fake_urlopen), \
         mock.patch.object(ebird.time, "sleep", lambda s: sleeps.append(s)), \
         contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            ebird.main(argv)
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 0
    res = Result(code, out.getvalue(), err.getvalue(), requests, sleeps)
    res.timeouts = fake_urlopen.timeouts
    return res


class TestHelpAndUsage(unittest.TestCase):
    def test_help_lists_all_20_commands(self):
        r = run_cli(["help"])
        self.assertEqual(r.code, 0)
        for name in ebird.ENDPOINTS:
            self.assertIn(name, r.out)
        self.assertEqual(len(ebird.ENDPOINTS), 20)

    def test_no_args_exit_2(self):
        r = run_cli([])
        self.assertEqual(r.code, 2)

    def test_unknown_command_exit_2(self):
        r = run_cli(["no-such-command"])
        self.assertEqual(r.code, 2)
        self.assertIn("unknown command", r.err)

    def test_no_key_exit_2(self):
        r = run_cli(["obs", "CN-11"], env_key=None)
        self.assertEqual(r.code, 2)
        self.assertIn("no API key", r.err)

    def test_missing_positional_exit_2(self):
        r = run_cli(["obs"])
        self.assertEqual(r.code, 2)
        self.assertIn("positional", r.err)

    def test_missing_species_exit_2(self):
        r = run_cli(["geo-species", "--lat", "39.9", "--lng", "116.4"])
        self.assertEqual(r.code, 2)
        self.assertIn("speciesCode", r.err)

    def test_missing_flag_value_exit_2(self):
        r = run_cli(["obs", "CN-11", "--back"])
        self.assertEqual(r.code, 2)
        self.assertIn("missing value", r.err)


class TestUrlConstruction(unittest.TestCase):
    """Every command must build the exact path from the endpoint template."""

    CASES = {
        "obs":                (["obs", "CN-11"], "/data/obs/CN-11/recent"),
        "obs-notable":        (["obs-notable", "CN-11"], "/data/obs/CN-11/recent/notable"),
        "obs-species-pos":    (["obs-species", "CN-11", "plured1"], "/data/obs/CN-11/recent/plured1"),
        "geo-recent":         (["geo-recent", "--lat", "39.9", "--lng", "116.4"], "/data/obs/geo/recent"),
        "geo-recent-notable": (["geo-recent-notable", "--lat", "39.9", "--lng", "116.4"], "/data/obs/geo/recent/notable"),
        "geo-species":        (["geo-species", "--lat", "39.9", "--lng", "116.4", "--species", "plured1"], "/data/obs/geo/recent/plured1"),
        "nearest":            (["nearest", "--lat", "39.9", "--lng", "116.4", "--species", "plured1"], "/data/nearest/geo/recent/plured1"),
        "lists":              (["lists", "CN-11"], "/product/lists/CN-11"),
        "lists-date":         (["lists-date", "CN-11", "--y", "2026", "--m", "7", "--d", "18"], "/product/lists/CN-11/2026/7/18"),
        "top100":             (["top100", "CN-11", "--y", "2026", "--m", "7", "--d", "18"], "/product/top100/CN-11/2026/7/18"),
        "stats":              (["stats", "CN-11", "--y", "2026", "--m", "7", "--d", "18"], "/product/stats/CN-11/2026/7/18"),
        "spplist":            (["spplist", "CN-11"], "/product/spplist/CN-11"),
        "hotspot-geo":        (["hotspot-geo", "--lat", "39.9", "--lng", "116.4"], "/ref/hotspot/geo"),
        "hotspot-info":       (["hotspot-info", "L5589260"], "/ref/hotspot/info/L5589260"),
        "hotspot-region":     (["hotspot-region", "CN-11"], "/ref/hotspot/CN-11"),
        "region-info":        (["region-info", "CN-11"], "/ref/region/info/CN-11"),
        "region-list":        (["region-list", "subnational1", "CN"], "/ref/region/list/subnational1/CN"),
        "adjacent":           (["adjacent", "CN-11"], "/ref/adjacent/CN-11"),
        "taxon":              (["taxon", "--species", "plured1"], "/ref/taxonomy/ebird"),
        "tax-versions":       (["tax-versions"], "/ref/taxonomy/versions"),
    }

    def test_all_commands_build_expected_paths(self):
        self.assertEqual(len(self.CASES), 20)  # one case per documented command
        for label, (argv, expected_path) in self.CASES.items():
            with self.subTest(command=label):
                r = run_cli(argv)
                self.assertEqual(r.code, 0, r.err)
                self.assertTrue(r.url.startswith(ebird.BASE + expected_path),
                                f"{label}: {r.url}")

    def test_obs_species_with_species_flag(self):
        """v1 bug: --species flag was blocked by the min_args=2 check."""
        r = run_cli(["obs-species", "CN-11", "--species", "plured1"])
        self.assertEqual(r.code, 0, r.err)
        self.assertIn("/data/obs/CN-11/recent/plured1", r.url)

    def test_flag_equals_form(self):
        r = run_cli(["obs", "CN-11", "--back=14", "--sppLocale=zh"])
        self.assertEqual(r.code, 0, r.err)
        self.assertIn("back=14", r.url)
        self.assertIn("sppLocale=zh", r.url)

    def test_query_params_forwarded(self):
        r = run_cli(["obs", "CN-11", "--back", "7", "--maxResults", "5"])
        self.assertIn("back=7", r.url)
        self.assertIn("maxResults=5", r.url)

    def test_key_flag_not_forwarded_as_query(self):
        r = run_cli(["obs", "CN-11", "--key", "abc123"], env_key=None)
        self.assertEqual(r.code, 0, r.err)
        self.assertNotIn("key=", r.url)
        self.assertEqual(r.requests[-1].headers.get("X-ebirdapitoken"), "abc123")

    def test_auth_header_uses_env_key(self):
        r = run_cli(["obs", "CN-11"])
        self.assertEqual(r.requests[-1].headers.get("X-ebirdapitoken"), TEST_KEY)

    def test_client_flags_not_forwarded(self):
        r = run_cli(["obs", "CN-11", "--timeout", "5", "--retries", "0"])
        self.assertNotIn("timeout=", r.url)
        self.assertNotIn("retries=", r.url)
        self.assertEqual(r.timeouts[-1], 5.0)


class TestCsvHandling(unittest.TestCase):
    CSV = ("locId,countryCode,subnational1Code,subnational2Code,lat,lng,name,"
           "latestObsDt,numSpeciesAllTime\n"
           "L11383271,CN,CN-11,,39.8828,116.2912,Wanfeng Park,2025-05-24 09:24,43\n"
           "L64113692,CN,CN-11,,39.8798,116.3682,Wanshou Park,,\n")

    def test_hotspot_csv_parsed_to_json_rows(self):
        r = run_cli(["hotspot-region", "CN-11"], responses=[FakeResp(self.CSV)])
        self.assertEqual(r.code, 0, r.err)
        rows = json.loads(r.out)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["locId"], "L11383271")
        self.assertEqual(rows[1]["name"], "Wanshou Park")

    def test_hotspot_csv_with_utf8_bom(self):
        r = run_cli(["hotspot-region", "CN-11"],
                    responses=[FakeResp("﻿" + self.CSV)])
        self.assertEqual(r.code, 0, r.err)
        rows = json.loads(r.out)
        self.assertEqual(rows[0]["locId"], "L11383271")

    def test_hotspot_json_fmt_passthrough(self):
        body = json.dumps([{"locId": "L1", "name": "x"}])
        r = run_cli(["hotspot-region", "CN-11", "--fmt", "json"], responses=[FakeResp(body)])
        self.assertEqual(r.code, 0, r.err)
        self.assertEqual(json.loads(r.out)[0]["locId"], "L1")


class TestRetryAndErrors(unittest.TestCase):
    def test_retry_on_429_then_success(self):
        r = run_cli(["obs", "CN-11"],
                    responses=[http_error(429), FakeResp("[]")])
        self.assertEqual(r.code, 0, r.err)
        self.assertEqual(len(r.requests), 2)
        self.assertEqual(r.sleeps, [0.5])

    def test_retry_after_header_honored(self):
        r = run_cli(["obs", "CN-11"],
                    responses=[http_error(429, headers={"Retry-After": "7"}), FakeResp("[]")])
        self.assertEqual(r.code, 0, r.err)
        self.assertEqual(r.sleeps, [7.0])

    def test_backoff_sequence_on_5xx(self):
        r = run_cli(["obs", "CN-11"], responses=[
            http_error(500), http_error(502), http_error(503), FakeResp("[]")])
        self.assertEqual(r.code, 0, r.err)
        self.assertEqual(r.sleeps, [0.5, 1.0, 2.0])

    def test_retries_exhausted_exit_1(self):
        r = run_cli(["obs", "CN-11"], responses=[http_error(429)] * 10)
        self.assertEqual(r.code, 1)
        self.assertEqual(len(r.requests), 4)  # 1 + 3 retries

    def test_retries_flag_zero_disables_retry(self):
        r = run_cli(["obs", "CN-11", "--retries", "0"], responses=[http_error(429)])
        self.assertEqual(r.code, 1)
        self.assertEqual(len(r.requests), 1)

    def test_http_error_includes_body_and_exit_1(self):
        r = run_cli(["obs", "CN-11"], responses=[http_error(401, body="bad api key")])
        self.assertEqual(r.code, 1)
        payload = json.loads(r.err)
        self.assertIn("HTTP 401", payload["error"])
        self.assertEqual(payload["detail"], "bad api key")

    def test_network_error_retried_then_exit_1(self):
        err = urllib.error.URLError("connection refused")
        r = run_cli(["obs", "CN-11"], responses=[err] * 10)
        self.assertEqual(r.code, 1)
        self.assertEqual(len(r.requests), 4)
        self.assertIn("request failed after retries", r.err)


if __name__ == "__main__":
    unittest.main(verbosity=2)
