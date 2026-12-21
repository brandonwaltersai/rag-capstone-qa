import unittest
from eval.experiment09_gate import decide

class GateTests(unittest.TestCase):
    def test_decisions(self):
        for inputs,expected in [
            ((.9,.9,.1),"ELIGIBLE_FOR_SELECTION"),
            ((.1,.9,.1),"INSUFFICIENT_EVIDENCE"),
            ((.9,.1,.1),"INSUFFICIENT_EVIDENCE"),
            ((.9,.9,.9),"CONTRADICTORY_EVIDENCE"),
            ((float("nan"),.9,.1),"SYSTEM_ERROR"),
            ((True,.9,.1),"SYSTEM_ERROR")]:
            with self.subTest(inputs=inputs):
                self.assertEqual(decide(*inputs,relevance_min=.5,sufficiency_min=.5,contradiction_min=.5),expected)
