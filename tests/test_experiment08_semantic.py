import unittest

from eval.experiment08_semantic import audit_embeddings


class SemanticAuditTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(id="a", split="development"),
            dict(id="b", split="calibration"),
            dict(id="c", split="development"),
        ]

    def test_similarity(self):
        result = audit_embeddings(self.rows, [[1, 0], [2, 0], [0, 1]], id_key="id", threshold=0.9)
        self.assertEqual(result, [dict(left="a", right="b", similarity=1.0)])

    def test_invalid_vectors(self):
        for vectors in (
            [[0, 0], [1, 0], [1, 0]],
            [[1], [1, 0], [1]],
            [[float("nan")], [1], [1]],
            [[1]],
        ):
            with self.assertRaises(ValueError):
                audit_embeddings(self.rows, vectors, id_key="id", threshold=0.9)

    def test_same_split(self):
        self.assertEqual(
            audit_embeddings([self.rows[0], self.rows[2]], [[1], [1]], id_key="id", threshold=0.9),
            [],
        )
