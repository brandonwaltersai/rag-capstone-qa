import json
import unittest
from pathlib import Path

from jsonschema import Draft202012Validator

from eval.experiment08_generate import generate


class SchemaTests(unittest.TestCase):
    def setUp(self):
        schema = json.loads(
            (
                Path(__file__).resolve().parents[1] / "eval" / "experiment08_manifest.schema.json"
            ).read_text(encoding="utf-8")
        )
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema)

    def test_generated(self):
        self.validator.validate(generate())

    def test_missing_fields(self):
        self.assertFalse(self.validator.is_valid({"documents": [{}], "questions": []}))

    def test_invalid_answerability(self):
        data = generate()
        data["questions"][0]["answerable"] = "true"
        self.assertFalse(self.validator.is_valid(data))
