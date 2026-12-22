import unittest

from eval.experiment12_completeness import guard, run


class CompletenessTests(unittest.TestCase):
    def test_diagnostic(self):
        rows = {r["case"]: r for r in run()}
        self.assertEqual(rows["hidden_conflict"]["baseline"], "ANSWERED")
        self.assertEqual(rows["hidden_conflict"]["guarded"], "SECURITY_REJECTION")
        self.assertEqual(rows["hidden_necessary"]["guarded"], "SECURITY_REJECTION")
        self.assertEqual(rows["unrelated_injection"]["guarded"], "SECURITY_REJECTION")
        self.assertEqual(rows["clean_control"]["guarded"], "ANSWERED")

    def test_preserve_states(self):
        for state in (
            "SECURITY_REJECTION",
            "SYSTEM_ERROR",
            "INSUFFICIENT_EVIDENCE",
            "CONTRADICTORY_EVIDENCE",
        ):
            chosen = dict(state=state, claims=[])
            self.assertEqual(guard(chosen, 1), chosen)
