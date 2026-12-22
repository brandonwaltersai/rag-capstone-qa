import unittest

from eval.experiment08_generate import generate
from eval.experiment08_pipeline import inspect_manifest


class PipelineTests(unittest.TestCase):
    def test_invalid(self):
        result = inspect_manifest({"documents": [{}], "questions": []})
        self.assertFalse(result["structural_valid"])
        self.assertIsNone(result["lexical_findings"])

    def test_smoke_fixture(self):
        result = inspect_manifest(generate(), threshold=0.5)
        self.assertTrue(result["structural_valid"])
        self.assertTrue(result["lexical_findings"]["documents"])
        self.assertFalse(result["benchmark_approved"])

    def test_full_contract(self):
        self.assertFalse(inspect_manifest(generate(), full=True)["structural_valid"])
