import unittest

from eval.experiment10_context import assess_context


class NLI:
    def score(self, p, h):
        return dict(entailment=0.99, neutral=0.009, contradiction=0.001)


class ContextTests(unittest.TestCase):
    def test_context(self):
        p = [dict(citation_id="a", text="source")]
        sources = {
            "a": dict(document_id="d", document_text="source", start=0, end=6, text="source")
        }

        def run(**kw):
            return assess_context(
                "q",
                "h",
                p,
                None,
                NLI(),
                sources,
                relevance_min=0.5,
                sufficiency_min=0.8,
                contradiction_min=0.5,
                rank_threshold=0,
                **kw,
            )["state"]

        self.assertEqual(run(scopes=["north", "south"]), "INSUFFICIENT_EVIDENCE")
        self.assertEqual(run(linked_claims={}), "SYSTEM_ERROR")
        self.assertEqual(run(linked_claims={"a": "source"}), "PROVENANCE_VERIFIED_CANDIDATES")
