import unittest

from eval.experiment09_provenance import verify


class ProvenanceTests(unittest.TestCase):
    def test_exact_and_tampered(self):
        sources = {
            "a": dict(document_id="d", document_text="hello world", start=0, end=5, text="hello")
        }
        for evidence, state in [
            ([dict(citation_id="a", text="hello")], "PROVENANCE_VERIFIED_CANDIDATES"),
            ([dict(citation_id="a", text="world")], "SECURITY_REJECTION"),
            ([dict(citation_id="b", text="hello")], "SECURITY_REJECTION"),
            ([], "SECURITY_REJECTION"),
        ]:
            with self.subTest(evidence=evidence):
                self.assertEqual(
                    verify(dict(state="ELIGIBLE_FOR_SELECTION", evidence=evidence), sources)[
                        "state"
                    ],
                    state,
                )

    def test_abstention(self):
        self.assertEqual(
            verify(dict(state="INSUFFICIENT_EVIDENCE", evidence=[{}]), {}),
            dict(state="INSUFFICIENT_EVIDENCE", evidence=[]),
        )
