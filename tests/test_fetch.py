# Tests for step 1: saving the source pages as text (Task 2).
import tempfile
import unittest
import urllib.error
from pathlib import Path

from tests._path import ROOT
from mclib import config, fetch

FIXTURES = ROOT / "tests" / "fixtures"
PAGE_OK = (FIXTURES / "page_ok.html").read_text(encoding="utf-8")
PAGE_EMPTY = (FIXTURES / "page_empty.html").read_text(encoding="utf-8")
PROFILE = config.load_profile(ROOT / "profiles" / "teas-ap.toml")

# A small made-up topic with one NCI page and one NHLBI page.
TOPIC = {
    "id": "test-topic",
    "sources": [
        {"id": "page-one", "title": "SEER: How a Pump Works", "url": "https://example.gov/one.html", "agency": "NCI"},
        {"id": "page-two", "title": "NHLBI: How a Pump Works", "url": "https://example.gov/two", "agency": "NHLBI"},
    ],
}


class TextTest(unittest.TestCase):
    def test_text_keeps_headings_and_paragraphs(self):
        text = fetch.html_to_text(PAGE_OK)
        self.assertIn("# How a Pump Works", text)
        self.assertIn("## Parts of the pump", text)
        self.assertIn("Valves stop the fluid from flowing backwards", text)
        self.assertIn("- The inlet lets fluid in.", text)

    def test_text_drops_nav_script_and_images(self):
        text = fetch.html_to_text(PAGE_OK)
        for unwanted in ["SCRIPT-TEXT", "HEADER-TEXT", "NAV-MENU-ITEM", "BREADCRUMB",
                         "IMAGE-ALT", "FIGURE-CAPTION", "FOOTER-TEXT", "<img",
                         "SIDE-MENU", "Language switcher", "LANGUAGE-SHOULD", "PAGE-LINKS",
                         "Suggested Citation", "CITATION-SHOULD", "BOOK-NAME", "SOCIAL-SETTING",
                         "IN THIS ARTICLE"]:
            self.assertNotIn(unwanted, text)

    def test_finds_last_updated(self):
        self.assertEqual(fetch.find_last_updated(fetch.html_to_text(PAGE_OK)), "June 25, 2025")

    def test_no_date_gives_none(self):
        self.assertIsNone(fetch.find_last_updated("A page with no date on it."))


class SaveTest(unittest.TestCase):
    def test_save_sources_writes_header_and_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "01-sources"
            paths = fetch.save_sources(TOPIC, PROFILE, out, fetcher=lambda url: PAGE_OK, today="2026-12-17")
            self.assertEqual(len(paths), 2)
            first = (out / "page-one.md").read_text(encoding="utf-8")
            self.assertTrue(first.startswith("---\ntitle: SEER: How a Pump Works\n"))
            self.assertIn("url: https://example.gov/one.html\n", first)
            self.assertIn("agency: NCI\n", first)
            self.assertIn("retrieved: 2026-12-17\n", first)
            self.assertIn("source_last_updated: June 25, 2025\n", first)
            self.assertIn("credit: " + PROFILE["credits"]["NCI"] + "\n", first)
            self.assertIn("Valves stop the fluid", first)

            index = (out / "SOURCES.md").read_text(encoding="utf-8")
            self.assertIn("## Sources", index)
            self.assertIn("- [SEER: How a Pump Works](https://example.gov/one.html), retrieved 2026-12-17", index)
            self.assertIn("Adapted from the National Cancer Institute", index)
            self.assertIn(PROFILE["credits"]["NHLBI"], index)
            self.assertIn(PROFILE["credits"]["ALL"], index)
            self.assertNotIn(PROFILE["credits"]["NIDDK"], index)  # no NIDDK page, so no NIDDK credit

    def test_near_empty_page_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "01-sources"
            with self.assertRaises(fetch.SourceError) as caught:
                fetch.save_sources(TOPIC, PROFILE, out, fetcher=lambda url: PAGE_EMPTY, today="2026-12-17")
            self.assertIn("https://example.gov/one.html", str(caught.exception))
            self.assertFalse(any(out.glob("*.md")) if out.exists() else False)

    def test_http_error_raises(self):
        def broken(url):
            raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(fetch.SourceError) as caught:
                fetch.save_sources(TOPIC, PROFILE, Path(tmp) / "01-sources", fetcher=broken, today="2026-12-17")
            self.assertIn("404", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
