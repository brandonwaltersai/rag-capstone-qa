import unittest
from eval.experiment08_live import run

class LiveTests(unittest.TestCase):
    def test_baselines(self):
        for mode,backend in (("lexical","none"),("hybrid","hashing")):
            with self.subTest(mode=mode):
                result=run(mode=mode,backend=backend)
                self.assertEqual(result["metrics"]["total"],7)
                self.assertEqual(result["metrics"]["system_error"],0)
                self.assertEqual(result["metrics"]["security_rejection"],0)
                self.assertFalse(result["benchmark_approved"])
    def test_options_without_effect_are_rejected(self):
        for options in (dict(answer=True,quarantine=True),dict(conflict_classification=True),
                        dict(semantic_nli=object()),dict(adaptive_budget=True)):
            with self.subTest(options=sorted(options)), self.assertRaises(ValueError):
                run(**options)
    def test_adaptive_run_does_not_report_fixed_selection_size(self):
        class Ranker:
            def score(self,pairs): return [0.0]*len(pairs)
        self.assertEqual(run(ranker=Ranker())["selection_k"],3)
        self.assertIsNone(run(ranker=Ranker(),adaptive_budget=True)["selection_k"])
