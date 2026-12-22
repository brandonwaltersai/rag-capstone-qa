import unittest
from collections import Counter

from eval.experiment08_generate import generate
from eval.experiment08_manifest import validate


class GeneratorTests(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(generate(), generate())

    def test_counts(self):
        data = generate()
        self.assertEqual(
            Counter(q["split"] for q in data["questions"]), {"development": 300, "calibration": 200}
        )
        self.assertEqual(len(data["documents"]), 500)

    def test_structural_validity(self):
        data = generate()
        self.assertEqual(validate(data["documents"], data["questions"]), [])

    def test_not_final_benchmark(self):
        data = generate()
        self.assertTrue(validate(data["documents"], data["questions"], full=True))
        self.assertTrue(
            all(q["reviewer_status"] == "synthetic_unreviewed" for q in data["questions"])
        )


if __name__ == "__main__":
    unittest.main()
