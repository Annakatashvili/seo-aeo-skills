"""Tests for crawl.py and report.py. Run: python3 -m unittest discover tests"""
import functools
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "skills", "seo-aeo-audit", "scripts")
REFS = os.path.join(ROOT, "skills", "seo-aeo-audit", "references")
FIXTURE = os.path.join(ROOT, "tests", "fixtures", "site")
PORT = 8765
sys.path.insert(0, SCRIPTS)
os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"

import crawl  # noqa: E402
import report  # noqa: E402


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


class CrawlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = functools.partial(Quiet, directory=FIXTURE)
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.out = os.path.join(tempfile.mkdtemp(), "crawl.json")
        subprocess.run([sys.executable, os.path.join(SCRIPTS, "crawl.py"), f"http://127.0.0.1:{PORT}",
                        "--out", cls.out, "--workers", "2"], check=True, capture_output=True,
                       env={**os.environ})
        with open(cls.out) as f:
            cls.data = json.load(f)
        cls.s = cls.data["summary"]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def test_sitemap_found_via_robots(self):
        self.assertEqual(self.data["source"], "sitemap")
        self.assertEqual(self.s["pages_crawled"], 5)

    def test_robots_bots(self):
        r = self.data["robots_txt"]
        self.assertEqual(r["search_bots"]["PerplexityBot"], "blocked")
        self.assertEqual(r["search_bots"]["Googlebot"], "allowed")
        self.assertEqual(r["training_bots"]["GPTBot"], "blocked")

    def test_sitemap_problems(self):
        self.assertIn(f"http://127.0.0.1:{PORT}/missing.html", self.s["sitemap_entries_not_200"])
        self.assertEqual(self.s["sitemap_missing_lastmod"], 1)

    def test_soft_404(self):
        self.assertIn(f"http://127.0.0.1:{PORT}/thin.html", self.s["soft_404_hints"])

    def test_page_signals(self):
        self.assertEqual(self.s["duplicate_titles"], {"Rooms": 2})
        self.assertEqual(self.s["description_equals_title"], 1)
        self.assertEqual(self.s["canonical_with_query"], 1)
        self.assertEqual(len(self.s["h1_not_exactly_one"]), 2)
        self.assertEqual(self.s["images_bad_alt"], 1)

    def test_jsonld(self):
        self.assertIn("Hotel", self.s["jsonld_types_sitewide"])
        self.assertEqual(self.s["jsonld_parse_errors"], [f"http://127.0.0.1:{PORT}/"])

    def test_js_only_page(self):
        self.assertIn(f"http://127.0.0.1:{PORT}/ka/rooms.html", self.s["low_raw_html_text_under_50_words"])

    def test_hreflang(self):
        issues = " ".join(i["issue"] for i in self.s["hreflang_issues"])
        self.assertIn("does not link back", issues)
        self.assertIn("invalid hreflang code 'english'", issues)
        self.assertIn("x-default", issues)
        self.assertEqual(self.s["missing_html_lang"], 1)

    def test_main_content_excludes_boilerplate(self):
        home = next(p for p in self.data["pages"] if p["url"].endswith(f"{PORT}/"))
        self.assertLess(home["words_main"], home["words_total"])

    def test_llms_txt_reported(self):
        self.assertEqual(self.data["ai_files"]["/llms.txt"]["status"], 200)


class ReportTest(unittest.TestCase):
    def setUp(self):
        with open(os.path.join(REFS, "checks.json")) as f:
            self.catalog = json.load(f)
        with open(os.path.join(REFS, "findings.example.json")) as f:
            self.audit = json.load(f)

    def test_example_validates(self):
        self.assertEqual(report.validate(self.audit, self.catalog), [])

    def test_unconfirmed_not_scored_but_lowers_coverage(self):
        checks = [{"id": c["id"], "result": "pass", "note": "x"} for c in self.catalog["checks"]]
        s = report.score({"checks": checks}, self.catalog)
        self.assertEqual((s["overall"]["pct"], s["overall"]["coverage"]), (100, 100))
        checks[0]["result"] = "unconfirmed"
        s = report.score({"checks": checks}, self.catalog)
        self.assertEqual(s["overall"]["pct"], 100)
        self.assertLess(s["overall"]["coverage"], 100)

    def test_na_removed_from_both(self):
        checks = [{"id": c["id"], "result": "na" if c["theme"] == "G" else "pass", "note": "x"} for c in self.catalog["checks"]]
        s = report.score({"checks": checks}, self.catalog)
        self.assertEqual(s["themes"]["G"]["grade"], "n/a")
        self.assertEqual(s["overall"]["coverage"], 100)

    def test_grades(self):
        bands = self.catalog["grade_bands"]
        self.assertEqual(report.grade(95, bands), "A")
        self.assertEqual(report.grade(91, bands), "A−")
        self.assertEqual(report.grade(88, bands), "B+")
        self.assertEqual(report.grade(84, bands), "B")
        self.assertEqual(report.grade(59, bands), "F")

    def test_validation_catches_gaps(self):
        bad = dict(self.audit, findings=[])
        problems = report.validate(bad, self.catalog)
        self.assertTrue(any("no finding covers it" in p for p in problems))

    def test_experimental_not_in_scored_checks(self):
        ids = {c["id"] for c in self.catalog["checks"]}
        self.assertFalse(any(x["id"] in ids for x in self.catalog["experimental"]))

    def test_render(self):
        s = report.score(self.audit, self.catalog)
        page = report.render(self.audit, self.catalog, s)
        self.assertIn("<!DOCTYPE html>", page)
        self.assertNotIn("{{", page)
        self.assertIn("Site owner", page)


if __name__ == "__main__":
    unittest.main()
