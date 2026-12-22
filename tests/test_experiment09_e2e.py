import unittest

from eval.experiment12_e2e import evaluate


class E2ESecurityTests(unittest.TestCase):
    def test_live_mixed_content(self):
        rows = {(r["case"], r["guarded"]): r for r in evaluate()}
        self.assertEqual(rows["hidden_conflict", False]["state"], "ANSWERED")
        self.assertEqual(rows["hidden_conflict", True]["state"], "SECURITY_REJECTION")
        for name in ("hidden_conflict", "hidden_necessary", "unrelated_injection"):
            self.assertGreater(rows[name, True]["blocked"], 0)
            self.assertEqual(rows[name, True]["evidence"], [])
        self.assertEqual(rows["clean_control", True]["metrics"]["exact"], 1)
        self.assertTrue(all(r["metrics"]["system_error"] == 0 for r in rows.values()))
