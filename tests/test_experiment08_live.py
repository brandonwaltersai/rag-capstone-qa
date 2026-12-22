import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from eval.experiment08_generate import generate
from eval.experiment08_live import main, run
from eval.experiment08_scenarios import scenarios


def corpus(size):
    data = generate()
    return dict(data, documents=data["documents"][:size], questions=data["questions"][:4])


class LiveTests(unittest.TestCase):
    def test_baselines(self):
        for mode, backend in (("lexical", "none"), ("hybrid", "hashing")):
            with self.subTest(mode=mode):
                result = run(mode=mode, backend=backend)
                self.assertEqual(result["metrics"]["total"], 7)
                self.assertEqual(result["metrics"]["system_error"], 0)
                self.assertEqual(result["metrics"]["security_rejection"], 0)
                self.assertFalse(result["benchmark_approved"])

    def test_options_without_effect_are_rejected(self):
        for options in (
            dict(answer=True, quarantine=True),
            dict(conflict_classification=True),
            dict(semantic_nli=object()),
            dict(adaptive_budget=True),
        ):
            with self.subTest(options=sorted(options)), self.assertRaises(ValueError):
                run(**options)

    def test_adaptive_run_does_not_report_fixed_selection_size(self):
        class Ranker:
            def score(self, pairs):
                return [0.0] * len(pairs)

        self.assertEqual(run(ranker=Ranker())["selection_k"], 3)
        self.assertIsNone(run(ranker=Ranker(), adaptive_budget=True)["selection_k"])

    def test_corpus_above_default_document_budget(self):
        report = run(data=corpus(101))
        self.assertEqual(report["metrics"]["system_error"], 0)
        self.assertEqual(
            report["corpus"],
            dict(documents=101, passages=101, max_documents=101, max_passages=2048),
        )
        self.assertEqual(run()["corpus"]["max_documents"], 100)

    def test_vector_passage_limit_fails_before_running(self):
        for mode in ("vector", "hybrid"):
            with (
                self.subTest(mode=mode),
                self.assertRaisesRegex(ValueError, "at most 256 passages"),
            ):
                run(data=corpus(257), mode=mode, backend="hashing")


class CommandLineTests(unittest.TestCase):
    def call(self, payload, *options):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "manifest.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            output = io.StringIO()
            with (
                patch("sys.argv", ["live", "--manifest", str(path), *options]),
                contextlib.redirect_stdout(output),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                code = main()
        return code, output.getvalue()

    def test_manifest_summary_contains_no_test_material(self):
        data = scenarios()
        code, output = self.call(data, "--selector", "deterministic", "--summary-only")
        report = json.loads(output)
        self.assertEqual(
            (code, report["selector"], report["evaluation_kind"]), (0, "deterministic", "answer")
        )
        self.assertEqual(report["metrics"]["total"], 7)
        for text in (
            [d["text"] for d in data["documents"]]
            + [q["question"] for q in data["questions"]]
            + [q["question_id"] for q in data["questions"]]
        ):
            self.assertNotIn(text, output)
        self.assertIn("responses", json.loads(self.call(data)[1]))

    def test_invalid_manifest_stops_before_running(self):
        data = scenarios()
        data["documents"][0]["sha256"] = "0" * 64
        with patch("eval.experiment08_live.run") as runner, self.assertRaises(SystemExit):
            self.call(data)
        runner.assert_not_called()
