import unittest

from eval.experiment09_calibration import sweep


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(
                question_id=str(i),
                split="calibration",
                answerable=label,
                relevance=0.9,
                sufficiency=s,
                contradiction=0.1,
            )
            for i, (label, s) in enumerate([(True, 0.9), (False, 0.4)])
        ]

    def test_tradeoff(self):
        loose, strict = sweep(self.rows, [(0.5, 0.3, 0.5), (0.5, 0.5, 0.5)])
        self.assertEqual(loose["negative_eligibility"], 1)
        self.assertEqual(strict["negative_eligibility"], 0)
        self.assertEqual(strict["positive_eligibility"], 1)
        self.assertEqual(strict["coverage"], 0.5)

    def test_split(self):
        self.rows[0]["split"] = "test"
        with self.assertRaises(ValueError):
            sweep(self.rows, [(0.5, 0.5, 0.5)])

    def test_errors(self):
        self.rows[1]["sufficiency"] = float("nan")
        r = sweep(self.rows, [(0.5, 0.5, 0.5)])[0]
        self.assertEqual(r["errors"], 1)
        self.assertEqual(r["negative_block_rate"], 0)
