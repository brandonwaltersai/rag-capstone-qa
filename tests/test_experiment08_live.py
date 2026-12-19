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
