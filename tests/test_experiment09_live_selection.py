import unittest

from eval.experiment08_live import run
from eval.experiment11_corpus import generate


class LiveSelectionTests(unittest.TestCase):
    def test_abstention(self):
        report = run(
            data=generate(), top_k=10, proposer=lambda q, u: '{"status":"abstain","ids":[]}'
        )
        self.assertEqual(report["metrics"]["correct_abstention"], 12)
        self.assertEqual(report["metrics"]["answered"], 0)
        self.assertEqual(report["metrics"]["system_error"], 0)
        self.assertEqual(report["gold_retrieval_hits"], 12)
        self.assertTrue(report["evidence_id_selection"])

    def test_provider_error(self):
        def fail(q, u):
            raise RuntimeError("synthetic")

        report = run(proposer=fail)
        self.assertEqual(report["metrics"]["system_error"], 7)
        self.assertEqual(report["metrics"]["correct_abstention"], 0)
