# Tests for reading package files (Task 3).
import unittest

from tests._path import ROOT
from mclib import parse

GOOD = ROOT / "tests" / "fixtures" / "package_good"


class ParseTest(unittest.TestCase):
    def test_parse_objectives_and_plan(self):
        objectives, plan = parse.parse_objectives((GOOD / "02-objectives.md").read_text(encoding="utf-8"))
        self.assertEqual(len(objectives), 4)
        self.assertEqual(objectives[0], ("O1", "Name the four chambers of the heart and what each one does."))
        self.assertEqual(plan["O1"], ["Q1", "Q2", "Q3"])
        self.assertEqual(plan["O4"], ["Q10", "Q11", "Q12"])

    def test_parse_question_block(self):
        md = (
            "## Q7 (O3)\n"
            "Where does blood go when it leaves the right ventricle?\n"
            "A. Into the aorta\nB. Into the left atrium\nC. Into the pulmonary artery\nD. Into the vena cava\n"
            "Answer: C\n"
            "Why each option:\n"
            "- A: Wrong side.\n- B: That is where blood returns.\n- C: Correct.\n- D: That brings blood in.\n"
            "Also draws on: O1\n"
        )
        [q] = parse.parse_questions(md)
        self.assertEqual(q["number"], 7)
        self.assertEqual(q["objective"], "O3")
        self.assertEqual(q["stem"], "Where does blood go when it leaves the right ventricle?")
        self.assertEqual(list(q["options"]), ["A", "B", "C", "D"])
        self.assertEqual(q["options"]["C"], "Into the pulmonary artery")
        self.assertEqual(q["answer"], "C")
        self.assertEqual(q["explanations"]["D"], "That brings blood in.")

    def test_normalize_url_variants(self):
        want = "https://training.seer.cancer.gov/anatomy"
        self.assertEqual(parse.normalize_url("http://Training.seer.cancer.gov/anatomy/"), want)
        self.assertEqual(parse.normalize_url("https://training.seer.cancer.gov/anatomy#x"), want)
        self.assertNotEqual(parse.normalize_url("https://training.seer.cancer.gov/anatomy/skeletal/"), want)

    def test_find_links_ignores_image_syntax_as_link(self):
        md = "See [SEER: Kidneys](https://example.gov/k.html) and ![a kidney](kidney.png)."
        self.assertEqual(parse.find_links(md), [("SEER: Kidneys", "https://example.gov/k.html")])
        self.assertEqual(parse.find_images(md), ["kidney.png"])


if __name__ == "__main__":
    unittest.main()
