import unittest

from eval.experiment08_manifest import TEST_CATEGORIES, validate
from eval.experiment08_pipeline import inspect_manifest
from eval.experiment08_scenarios import scenarios


class ScenarioTests(unittest.TestCase):
    def test_categories(self):
        data = scenarios()
        self.assertEqual({q["category"] for q in data["questions"]}, set(TEST_CATEGORIES))
        self.assertEqual(len(data["questions"]), 7)
        self.assertEqual(validate(data["documents"], data["questions"]), [])

    def test_evidence(self):
        for q in scenarios()["questions"]:
            if q["category"] in ("multi_evidence", "cross_document"):
                self.assertEqual(len(q["acceptable_gold_evidence_sets"][0]), 2)
            if not q["answerable"]:
                self.assertEqual(q["acceptable_gold_evidence_sets"], [])
            self.assertEqual(q["split"], "development")

    def test_pipeline(self):
        report = inspect_manifest(scenarios())
        self.assertTrue(report["structural_valid"])
        self.assertFalse(report["benchmark_approved"])
