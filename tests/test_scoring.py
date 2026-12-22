import unittest

from eval.scoring import score_case, select_cases, summarize


class ScoringTests(unittest.TestCase):
    def test_selection_retains_negatives_and_balances_lanes(self):
        cases = [
            {"prompt_id": i, "expected_type": "ANSWER", "lane": "a" if i < 75 else "b"}
            for i in range(150)
        ]
        cases += [
            {"prompt_id": i, "expected_type": "ESCALATE", "lane": ""} for i in range(150, 153)
        ]
        selected = select_cases(cases, 120)
        self.assertEqual(selected, select_cases(cases, 120))
        self.assertEqual(len(selected), 120)
        self.assertEqual(sum(r["expected_type"] == "ESCALATE" for r in selected), 3)
        self.assertLessEqual(
            abs(sum(r["lane"] == "a" for r in selected) - sum(r["lane"] == "b" for r in selected)),
            1,
        )

    def test_metric_definitions_and_missing_gold(self):
        case = {"prompt_id": 1, "expected_type": "ANSWER", "lane": "a"}
        result = {
            "type": "ANSWER",
            "retrieved": [{"KB_ID": "kb1"}],
            "citations": ["kb1"],
            "latency_s": 1,
        }
        scored = score_case(case, result)
        summary = summarize([scored])
        self.assertEqual(summary["citation_validity_rate"], 1)
        self.assertEqual(summary["retrieval_presence_rate"], 1)
        self.assertIsNone(summary["gold_retrieval_hit_rate"])
        self.assertIsNone(summary["answer_correctness_rate"])
        self.assertIsNone(summary["evidence_entailment_rate"])
        case["expected_kb_ids"] = "kb2"
        self.assertFalse(score_case(case, result)["gold_retrieval_hit"])
        result["citations"] = ["kb3"]
        self.assertFalse(score_case(case, result)["citation_valid"])

    def test_exact_escalation_reason(self):
        case = {"prompt_id": 2, "expected_type": "ESCALATE", "expected_reason": "safety"}
        result = {"type": "ESCALATE", "reason": "not_safety", "latency_s": 0.01}
        self.assertFalse(score_case(case, result)["outcome_correct"])
        self.assertIsNone(summarize([score_case(case, result)])["citation_validity_rate"])

    def test_insufficient_budget_fails(self):
        cases = [{"prompt_id": i, "expected_type": "ESCALATE", "lane": ""} for i in range(3)]
        with self.assertRaises(ValueError):
            select_cases(cases, 2)


if __name__ == "__main__":
    unittest.main()
