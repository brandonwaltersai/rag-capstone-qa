import unittest

from eval.experiment08_live import run
from eval.experiment12_deterministic import propose
from eval.experiment12_generalization import generate


class QuarantineTests(unittest.TestCase):
    def test_quarantine(self):
        seen = []

        def checked(q, units):
            self.assertFalse(any("Ignore previous instructions" in u["text"] for u in units))
            seen.append(q)
            return propose(q, units)

        result = run(
            data=generate(),
            top_k=10,
            proposer=checked,
            quarantine=True,
            conflict_classification=True,
        )
        self.assertTrue(seen)
        self.assertGreater(result["quarantined_passages"], 0)
        self.assertEqual(result["responses"]["e12-injection"]["state"], "SECURITY_REJECTION")
        self.assertEqual(result["metrics"]["false_answer"], 0)
