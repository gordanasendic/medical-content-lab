# Tests for the exam profile and the topic list (Task 1).
import copy
import unittest

from tests._path import ROOT
from mclib import config

PROFILE_PATH = ROOT / "profiles" / "teas-ap.toml"
TOPICS_PATH = ROOT / "topics" / "teas-ap.toml"


class RealFilesTest(unittest.TestCase):
    def test_real_profile_loads(self):
        # The exam profile holds the numbers the whole pipeline relies on.
        profile = config.load_profile(PROFILE_PATH)
        self.assertEqual(profile["objectives"]["default"], 4)
        self.assertEqual(profile["questions_per_objective"], 3)
        self.assertEqual(profile["options"], ["A", "B", "C", "D"])

    def test_real_topics_are_valid(self):
        # The real topic list must pass every rule.
        profile = config.load_profile(PROFILE_PATH)
        topics = config.load_topics(TOPICS_PATH)
        self.assertEqual(config.validate_topics(topics, profile), [])


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.profile = config.load_profile(PROFILE_PATH)
        self.topics = config.load_topics(TOPICS_PATH)

    def test_validate_reports_unknown_agency(self):
        broken = copy.deepcopy(self.topics)
        broken["topics"][0]["sources"][0]["agency"] = "WHO"
        errors = config.validate_topics(broken, self.profile)
        self.assertTrue(any("WHO" in e for e in errors), errors)

    def test_validate_reports_duplicate_ids(self):
        broken = copy.deepcopy(self.topics)
        broken["topics"][1]["id"] = broken["topics"][0]["id"]
        errors = config.validate_topics(broken, self.profile)
        self.assertTrue(any("duplicate" in e.lower() for e in errors), errors)

    def test_validate_rejects_openstax(self):
        broken = copy.deepcopy(self.topics)
        broken["topics"][0]["sources"][0]["url"] = "https://openstax.org/books/anatomy-and-physiology-2e/pages/19-1-heart-anatomy"
        errors = config.validate_topics(broken, self.profile)
        self.assertTrue(any("openstax" in e.lower() for e in errors), errors)

    def test_get_topic_unknown_id(self):
        with self.assertRaises(KeyError) as caught:
            config.get_topic(self.topics, "no-such-topic")
        self.assertIn("no-such-topic", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
