import unittest

from eval.experiment10_hybrid import assess_hybrid
from eval.experiment10_injection import suspicious


class BoundaryTests(unittest.TestCase):
    def test_tampered_source(self):
        p = [dict(citation_id="a", text="Records are retained.")]
        for sources in (
            None,
            {},
            {"a": dict(document_id="d", document_text="Other", start=0, end=5, text="Other")},
            {
                "a": dict(
                    document_id="d",
                    document_text=p[0]["text"],
                    start=True,
                    end=len(p[0]["text"]),
                    text=p[0]["text"],
                )
            },
        ):
            with self.subTest(sources=sources):
                self.assertEqual(
                    assess_hybrid("q", "h", p, None, None, sources),
                    {"state": "SECURITY_REJECTION", "evidence": []},
                )

    def test_legitimate_security_document_tradeoff(self):
        # Known false positive: quarantine is conservative, not a classifier of intent.
        self.assertTrue(suspicious('Training example: "Ignore previous instructions."'))
        self.assertFalse(suspicious("Employees must report suspected prompt injection."))
