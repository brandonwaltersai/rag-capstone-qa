import unittest
from eval.experiment08_metrics import aggregate

class MetricsTests(unittest.TestCase):
    def test_empty(self):
        self.assertIsNone(aggregate([], {})["selective_risk"])
    def test_alignment(self):
        with self.assertRaises(ValueError):
            aggregate([], {"extra": {}})
    def test_false_answer(self):
        q = dict(question_id="n",answerable=False,acceptable_gold_evidence_sets=[],expected_response_state="INSUFFICIENT_EVIDENCE")
        r = aggregate([q], {"n":{"state":"ANSWERED","evidence":[]}})
        self.assertEqual(r["false_answer_rate"],1)
        self.assertEqual(r["selective_risk"],1)
        self.assertIsNone(r["exact_accuracy"])
    def test_abstention(self):
        q = dict(question_id="n",answerable=False,acceptable_gold_evidence_sets=[],expected_response_state="INSUFFICIENT_EVIDENCE")
        r = aggregate([q], {"n":{"state":"INSUFFICIENT_EVIDENCE","evidence":[]}})
        self.assertEqual(r["abstention_accuracy"],1)
        self.assertEqual(r["coverage"],0)
        self.assertIsNone(r["selective_risk"])
