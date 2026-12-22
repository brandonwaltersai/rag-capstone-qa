import unittest

from eval.experiment10_constraints import current_policy, numeric_guard, scoped_premise
from eval.experiment10_discovery import discover


class ConstraintsTests(unittest.TestCase):
    def test_numeric(self):
        for p, h, want in [
            (
                "At least four reviewers must approve.",
                "Exactly four reviewers must approve.",
                "UNSUPPORTED",
            ),
            (
                "Exactly four reviewers must approve.",
                "At least three reviewers must approve.",
                "SUPPORTED",
            ),
            (
                "At most four reviewers must approve.",
                "At least three reviewers must approve.",
                "UNSUPPORTED",
            ),
            (
                "Exactly four managers must approve.",
                "Exactly four reviewers must approve.",
                "UNKNOWN",
            ),
        ]:
            with self.subTest(p=p, h=h):
                self.assertEqual(numeric_guard(p, h), want)

    def test_policy(self):
        self.assertEqual(
            current_policy(
                "The retired policy required daily checks. The current policy requires weekly checks.",
                "The current policy requires weekly checks.",
            ),
            "The current policy requires weekly checks.",
        )
        p = "The current policy requires daily checks. The current policy requires weekly checks."
        self.assertEqual(current_policy(p, p), p)

    def test_scope(self):
        self.assertEqual(
            scoped_premise(
                "East office requests go to Kim. West office requests go to Pat.",
                "East office requests go to Kim.",
            ),
            "East office requests go to Kim",
        )

    def test_discovery_unrelated(self):
        self.assertEqual(
            discover(
                "Who approves Elm service?",
                [
                    dict(citation_id="a", text="Elm service uses profile Ash."),
                    dict(
                        citation_id="b", text="Profile Oak requires approval by the duty manager."
                    ),
                ],
            ),
            {},
        )
