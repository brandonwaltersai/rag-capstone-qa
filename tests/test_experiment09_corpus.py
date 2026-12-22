import unittest
from collections import Counter

from eval.experiment08_manifest import validate
from eval.experiment11_corpus import generate


class CorpusTests(unittest.TestCase):
    def test_corpus(self):
        p = generate()
        self.assertEqual(len(p["questions"]), 28)
        self.assertEqual(len(p["documents"]), 40)
        self.assertEqual(set(Counter(q["category"] for q in p["questions"]).values()), {4})
        self.assertEqual(validate(p["documents"], p["questions"]), [])
        self.assertTrue(all(q["split"] == "development" for q in p["questions"]))

    def test_multi_span(self):
        for q in generate()["questions"]:
            if q["category"] == "multi_evidence":
                spans = q["acceptable_gold_evidence_sets"][0]
                self.assertEqual(len(spans), 2)
                self.assertEqual(spans[0]["document_id"], spans[1]["document_id"])
