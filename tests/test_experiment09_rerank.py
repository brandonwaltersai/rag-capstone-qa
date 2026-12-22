import unittest

from eval.experiment09_rerank import rerank


class Scorer:
    def __init__(self, scores):
        self.scores = scores

    def score(self, pairs):
        return self.scores


class RerankTests(unittest.TestCase):
    def setUp(self):
        self.p = [{"citation_id": "a", "text": "one"}, {"citation_id": "b", "text": "two"}]

    def test_order_and_threshold(self):
        r = rerank("question", self.p, Scorer([0.1, 0.9]), threshold=0.5)
        self.assertEqual([x["passage"]["citation_id"] for x in r], ["b"])
        self.assertEqual(self.p[1]["text"], "two")

    def test_invalid_scores(self):
        for scores in ([1], [float("nan"), 1], [True, 1], [[1], [2]]):
            with self.subTest(scores=scores), self.assertRaises(ValueError):
                rerank("question", self.p, Scorer(scores))

    def test_empty_and_ties(self):
        self.assertEqual(rerank("question", [], Scorer([])), [])
        self.assertEqual(
            rerank("question", self.p[::-1], Scorer([1, 1]))[0]["passage"]["citation_id"], "a"
        )
