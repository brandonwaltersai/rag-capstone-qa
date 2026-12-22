import unittest

from eval.experiment11_adaptive import adaptive


class Ranker:
    def score(self, pairs):
        return list(range(len(pairs)))


class AdaptiveTests(unittest.TestCase):
    def test_budget(self):
        p = [{"citation_id": str(i), "text": str(i)} for i in range(10)]
        for q, n in [
            ("Who manages the Orion archive?", 3),
            ("How often must the Orion archive be reviewed?", 10),
            ("What two requirements apply?", 10),
        ]:
            with self.subTest(q=q):
                result = adaptive(q, p, Ranker())
                self.assertEqual(len(result), n)
                self.assertEqual(result[0]["citation_id"], "9")
