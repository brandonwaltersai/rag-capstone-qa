import unittest

from eval.experiment11_verify import verify_answer


class NLI:
    def score(self, p, h):
        return dict(entailment=0.98, neutral=0.01, contradiction=0.01)


class VerifyAnswerTests(unittest.TestCase):
    def test_bound_claim(self):
        q = "Who manages the Orion archive?"
        p = {"text": "The Orion archive is managed by the records officer."}
        chosen = {"state": "ANSWERED", "claims": [p]}
        self.assertEqual(verify_answer(q, [p], chosen, NLI()), chosen)
        self.assertEqual(
            verify_answer("Who manages the Maple archive?", [p], chosen, NLI())["state"],
            "INSUFFICIENT_EVIDENCE",
        )
        self.assertEqual(
            verify_answer(
                q, [p, {"text": "The Orion archive is managed by the site manager."}], chosen, NLI()
            )["state"],
            "CONTRADICTORY_EVIDENCE",
        )

    def test_unsupported(self):
        chosen = {"state": "ANSWERED", "claims": [{"text": "Reviews are annual."}]}
        self.assertEqual(
            verify_answer("How often are reviews?", chosen["claims"], chosen, NLI())["state"],
            "INSUFFICIENT_EVIDENCE",
        )
