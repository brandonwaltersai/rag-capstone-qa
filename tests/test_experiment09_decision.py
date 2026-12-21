import unittest
from eval.experiment08_live import run
from eval.experiment12_corpus import generate
from eval.experiment12_deterministic import propose
from eval.experiment12_generalization import generate as challenges
from eval.experiment12_interpret import propose as expanded

class DecisionParityTests(unittest.TestCase):
    def test_frozen_control(self):
        report=run(data=generate(),top_k=10,proposer=propose,conflict_classification=True)
        self.assertEqual(report["responses_sha256"],"450ccb12a467d8ef823fa6bfc904e7ebda81f8fe4ecd840d034ce270828083e2")

    def test_frozen_challenge(self):
        report=run(data=challenges(),top_k=10,proposer=expanded,conflict_classification=True,quarantine=True)
        self.assertEqual(report["responses_sha256"],"a0dfe804b07275ffef005c6a61b5c65339e672df29d0db5ba9a069c72910bb41")
