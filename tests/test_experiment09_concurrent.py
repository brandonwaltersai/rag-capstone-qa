import unittest
from eval.experiment13_concurrent import run
class ConcurrentTests(unittest.TestCase):
    def test_request_accounting(self):
        r=run(2,5)
        self.assertEqual(r["latency"]["count"],5)
        self.assertEqual(r["errors"],0)
        self.assertEqual(r["workers"],2)
    def test_bounds(self):
        for workers,iterations in [(0,5),(17,20),(4,3),(1,1001),(True,5)]:
            with self.assertRaises(ValueError): run(workers,iterations)
