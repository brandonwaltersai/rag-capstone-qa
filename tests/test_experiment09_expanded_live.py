import unittest

from eval.experiment08_live import run
from eval.experiment11_corpus import generate


class ExpandedLiveTests(unittest.TestCase):
    def test_modes(self):
        for mode, backend in (("lexical", "none"), ("hybrid", "hashing")):
            with self.subTest(mode=mode):
                report = run(mode=mode, backend=backend, data=generate())
                self.assertEqual(len(report["responses"]), 28)
                self.assertEqual(report["gold_retrieval_total"], 12)
                self.assertEqual(report["metrics"]["system_error"], 0)
                self.assertFalse(report["benchmark_approved"])
