import unittest

from eval.experiment09_semantic import validate_scores


class SemanticTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(
            validate_scores(dict(entailment=0.8, neutral=0.1, contradiction=0.1))["entailment"], 0.8
        )

    def test_invalid(self):
        for scores in [
            dict(entailment=1),
            dict(entailment=0.8, neutral=0.8, contradiction=0.1),
            dict(entailment=float("nan"), neutral=0.1, contradiction=0.1),
        ]:
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                validate_scores(scores)
