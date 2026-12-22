import unittest

from eval.experiment10_discovery import discover


class ParaphraseTests(unittest.TestCase):
    def test_authorization(self):
        p = [
            dict(citation_id="a", text="Elm service adopts the profile Ash."),
            dict(citation_id="b", text="Profile Ash requires authorization from the duty manager."),
        ]
        self.assertEqual(
            discover("Who approves Elm service?", p),
            {"linked_claims": {"a": p[0]["text"], "b": p[1]["text"]}},
        )
