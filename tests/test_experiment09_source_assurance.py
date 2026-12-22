import unittest

from eval.experiment08_live import run
from eval.experiment08_manifest import digest
from eval.source_assurance import resolve_spans


class SourceAssuranceTests(unittest.TestCase):
    def test_exact_source(self):
        doc = dict(document_id="d", text="One. Two.", sha256=digest("One. Two."))
        self.assertEqual(
            resolve_spans([dict(doc_id="a", text="Two.")], {"a": doc}),
            [dict(document_id="d", start=5, end=9, text="Two.")],
        )

    def test_reject_invalid_sources(self):
        for text, sha, claim in [
            ("One. One.", digest("One. One."), "One."),
            ("One.", "bad", "One."),
            ("One.", digest("One."), "Two."),
        ]:
            with self.assertRaises(ValueError):
                resolve_spans(
                    [dict(doc_id="a", text=claim)],
                    {"a": dict(document_id="d", text=text, sha256=sha)},
                )
        with self.assertRaises(KeyError):
            resolve_spans([dict(doc_id="unknown", text="One.")], {})

    def test_retrieval_metrics(self):
        report = run()
        self.assertEqual(report["evaluation_kind"], "retrieval_only")
        self.assertNotIn("exact_accuracy", report["metrics"])
        self.assertIn("exact_accuracy", report["legacy_candidate_metrics"])
        self.assertEqual(report["gold_retrieval_total"], 3)
