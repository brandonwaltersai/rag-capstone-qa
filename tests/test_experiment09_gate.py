import unittest

from eval.experiment09_gate import decide


class GateTests(unittest.TestCase):
    def test_decisions(self):
        for inputs, expected in [
            ((0.9, 0.9, 0.1), "ELIGIBLE_FOR_SELECTION"),
            ((0.1, 0.9, 0.1), "INSUFFICIENT_EVIDENCE"),
            ((0.9, 0.1, 0.1), "INSUFFICIENT_EVIDENCE"),
            ((0.9, 0.9, 0.9), "CONTRADICTORY_EVIDENCE"),
            ((float("nan"), 0.9, 0.1), "SYSTEM_ERROR"),
            ((True, 0.9, 0.1), "SYSTEM_ERROR"),
        ]:
            with self.subTest(inputs=inputs):
                self.assertEqual(
                    decide(*inputs, relevance_min=0.5, sufficiency_min=0.5, contradiction_min=0.5),
                    expected,
                )
