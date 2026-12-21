import unittest
from eval.experiment09_semantic import validate_scores

class SemanticTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_scores(dict(entailment=.8,neutral=.1,contradiction=.1))["entailment"],.8)
    def test_invalid(self):
        for scores in [dict(entailment=1),dict(entailment=.8,neutral=.8,contradiction=.1),dict(entailment=float("nan"),neutral=.1,contradiction=.1)]:
            with self.subTest(scores=scores),self.assertRaises(ValueError):
                validate_scores(scores)
