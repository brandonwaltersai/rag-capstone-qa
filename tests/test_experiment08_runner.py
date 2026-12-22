import unittest

from eval.experiment08_runner import evaluate
from eval.experiment08_scenarios import scenarios


class RunnerTests(unittest.TestCase):
    def test_oracle_control(self):
        data = scenarios()
        responses = {
            q["question_id"]: dict(
                state=q["expected_response_state"],
                evidence=q["acceptable_gold_evidence_sets"][0] if q["answerable"] else [],
            )
            for q in data["questions"]
        }
        result = evaluate(data, responses)
        self.assertEqual(result["metrics"]["exact_accuracy"], 1)
        self.assertEqual(result["metrics"]["abstention_accuracy"], 1)
        self.assertEqual(result["metrics"]["selective_risk"], 0)
        self.assertFalse(result["benchmark_approved"])

    def test_missing_responses(self):
        with self.assertRaises(ValueError):
            evaluate(scenarios(), {})

    def test_malformed_response(self):
        with self.assertRaises(ValueError):
            evaluate(scenarios(), {"x": {"state": "INSUFFICIENT_EVIDENCE", "evidence": None}})
