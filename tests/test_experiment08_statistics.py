import unittest

from eval.experiment08_statistics import zero_event_upper_bound


class StatisticsTests(unittest.TestCase):
    def test_bound(self):
        self.assertAlmostEqual(zero_event_upper_bound(300), 0.009936, places=6)
        self.assertAlmostEqual(zero_event_upper_bound(1), 0.95)

    def test_invalid(self):
        for n in (0, -1, True, 1.5):
            with self.assertRaises(ValueError):
                zero_event_upper_bound(n)
        for c in (0, 1):
            with self.assertRaises(ValueError):
                zero_event_upper_bound(10, c)
