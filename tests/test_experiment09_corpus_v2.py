import unittest

from eval.experiment11_corpus import generate as original
from eval.experiment12_corpus import audit_labels, generate


class CorpusV2Tests(unittest.TestCase):
    def test_conflict(self):
        with self.assertRaises(ValueError):
            audit_labels(original()["questions"])

    def test_v2(self):
        data = generate()
        audit_labels(data["questions"])
        self.assertEqual(len(data["questions"]), 28)
        self.assertEqual(len(data["documents"]), 40)
        self.assertEqual(sum(q["answerable"] for q in data["questions"]), 12)
        self.assertTrue(
            all(
                "annex?" in q["question"] for q in data["questions"] if q["category"] == "ambiguity"
            )
        )
        self.assertTrue(
            all(
                "annex" in d["text"] for d in data["documents"] if "-ambiguity-" in d["document_id"]
            )
        )
