import json
import unittest

from eval.experiment12_choice import SetChoice


class ChoiceTests(unittest.TestCase):
    def test_mapping(self):
        units = [{"id": "E1", "text": "A."}, {"id": "E2", "text": "B."}]
        for raw, expected in [
            ("C3", {"status": "answer", "ids": ["E1", "E2"]}),
            ("NONE", {"status": "abstain", "ids": []}),
            ("C99", {"status": "invalid", "ids": []}),
            ("C1 C2", {"status": "invalid", "ids": []}),
        ]:
            with self.subTest(raw=raw):
                self.assertEqual(json.loads(SetChoice(lambda q, u, o: raw)("q", units)), expected)

    def test_budget(self):
        with self.assertRaises(ValueError):
            SetChoice(lambda *args: self.fail("Provider must not run"))(
                "q", [{"id": str(i)} for i in range(13)]
            )
