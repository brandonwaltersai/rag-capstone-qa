import unittest

from eval.experiment13_concurrent import run


class ConcurrentTests(unittest.TestCase):
    def test_request_accounting(self):
        r = run(2, 5)
        self.assertEqual(r["latency"]["count"], 5)
        self.assertEqual(r["errors"], 0)
        self.assertEqual(r["workers"], 2)

    def test_bounds(self):
        for workers, iterations in [(0, 5), (17, 20), (4, 3), (1, 1001), (True, 5)]:
            with self.assertRaises(ValueError):
                run(workers, iterations)

    def test_expanded_capacity(self):
        r = run(8, 24, principal_limit=8)
        self.assertEqual(r["errors"], 0)
        self.assertEqual(r["principal_limit"], 8)

    def test_admission_budget(self):
        from pathlib import Path

        from document_intelligence.operations import OperationalState
        from document_intelligence.settings import Settings

        state = OperationalState(Settings(Path("."), {"alpha": "a" * 32, "beta": "b" * 32}))
        for _ in range(4):
            self.assertTrue(state.enter("alpha"))
        self.assertFalse(state.enter("alpha"))
        self.assertTrue(state.enter("beta"))
        state.leave("alpha")
        self.assertTrue(state.enter("alpha"))
