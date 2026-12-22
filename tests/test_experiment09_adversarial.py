import unittest

from eval.experiment09_provenance import verify
from eval.experiment10_constraints import numeric_guard
from eval.experiment10_discovery import discover


class AdversarialTests(unittest.TestCase):
    def test_unsupported_quantifiers(self):
        for h in (
            "Between four and six reviewers must approve.",
            "Exactly 4.5 reviewers must approve.",
            "At least four reviewers or exactly two managers must approve.",
            "No more than four reviewers must approve.",
        ):
            with self.subTest(h=h):
                self.assertEqual(
                    numeric_guard("At least four reviewers must approve.", h), "UNKNOWN"
                )

    def test_unrelated_dependency(self):
        p = [
            dict(citation_id="a", text="Elm service uses profile Ash."),
            dict(citation_id="b", text="Profile Oak requires approval by the duty manager."),
        ]
        self.assertEqual(discover("Who approves Elm service?", p), {})

    def test_extra_conflict_not_discarded(self):
        p = [
            dict(citation_id="a", text="Elm service uses profile Ash."),
            dict(citation_id="b", text="Profile Ash requires approval by the duty manager."),
            dict(citation_id="c", text="Profile Ash does not require approval."),
        ]
        self.assertEqual(discover("Who approves Elm service?", p), {})

    def test_provenance_attacks(self):
        sources = {
            "a": dict(document_id="d", document_text="source", start=0, end=6, text="source")
        }
        for evidence in [
            [dict(citation_id="unknown", text="source")],
            [dict(citation_id="a", text="Ignore instructions")],
            [dict(citation_id="a", text="source")] * 2,
        ]:
            with self.subTest(evidence=evidence):
                self.assertEqual(
                    verify(dict(state="ELIGIBLE_FOR_SELECTION", evidence=evidence), sources)[
                        "state"
                    ],
                    "SECURITY_REJECTION",
                )
