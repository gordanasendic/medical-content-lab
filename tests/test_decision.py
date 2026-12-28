# Tests for reading the owner's filled-in sheet and recording her decision (Task 4).
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._path import ROOT
from mclib import config, decision, sheet

GOOD = ROOT / "tests" / "fixtures" / "package_good"
TOPIC = config.get_topic(config.load_topics(ROOT / "topics" / "teas-ap.toml"), "heart-blood-flow")
NUMBERS = list(range(1, 13))


def filled(decision_line="Decision: approve", reason="Reason: Accurate and clear.",
           notes="Notes for the writer: ", lines=None):
    # A filled-in sheet: section D with one line per question, then section E.
    if lines is None:
        lines = [f"Q{n}: ok" for n in NUMBERS]
    return ("# Approval sheet\n\n## B. Reviewer findings\n\n- Q1: the reviewer's own note, not hers\n\n"
            "## D. Your checklist\n\n" + "\n".join(lines) +
            "\n\n## E. Your decision\n\n" + "\n".join([decision_line, reason, notes]) + "\n")


class ParseTest(unittest.TestCase):
    def test_parse_complete_sheet(self):
        lines = [f"Q{n}: ok" for n in NUMBERS]
        lines[1] = "Q2: issue - option C is also defensible"
        result = decision.parse_filled_sheet(filled(lines=lines), NUMBERS)
        self.assertEqual(result["decision"], "approve")
        self.assertEqual(result["reason"], "Accurate and clear.")
        self.assertEqual(result["checklist"]["Q1"], {"status": "ok", "note": ""})
        self.assertEqual(result["checklist"]["Q2"], {"status": "issue", "note": "option C is also defensible"})
        self.assertEqual(len(result["checklist"]), 12)

    def test_parse_accepts_variants(self):
        lines = [f"Q{n}: ok" for n in NUMBERS]
        lines[2] = "q3: OK"
        lines[3] = "Q4: Issue – unclear stem"
        result = decision.parse_filled_sheet(filled(decision_line="Decision: Approved", lines=lines), NUMBERS)
        self.assertEqual(result["decision"], "approve")
        self.assertEqual(result["checklist"]["Q3"]["status"], "ok")
        self.assertEqual(result["checklist"]["Q4"], {"status": "issue", "note": "unclear stem"})

    def test_parse_lists_every_gap(self):
        lines = [f"Q{n}: ok" for n in NUMBERS if n != 5]
        with self.assertRaises(decision.DecisionError) as caught:
            decision.parse_filled_sheet(filled(reason="Reason: ", lines=lines), NUMBERS)
        problems = " | ".join(caught.exception.problems)
        self.assertIn("Q5", problems)
        self.assertIn("Reason", problems)

    def test_parse_rejects_unclear_lines(self):
        lines = [f"Q{n}: ok" for n in NUMBERS]
        lines[5] = "Q6: maybe"
        lines[6] = "Q7: issue"
        with self.assertRaises(decision.DecisionError) as caught:
            decision.parse_filled_sheet(filled(decision_line="Decision: perhaps", lines=lines), NUMBERS)
        problems = " | ".join(caught.exception.problems)
        for expected in ["Q6", "Q7", "Decision"]:
            self.assertIn(expected, problems)

    def test_revise_requires_notes(self):
        with self.assertRaises(decision.DecisionError) as caught:
            decision.parse_filled_sheet(filled(decision_line="Decision: revise"), NUMBERS)
        self.assertIn("Notes for the writer", " ".join(caught.exception.problems))
        result = decision.parse_filled_sheet(
            filled(decision_line="Decision: revise", notes="Notes for the writer: Simplify Q4."), NUMBERS)
        self.assertEqual(result["decision"], "revise")
        self.assertEqual(result["notes"], "Simplify Q4.")


class RecordTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.pkg = self.root / "packages" / "heart-blood-flow" / "v1"
        shutil.copytree(GOOD, self.pkg)

    def tearDown(self):
        self._tmp.cleanup()

    def fill_sheet(self, text):
        (self.pkg / "07-approval-sheet.md").write_text(text, encoding="utf-8")

    def test_content_hash_ignores_sheet_and_mac_files(self):
        before = decision.content_hash(self.pkg)
        self.fill_sheet(filled())
        (self.pkg / ".DS_Store").write_bytes(b"finder")
        self.assertEqual(decision.content_hash(self.pkg), before)
        (self.pkg / "03-lesson.md").write_text("changed", encoding="utf-8")
        self.assertNotEqual(decision.content_hash(self.pkg), before)

    def test_record_writes_json_and_log(self):
        self.fill_sheet(filled())
        result = decision.record(self.pkg, self.root, now="2026-12-28T10:00:00")
        saved = json.loads((self.pkg / "decision.json").read_text(encoding="utf-8"))
        self.assertEqual(saved, result)
        self.assertEqual(saved["topic"], "heart-blood-flow")
        self.assertEqual(saved["version"], "v1")
        self.assertEqual(saved["decision"], "approve")
        self.assertEqual(saved["content_sha256"], decision.content_hash(self.pkg))
        self.assertEqual(saved["recorded_at"], "2026-12-28T10:00:00")
        log = (self.root / "packages" / "decision-log.md").read_text(encoding="utf-8")
        self.assertIn("| 2026-12-28T10:00:00 | heart-blood-flow | v1 | approve | Accurate and clear. |", log)
        self.assertIn(saved["content_sha256"], log)

    def test_record_refuses_incomplete_sheet_and_writes_nothing(self):
        self.fill_sheet(filled(reason="Reason: "))
        with self.assertRaises(decision.DecisionError):
            decision.record(self.pkg, self.root)
        self.assertFalse((self.pkg / "decision.json").exists())
        self.assertFalse((self.root / "packages" / "decision-log.md").exists())

    def test_record_refuses_second_decision(self):
        self.fill_sheet(filled())
        decision.record(self.pkg, self.root)
        with self.assertRaises(decision.DecisionError) as caught:
            decision.record(self.pkg, self.root)
        self.assertIn("already", " ".join(caught.exception.problems))
        log = (self.root / "packages" / "decision-log.md").read_text(encoding="utf-8")
        self.assertEqual(log.count("| heart-blood-flow | v1 |"), 1)

    def test_finished_only_when_approved_and_unchanged(self):
        self.assertFalse(decision.is_finished(self.pkg))  # no decision yet
        self.fill_sheet(filled())
        decision.record(self.pkg, self.root)
        self.assertTrue(decision.is_finished(self.pkg))
        (self.pkg / "03-lesson.md").write_text("edited after approval", encoding="utf-8")
        self.assertFalse(decision.is_finished(self.pkg))

    def test_revise_is_not_finished(self):
        self.fill_sheet(filled(decision_line="Decision: revise", notes="Notes for the writer: Simplify Q4."))
        decision.record(self.pkg, self.root)
        self.assertFalse(decision.is_finished(self.pkg))


if __name__ == "__main__":
    unittest.main()
