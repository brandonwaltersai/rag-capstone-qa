import unittest

from eval.experiment08_leakage import audit


class LeakageTests(unittest.TestCase):
    def test_cross_split(self):
        rows = [
            dict(id="a", split="development", text="Review every thirty days"),
            dict(id="b", split="calibration", text="REVIEW every thirty days!"),
            dict(id="c", split="development", text="Review every thirty days"),
        ]
        result = audit(rows, id_key="id", text_key="text")
        self.assertEqual(len(result), 2)
        self.assertTrue(all(r["similarity"] == 1 for r in result))

    def test_unrelated(self):
        rows = [
            dict(id="a", split="development", text="review"),
            dict(id="b", split="calibration", text="approval"),
        ]
        self.assertEqual(audit(rows, id_key="id", text_key="text"), [])

    def test_threshold(self):
        with self.assertRaises(ValueError):
            audit([], id_key="id", text_key="text", threshold=0)
