# Tests for building the approval sheet (Task 4).
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._path import ROOT
from mclib import checks, config, sheet

GOOD = ROOT / "tests" / "fixtures" / "package_good"
REVIEW = ROOT / "tests" / "fixtures" / "review_sample.md"
PROFILE = config.load_profile(ROOT / "profiles" / "teas-ap.toml")
TOPIC = config.get_topic(config.load_topics(ROOT / "topics" / "teas-ap.toml"), "heart-blood-flow")


class SheetTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self._tmp.name) / "packages" / "heart-blood-flow" / "v1"
        shutil.copytree(GOOD, self.pkg)
        shutil.copy(REVIEW, self.pkg / "06-review.md")
        results = checks.run_checks(self.pkg, PROFILE, TOPIC)
        results[0] = {"id": "parts-present", "passed": False, "detail": "lesson has no \"## Why it matters\" heading"}
        checks.write_report(results, self.pkg)

    def tearDown(self):
        self._tmp.cleanup()

    def test_sheet_has_all_sections(self):
        md = sheet.build_sheet(self.pkg, TOPIC)
        self.assertIn("PACKAGE: Blood flow through the heart / cardiac cycle · version 1", md)
        for heading in ["## A. Automatic checks", "## B. Reviewer findings", "## C. Not checked by the AI",
                        "## D. Your checklist", "## E. Your decision"]:
            self.assertIn(heading, md)
        a = md[md.index("## A."):md.index("## B.")]
        self.assertLess(a.index("parts-present"), a.index("objective-count"))  # failed first
        self.assertIn("Q12 option D explanation says \"Blood enters the atria during much of the cycle\"", md)  # word for word
        self.assertIn("The two atria are thin-walled chambers that receive blood from the veins.", md)
        c = md[md.index("## C."):md.index("## D.")]
        self.assertIn("- The diagram brief.", c)
        d = md[md.index("## D."):md.index("## E.")]
        for n in range(1, 13):
            self.assertIn(f"\nQ{n}: \n", d)
        e = md[md.index("## E."):]
        self.assertIn("\nDecision: \n", e)
        self.assertIn("\nReason: \n", e)
        self.assertIn("\nNotes for the writer: \n", e)

    def test_sheet_says_when_review_is_missing(self):
        (self.pkg / "06-review.md").unlink()
        md = sheet.build_sheet(self.pkg, TOPIC)
        self.assertIn("No review found", md)

    def test_sheet_refuses_to_overwrite(self):
        path = sheet.write_sheet(self.pkg, TOPIC)
        path.write_text(path.read_text(encoding="utf-8") + "Q1: ok\n", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            sheet.write_sheet(self.pkg, TOPIC)
        self.assertTrue(path.read_text(encoding="utf-8").endswith("Q1: ok\n"))  # her work is untouched


if __name__ == "__main__":
    unittest.main()
