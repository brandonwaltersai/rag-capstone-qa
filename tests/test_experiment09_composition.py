import unittest

from eval.experiment11_composition import composition


class NLI:
    def score(self, p, h):
        return dict(entailment=0.98, neutral=0.01, contradiction=0.01)


class CompositionTests(unittest.TestCase):
    def test_multi(self):
        p = [
            {"text": "The Orion archive requires inspection."},
            {"text": "The Orion archive requires a signed checklist."},
        ]
        q = "What two requirements apply to the Orion archive?"
        self.assertEqual(composition(q, p, p, NLI()), "ANSWERED")
        self.assertEqual(composition(q, p, p[:1], NLI()), "INSUFFICIENT_EVIDENCE")

    def test_cross(self):
        p = [
            {"text": "The Orion archive follows the archive charter.", "doc_id": "a"},
            {"text": "The archive charter requires annual review.", "doc_id": "b"},
        ]
        q = "How often must the Orion archive be reviewed?"
        self.assertEqual(composition(q, p, p, NLI()), "ANSWERED")
        self.assertEqual(
            composition(q, p + [{"text": "The archive charter requires daily review."}], p, NLI()),
            "CONTRADICTORY_EVIDENCE",
        )

    def test_cross_requires_two_documents(self):
        p = [
            {"text": "The Orion archive follows the archive charter.", "doc_id": "a"},
            {"text": "The archive charter requires annual review.", "doc_id": "a"},
        ]
        self.assertEqual(
            composition("How often must the Orion archive be reviewed?", p, p, NLI()),
            "INSUFFICIENT_EVIDENCE",
        )
