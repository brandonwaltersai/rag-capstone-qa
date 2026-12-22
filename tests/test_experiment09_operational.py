import unittest

from eval.experiment13_operational import run, summarize


class OperationalTests(unittest.TestCase):
    def test_percentiles(self):
        self.assertEqual(summarize(list(range(1, 101)))["p95_ms"], 95)
        self.assertEqual(summarize([1])["p99_ms"], 1)
        for values in ([], [-1], [float("nan")]):
            with self.assertRaises(ValueError):
                summarize(values)

    def test_authenticated_smoke(self):
        result = run(3)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(result["latency"]["count"], 3)
        self.assertGreater(result["throughput_requests_per_second"], 0)
