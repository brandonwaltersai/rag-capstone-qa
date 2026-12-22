import unittest
from eval.experiment11_qualification import preflight
from eval.experiment08_generate import generate


class QualificationTests(unittest.TestCase):
    def test_smoke_not_qualified(self):
        result = preflight(generate())
        self.assertFalse(result["eligible_for_review"])
        self.assertFalse(result["benchmark_approved"])
        self.assertIn("benchmark counts do not match contract", result["errors"])

    def test_malformed(self):
        for payload in (None, [], {}, {"documents": [], "questions": [None]}):
            self.assertFalse(preflight(payload)["benchmark_approved"])
            self.assertTrue(preflight(payload)["errors"])
