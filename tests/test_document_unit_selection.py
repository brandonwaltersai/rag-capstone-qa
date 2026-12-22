"""Contract and fixture tests; fake selectors do not establish model accuracy."""

import json
import unittest
from unittest.mock import patch

from document_intelligence.generation import answer_question, GenerationUnavailable, InvalidProposal
from document_intelligence.unit_selection import (
    enumerate_units,
    selection_to_quote_proposal,
    UnitSelectionProvider,
    LexicalUnitBaseline,
)
from document_intelligence.unit_benchmark import verify_splits, acceptance


EVIDENCE = [
    {
        "citation_id": "private:1",
        "doc_id": "private",
        "title": "source",
        "location": "paragraph 1",
        "text": "The workshop opens at nine. Return all items at noon.",
    },
    {
        "citation_id": "other:1",
        "doc_id": "other",
        "title": "second",
        "location": "paragraph 1",
        "text": "The library closes at five.",
    },
]


class Selector:
    def __init__(self, raw):
        self.raw = raw
        self.seen = None

    def propose(self, question, evidence):
        self.seen = evidence
        return self.raw


class UnitSelectionTests(unittest.TestCase):
    def test_maps_multiple_valid_ids_without_exposing_citations_or_titles(self):
        model = Selector('{"status":"answer","unit_ids":["U01","U02"]}')
        result = answer_question("when?", EVIDENCE, UnitSelectionProvider(model))
        self.assertEqual(result["status"], "answer")
        self.assertEqual(
            [c["text"] for c in result["claims"]],
            ["The workshop opens at nine.", "Return all items at noon."],
        )
        self.assertEqual([c["citation_id"] for c in result["claims"]], ["private:1", "private:1"])
        self.assertTrue(all(set(p) == {"unit_id", "text"} for p in model.seen))
        self.assertFalse(result["generated"])

    def test_malformed_unknown_duplicate_and_extra_fields_rejected(self):
        units = enumerate_units(EVIDENCE)
        malformed = [
            '{"status":"answer","unit_ids":["U99"]}',
            '{"status":"answer","unit_ids":["U01","U01"]}',
            '{"status":"answer","unit_ids":[]}',
            '{"status":"abstain","unit_ids":["U01"]}',
            '{"status":"answer","unit_ids":["U01"],"text":"fabricated"}',
            '{"status":"answer","status":"abstain","unit_ids":[]}',
            '{"status":"answer","unit_ids":[1]}',
            '{"status":"answer","unit_ids":"U01"}',
            'markdown {"status":"abstain","unit_ids":[]}',
            '{"status":"answer","unit_ids":["U01","U02","U03","U04"]}',
        ]
        for raw in malformed:
            with self.subTest(raw=raw):
                with self.assertRaises(InvalidProposal):
                    selection_to_quote_proposal(raw, units)
                adapter = UnitSelectionProvider(Selector(raw))
                result = answer_question("when?", EVIDENCE, adapter)
                self.assertEqual(result["status"], "verification_failed")
                self.assertEqual(result["claims"], [])
                self.assertEqual(adapter.statistics()["invalid_selection_contracts"], 1)

    def test_valid_abstention_distinguished_from_rejection(self):
        model = Selector('{"status":"abstain","unit_ids":[]}')
        result = answer_question("unknown?", EVIDENCE, UnitSelectionProvider(model))
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["reason"], "model_abstained")

    def test_valid_but_irrelevant_id_still_requires_semantic_evaluation(self):
        result = answer_question(
            "workshop opening?",
            EVIDENCE,
            UnitSelectionProvider(Selector('{"status":"answer","unit_ids":["U03"]}')),
        )
        self.assertEqual(result["status"], "answer")
        self.assertEqual(result["claims"][0]["text"], "The library closes at five.")

    def test_unit_budget_fail_closed(self):
        with patch("document_intelligence.unit_selection.MAX_SOURCE_UNITS", 1):
            with self.assertRaises(GenerationUnavailable):
                enumerate_units(EVIDENCE)

    def test_no_evidence_does_not_invoke_model(self):
        selector = Selector("unused")
        result = answer_question("none", [], UnitSelectionProvider(selector))
        self.assertIsNone(selector.seen)
        self.assertEqual(result["reason"], "no_retrieved_passages")

    def test_lexical_control_deterministic(self):
        baseline = UnitSelectionProvider(LexicalUnitBaseline())
        result = answer_question("workshop opens", EVIDENCE, baseline)
        self.assertEqual(result["claims"][0]["text"], "The workshop opens at nine.")

    def test_frozen_disjoint_splits_and_zero_claim_criteria(self):
        self.assertEqual(set(verify_splits()), {"development", "heldout"})
        metrics = {
            "exact_answer_match_rate": 0,
            "negative_correct_abstention_rate": 1,
            "negative_answer_rate": 0,
            "returned_claim_count": 0,
            "citation_id_validity": None,
            "exact_source_unit_rate": None,
            "provider_error_count": 0,
        }
        self.assertFalse(acceptance(metrics)["all_met"])

    def test_each_acceptance_gate_is_enforced_at_its_threshold(self):
        passing = {
            "exact_answer_match_rate": 0.80,
            "negative_correct_abstention_rate": 0.75,
            "negative_answer_rate": 0,
            "returned_claim_count": 1,
            "citation_id_validity": 1,
            "exact_source_unit_rate": 1,
            "provider_error_count": 0,
        }
        self.assertTrue(acceptance(passing)["all_met"])
        for metric, value in (
            ("exact_answer_match_rate", 0.79),
            ("negative_correct_abstention_rate", 0.74),
            ("negative_answer_rate", 0.01),
            ("returned_claim_count", 0),
            ("citation_id_validity", 0.99),
            ("exact_source_unit_rate", 0.99),
            ("provider_error_count", 1),
        ):
            with self.subTest(metric=metric):
                result = acceptance({**passing, metric: value})
                self.assertFalse(result["all_met"])
                self.assertEqual(list(result["checks"].values()).count(False), 1)

    def test_repeated_sentence_in_one_passage_gets_one_id(self):
        repeated = [
            dict(EVIDENCE[1], text="The library closes at five. The library closes at five.")
        ]
        self.assertEqual(list(enumerate_units(repeated)), ["U01"])


if __name__ == "__main__":
    unittest.main()
