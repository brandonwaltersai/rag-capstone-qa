import json
import unittest

from eval.experiment12_deterministic import propose


class DeterministicTests(unittest.TestCase):
    def test_ownership(self):
        u = [{"id": "E1", "text": "The Orion archive is managed by the records officer."}]
        self.assertEqual(json.loads(propose("Who manages the Orion archive?", u))["ids"], ["E1"])
        self.assertEqual(
            json.loads(
                propose(
                    "Who manages the Orion archive?",
                    u + [{"id": "E2", "text": "The Orion archive is managed by the site manager."}],
                )
            )["status"],
            "abstain",
        )

    def test_dependency(self):
        u = [
            {"id": "E1", "text": "The Orion archive follows the archive charter."},
            {"id": "E2", "text": "The archive charter requires annual review."},
        ]
        self.assertEqual(
            json.loads(propose("How often must the Orion archive be reviewed?", u))["ids"],
            ["E1", "E2"],
        )
        self.assertEqual(
            json.loads(propose("How often must the Orion archive be reviewed?", u[:1]))["status"],
            "abstain",
        )
