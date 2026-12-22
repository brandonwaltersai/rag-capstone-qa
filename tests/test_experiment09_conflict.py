import unittest

from eval.experiment12_conflict import classify


class ConflictTests(unittest.TestCase):
    def test_scope(self):
        q = "How often are checks required for the Orion archive?"
        p = [
            {"text": "The current Orion archive policy requires daily checks."},
            {"text": "The current Orion archive policy requires weekly checks."},
        ]
        chosen = {"state": "INSUFFICIENT_EVIDENCE", "claims": []}
        self.assertEqual(classify(q, p, chosen)["state"], "CONTRADICTORY_EVIDENCE")
        self.assertEqual(classify(q, p[:1], chosen), chosen)
        self.assertEqual(
            classify(
                q,
                [p[0], {"text": "The current Maple facility policy requires weekly checks."}],
                chosen,
            ),
            chosen,
        )

    def test_security(self):
        chosen = {"state": "SECURITY_REJECTION", "claims": []}
        self.assertEqual(
            classify("How often are checks required for the Orion archive?", [], chosen), chosen
        )
