import unittest

from eval.experiment08_live import run
from eval.experiment12_corpus import generate
from eval.experiment12_deterministic import propose
from eval.experiment12_generalization import generate as challenges
from eval.experiment12_interpret import propose as expanded


class DecisionParityTests(unittest.TestCase):
    def test_frozen_control(self):
        report = run(data=generate(), top_k=10, proposer=propose, conflict_classification=True)
        self.assertEqual(
            report["responses_sha256"],
            "450ccb12a467d8ef823fa6bfc904e7ebda81f8fe4ecd840d034ce270828083e2",
        )

    def test_frozen_challenge(self):
        report = run(
            data=challenges(),
            top_k=10,
            proposer=expanded,
            conflict_classification=True,
            quarantine=True,
        )
        self.assertEqual(
            report["responses_sha256"],
            "a0dfe804b07275ffef005c6a61b5c65339e672df29d0db5ba9a069c72910bb41",
        )


class StubNLI:
    def __init__(self, entailment, contradiction):
        self.scores = dict(
            entailment=entailment,
            contradiction=contradiction,
            neutral=1 - entailment - contradiction,
        )

    def score(self, premise, hypothesis):
        return dict(self.scores)


class SemanticVetoTests(unittest.TestCase):
    """The veto must stay wired into the decision path, not only pass in isolation."""

    def states(self, nli):
        report = run(data=generate(), top_k=10, proposer=propose, semantic_nli=nli)
        return report["metrics"], {r["state"] for r in report["responses"].values()}

    def test_contradiction_and_weak_support_block_every_answer(self):
        metrics, states = self.states(StubNLI(0.1, 0.8))
        self.assertEqual(metrics["answered"], 0)
        self.assertIn("CONTRADICTORY_EVIDENCE", states)
        metrics, states = self.states(StubNLI(0.5, 0.2))
        self.assertEqual(metrics["answered"], 0)
        self.assertEqual(states, {"INSUFFICIENT_EVIDENCE"})

    def test_supported_answers_survive(self):
        metrics, _ = self.states(StubNLI(0.9, 0.05))
        self.assertEqual((metrics["exact"], metrics["false_answer"]), (12, 0))
