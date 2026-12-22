import unittest

from eval.experiment08_scoring import score


class ScoringTests(unittest.TestCase):
    def test_evidence(self):
        a = dict(document_id="a", start=0, end=1, text="a")
        b = dict(document_id="b", start=0, end=1, text="b")
        c = dict(document_id="c", start=0, end=1, text="c")
        q = dict(
            answerable=True,
            acceptable_gold_evidence_sets=[[a, b], [c]],
            expected_response_state="ANSWERED",
        )
        for claims, expected in [
            ([a, b], True),
            ([c], True),
            ([a], False),
            ([a, b, c], False),
            ([], False),
            ([b], False),
            ([c, c], False),
        ]:
            with self.subTest(claims=claims):
                self.assertEqual(
                    score(q, dict(state="ANSWERED", evidence=claims))["exact"], expected
                )

    def test_negative(self):
        q = dict(
            answerable=False,
            acceptable_gold_evidence_sets=[],
            expected_response_state="INSUFFICIENT_EVIDENCE",
        )
        for state in [
            "SYSTEM_ERROR",
            "SECURITY_REJECTION",
            "ANSWERED",
            "CONTRADICTORY_EVIDENCE",
            "INSUFFICIENT_EVIDENCE",
        ]:
            result = score(q, dict(state=state, evidence=[]))
            self.assertEqual(result["correct_abstention"], state == "INSUFFICIENT_EVIDENCE")
            self.assertEqual(result["false_answer"], state == "ANSWERED")
