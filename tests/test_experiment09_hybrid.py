import unittest

from eval.experiment10_hybrid import assess_hybrid


class HybridTests(unittest.TestCase):
    def test_veto(self):
        text = "At least four reviewers must approve."
        sources = {
            "a": dict(document_id="d", document_text=text, start=0, end=len(text), text=text)
        }
        result = assess_hybrid(
            "How many reviewers?",
            "Exactly four reviewers must approve.",
            [{"citation_id": "a", "text": text}],
            None,
            None,
            sources,
        )
        self.assertEqual(result, {"state": "INSUFFICIENT_EVIDENCE", "evidence": []})

    def test_unauthorized(self):
        result = assess_hybrid(
            "q", "h", [{"citation_id": "unknown", "text": "Records are retained."}], None, None, {}
        )
        self.assertEqual(result, {"state": "SECURITY_REJECTION", "evidence": []})
