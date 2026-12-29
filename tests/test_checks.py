# Tests for step 5, the automatic checks (Task 3).
# Each test copies the good sample package, breaks one thing, and expects only that check to fail.
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._path import ROOT
from mclib import checks, config

GOOD = ROOT / "tests" / "fixtures" / "package_good"
PROFILE = config.load_profile(ROOT / "profiles" / "teas-ap.toml")
TOPIC = config.get_topic(config.load_topics(ROOT / "topics" / "teas-ap.toml"), "heart-blood-flow")
ALL_IDS = ["parts-present", "objective-count", "objective-verbs", "question-plan", "question-format",
           "questions-per-objective", "source-links", "sources-block", "no-images",
           "no-verified-claims", "no-calls-to-action", "explanations-substantive", "lesson-length"]


class GoodPackageTest(unittest.TestCase):
    def test_good_package_passes_all(self):
        results = checks.run_checks(GOOD, PROFILE, TOPIC)
        self.assertEqual([r["id"] for r in results], ALL_IDS)
        failed = [r for r in results if not r["passed"]]
        self.assertEqual(failed, [])

    def test_write_report_lists_failures_first(self):
        results = [{"id": "parts-present", "passed": True, "detail": ""},
                   {"id": "no-images", "passed": False, "detail": "image found: x.png"}]
        with tempfile.TemporaryDirectory() as tmp:
            checks.write_report(results, Path(tmp))
            report = (Path(tmp) / "05-checks.md").read_text(encoding="utf-8")
            self.assertIn("1 of 2 checks passed", report)
            self.assertLess(report.index("no-images"), report.index("parts-present"))
            saved = json.loads((Path(tmp) / "05-checks.json").read_text(encoding="utf-8"))
            self.assertEqual(saved, results)


class BrokenPackageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.pkg = Path(self._tmp.name) / "v1"
        shutil.copytree(GOOD, self.pkg)

    def tearDown(self):
        self._tmp.cleanup()

    def edit(self, name, old, new):
        # Replace one piece of text in one package file (it must be there exactly once).
        path = self.pkg / name
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, f"{old!r} should appear once in {name}")
        path.write_text(text.replace(old, new), encoding="utf-8")

    def assert_only_failure(self, check_id, detail_contains):
        results = checks.run_checks(self.pkg, PROFILE, TOPIC)
        failed = {r["id"]: r["detail"] for r in results if not r["passed"]}
        self.assertEqual(list(failed), [check_id], failed)
        self.assertIn(detail_contains, failed[check_id])

    def test_three_objectives(self):
        self.edit("02-objectives.md", "- O4: Relate the two heart sounds to the closing of the valves.\n", "")
        self.edit("02-objectives.md", "- O4: Q10, Q11, Q12\n", "")
        for n in (10, 11, 12):
            self.edit("04-questions.md", f"## Q{n} (O4)", f"## Q{n} (O3)")
        self.edit("02-objectives.md", "- O3: Q7, Q8, Q9", "- O3: Q7, Q8, Q9, Q10, Q11, Q12")
        results = {r["id"]: r for r in checks.run_checks(self.pkg, PROFILE, TOPIC)}
        self.assertFalse(results["objective-count"]["passed"])
        self.assertIn("3 objectives", results["objective-count"]["detail"])

    def test_objective_starting_understand(self):
        self.edit("02-objectives.md", "- O1: Name the four", "- O1: Understand the four")
        self.assert_only_failure("objective-verbs", "Understand")

    def test_question_with_three_options(self):
        self.edit("04-questions.md", "D. Right ventricle\nAnswer: B", "Answer: B")
        self.assert_only_failure("question-format", "Q1")

    def test_question_with_two_answers(self):
        self.edit("04-questions.md", "D. Left ventricle\nAnswer: D\n", "D. Left ventricle\nAnswer: D\nAnswer: C\n")
        self.assert_only_failure("question-format", "Q2")

    def test_question_with_no_answer(self):
        self.edit("04-questions.md", "D. Left ventricle\nAnswer: D\n", "D. Left ventricle\n")
        self.assert_only_failure("question-format", "Q2")

    def test_missing_explanation_for_c(self):
        self.edit("04-questions.md", "- C: The left ventricle receives blood from the left atrium and pumps it out to the body; it does not receive blood from the veins.\n", "")
        self.assert_only_failure("question-format", "Q1")

    def test_objective_with_two_questions(self):
        self.edit("04-questions.md", "## Q3 (O1)", "## Q3 (O2)")
        self.edit("02-objectives.md", "- O1: Q1, Q2, Q3\n- O2: Q4, Q5, Q6", "- O1: Q1, Q2\n- O2: Q3, Q4, Q5, Q6")
        self.assert_only_failure("questions-per-objective", "O1")

    def test_question_tag_disagrees_with_plan(self):
        self.edit("04-questions.md", "## Q3 (O1)", "## Q3 (O2)")
        results = {r["id"]: r for r in checks.run_checks(self.pkg, PROFILE, TOPIC)}
        self.assertFalse(results["question-plan"]["passed"])
        self.assertIn("Q3", results["question-plan"]["detail"])

    def test_link_to_page_not_saved(self):
        self.edit("03-lesson.md", "it out [SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html).",
                  "it out [SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/invented.html).")
        self.assert_only_failure("source-links", "invented.html")

    def test_link_variant_still_matches(self):
        self.edit("03-lesson.md", "it out [SEER: Structure of the Heart](https://training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html).",
                  "it out [SEER: Structure of the Heart](http://Training.seer.cancer.gov/anatomy/cardiovascular/heart/structure.html#valves).")
        results = checks.run_checks(self.pkg, PROFILE, TOPIC)
        self.assertEqual([r["id"] for r in results if not r["passed"]], [])

    def test_link_text_not_matching_title(self):
        self.edit("03-lesson.md", "it out [SEER: Structure of the Heart]", "it out [SEER: Heart Anatomy]")
        self.assert_only_failure("source-links", "SEER: Heart Anatomy")

    def test_nci_credit_missing(self):
        self.edit("03-lesson.md", "Source: National Cancer Institute (NCI), SEER Training Modules. Adapted from the National Cancer Institute.\n", "")
        self.assert_only_failure("sources-block", "Adapted from the National Cancer Institute")

    def test_image_in_lesson(self):
        self.edit("03-lesson.md", "## Diagram brief\n", "## Diagram brief\n\n![heart](heart.png)\n")
        self.assert_only_failure("no-images", "heart.png")

    def test_verified_in_lesson(self):
        self.edit("03-lesson.md", "## Why it matters\n\n", "## Why it matters\n\nThis lesson has been verified.\n")
        self.assert_only_failure("no-verified-claims", "verified")

    def test_call_to_action_in_lesson(self):
        self.edit("03-lesson.md", "## Why it matters\n\n", "## Why it matters\n\nWatch a video about what the kidneys do.\n")
        self.assert_only_failure("no-calls-to-action", "watch a video")

    def test_explanation_too_short(self):
        self.edit("04-questions.md", "- B: Correct. The superior and inferior venae cavae bring oxygen-poor blood from the body into the right atrium.",
                  "- B: Correct, right atrium.")
        self.assert_only_failure("explanations-substantive", "Q1 option B")

    def test_same_explanation_pattern_repeated(self):
        # Three explanations that only swap in the option's name, with no real reason given.
        self.edit("04-questions.md", "- A: The mitral (bicuspid) valve is on the left side, between the left atrium and the left ventricle.",
                  "- A: Incorrect. Mitral valve is simply not the right answer to this question.")
        self.edit("04-questions.md", "- B: The mitral valve lies between the left atrium and the left ventricle, not between the left ventricle and the aorta.",
                  "- B: Incorrect. Mitral valve is simply not the right answer to this question.")
        self.edit("04-questions.md", "- A: The tricuspid valve lies between the right atrium and the right ventricle, on the right side of the heart, not the left.",
                  "- A: Incorrect. Tricuspid valve is simply not the right answer to this question.")
        self.assert_only_failure("explanations-substantive", "same wording")

    def test_identical_explanations_in_one_question(self):
        self.edit("04-questions.md", "- B: The pulmonary veins bring blood from the lungs into the left atrium; they carry blood toward the heart.",
                  "- B: The venae cavae bring blood from the body into the right atrium; they carry blood toward the heart.")
        self.assert_only_failure("explanations-substantive", "Q9")

    def test_paragraph_with_three_sentences(self):
        self.edit("03-lesson.md", "Knowing the path of blood explains why the left ventricle has the thickest wall.",
                  "Knowing the path of blood explains why the left ventricle has the thickest wall. It pumps to the body. The right ventricle pumps to the lungs.")
        self.assert_only_failure("lesson-length", "3 sentences")

    def test_sentence_over_twenty_words(self):
        self.edit("03-lesson.md", "Knowing the path of blood explains why the left ventricle has the thickest wall.",
                  "Knowing the whole path of blood through all four chambers and both circuits explains why the left ventricle has the thickest and strongest wall.")
        self.assert_only_failure("lesson-length", "24 words")

    def test_source_tags_do_not_count_as_words(self):
        # The fixture's first paragraph has a long link; only the words the student reads count.
        results = {r["id"]: r for r in checks.run_checks(self.pkg, PROFILE, TOPIC)}
        self.assertTrue(results["lesson-length"]["passed"], results["lesson-length"]["detail"])

    def test_diagram_brief_is_not_measured(self):
        self.edit("03-lesson.md", "A front view of the heart with the four chambers labelled, arrows showing blood flow, and the four valves marked.",
                  "A front view of the heart with the four chambers labelled, arrows showing the direction of blood flow through every chamber and vessel, and the four valves marked clearly. Second sentence. Third sentence.")
        results = {r["id"]: r for r in checks.run_checks(self.pkg, PROFILE, TOPIC)}
        self.assertTrue(results["lesson-length"]["passed"], results["lesson-length"]["detail"])

    def test_missing_why_it_matters(self):
        self.edit("03-lesson.md", "## Why it matters\n", "")
        self.assert_only_failure("parts-present", "Why it matters")

    def test_missing_questions_file(self):
        (self.pkg / "04-questions.md").unlink()
        results = {r["id"]: r for r in checks.run_checks(self.pkg, PROFILE, TOPIC)}
        self.assertFalse(results["parts-present"]["passed"])
        self.assertIn("04-questions.md", results["parts-present"]["detail"])


if __name__ == "__main__":
    unittest.main()
