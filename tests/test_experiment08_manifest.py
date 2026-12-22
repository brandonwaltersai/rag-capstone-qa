import unittest
from copy import deepcopy
from eval.experiment08_manifest import digest, validate


class ManifestTests(unittest.TestCase):
    def setUp(self):
        text = "The review period is 30 days."
        self.docs = [
            dict(
                document_id="d1",
                family_id="f1",
                split="development",
                text=text,
                sha256=digest(text),
            )
        ]
        self.questions = [
            dict(
                question_id="q1",
                split="development",
                category="direct",
                template_family_id="t1",
                question="What is the review period?",
                answerable=True,
                expected_response_state="ANSWERED",
                acceptable_gold_evidence_sets=[
                    [dict(document_id="d1", start=0, end=len(text), text=text)]
                ],
            )
        ]

    def test_valid(self):
        self.assertEqual(validate(self.docs, self.questions), [])

    def test_hash(self):
        self.docs[0]["sha256"] = "wrong"
        self.assertTrue(validate(self.docs, self.questions))

    def test_span(self):
        self.questions[0]["acceptable_gold_evidence_sets"][0][0]["text"] = "wrong"
        self.assertTrue(validate(self.docs, self.questions))

    def test_family_leakage(self):
        d = dict(self.docs[0], document_id="d2", split="test")
        self.assertTrue(validate(self.docs + [d], self.questions))

    def test_template_leakage(self):
        q = dict(self.questions[0], question_id="q2", split="test")
        self.assertTrue(validate(self.docs, self.questions + [q]))

    def test_duplicate_question(self):
        self.assertTrue(validate(self.docs, self.questions * 2))

    def test_negative_with_gold(self):
        self.questions[0].update(
            category="missing", answerable=False, expected_response_state="INSUFFICIENT_EVIDENCE"
        )
        self.assertTrue(validate(self.docs, self.questions))

    def test_negative_without_gold(self):
        self.questions[0].update(
            category="missing",
            answerable=False,
            expected_response_state="INSUFFICIENT_EVIDENCE",
            acceptable_gold_evidence_sets=[],
        )
        self.assertEqual(validate(self.docs, self.questions), [])

    def test_malformed_inputs(self):
        for docs, questions in [(None, []), ([{}], []), (self.docs, [None]), (self.docs, [{}])]:
            with self.subTest(docs=docs, questions=questions):
                self.assertTrue(validate(docs, questions))

    def test_malformed_span(self):
        self.questions[0]["acceptable_gold_evidence_sets"] = [[{"start": True}]]
        self.assertTrue(validate(self.docs, self.questions))

    def test_full_counts(self):
        self.assertTrue(validate(self.docs, self.questions, full=True))


if __name__ == "__main__":
    unittest.main()
