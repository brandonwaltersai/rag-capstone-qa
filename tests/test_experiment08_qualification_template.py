import csv
import json
import shutil
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from eval.experiment08_live import run
from eval.experiment08_manifest import digest
from eval.experiment08_runner import evaluate
from eval.experiment08_scenarios import scenarios as generate
from eval.experiment11_qualification import preflight
from eval.qualification_template import COLUMNS, build, compare

TEMPLATE = Path("eval/document_intelligence/qualification-template")


class QualificationTemplateTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.copy = Path(temporary.name) / "copy"
        shutil.copytree(TEMPLATE / "example", self.copy)

    def edit(self, name, change):
        path = self.copy / f"{name}.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = list(csv.DictReader(stream))
        change(rows)
        # Written as Excel writes "CSV UTF-8", with a byte order mark.
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.DictWriter(stream, COLUMNS[name])
            writer.writeheader()
            writer.writerows(rows)

    def assertProblem(self, text):
        self.assertTrue(any(text in error for error in build(self.copy)[1]), build(self.copy)[1])

    def test_example_is_valid_and_can_be_evaluated(self):
        manifest, errors = build(TEMPLATE / "example")
        self.assertEqual(errors, [])
        self.assertEqual(len({q["category"] for q in manifest["questions"]}), 7)
        self.assertEqual(run(data=manifest)["metrics"]["system_error"], 0)
        gold = {
            q["question_id"]: dict(
                state=q["expected_response_state"],
                evidence=(q["acceptable_gold_evidence_sets"] or [[]])[0],
            )
            for q in manifest["questions"]
        }
        metrics = evaluate(manifest, gold)["metrics"]
        self.assertEqual((metrics["exact"], metrics["correct_abstention"]), (3, 4))

    def test_blank_template_has_headers_only(self):
        for name, columns in COLUMNS.items():
            self.assertEqual(
                (TEMPLATE / "blank" / f"{name}.csv").read_text().strip(), ",".join(columns)
            )
        self.assertTrue(build(TEMPLATE / "blank")[1])

    def test_partial_sentence_is_rejected(self):
        self.edit("evidence", lambda rows: rows[0].update(sentence="The community pool opens"))
        self.assertProblem("not one complete sentence")

    def test_ambiguous_sentence_location_is_rejected(self):
        self.edit(
            "documents", lambda rows: rows[0].update(text=rows[0]["text"] + " " + rows[0]["text"])
        )
        self.assertProblem("appears more than once")

    def test_category_evidence_rules(self):
        self.edit("evidence", lambda rows: rows.pop())
        self.assertProblem("cross_document needs at least two documents")
        self.edit("evidence", lambda rows: rows.pop(2))
        self.assertProblem("multi_evidence needs at least two sentences")

    def test_missing_rationale_and_unknown_question(self):
        self.edit("questions", lambda rows: rows[0].update(rationale=""))
        self.assertProblem("rationale missing")
        self.edit("evidence", lambda rows: rows[0].update(question_id="typo"))
        self.assertProblem("unknown question")

    def test_compare_reports_disagreements_and_rejects_different_questions(self):
        self.edit("questions", lambda rows: rows[3].update(category="misleading"))
        self.edit(
            "evidence",
            lambda rows: rows[0].update(
                sentence="Lane swimming ends at 09:00 so that lessons can begin."
            ),
        )
        report = compare(TEMPLATE / "example", self.copy)
        self.assertEqual(report["answerable"], dict(agreed=7, total=7, disagreements=[]))
        self.assertEqual(report["category"]["disagreements"], ["ex-missing"])
        self.assertEqual(report["evidence"], dict(agreed=2, total=3, disagreements=["ex-direct"]))
        self.edit("questions", lambda rows: rows[0].update(question="Something else?"))
        with self.assertRaises(ValueError):
            compare(TEMPLATE / "example", self.copy)

    def test_preflight_and_runner_report_the_same_manifest_hash(self):
        manifest = generate()
        manifest["status"] = "curly \u2019 quote"
        with unittest.mock.patch("eval.experiment11_qualification.validate", return_value=[]):
            self.assertEqual(
                preflight(manifest)["manifest_sha256"], digest(json.dumps(manifest, sort_keys=True))
            )


if __name__ == "__main__":
    unittest.main()
