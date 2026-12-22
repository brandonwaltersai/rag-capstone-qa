"""Offline regression tests; these do not simulate real model quality."""

import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from document_intelligence import answer_benchmark
from document_intelligence.model_manifest import verify_model


class ManifestTests(unittest.TestCase):
    def test_local_files_must_match_pinned_manifest(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            weights = b"synthetic test weights"
            config = b"{}"
            spec = {
                "repo": "test/local",
                "revision": "a" * 40,
                "weight_bytes": len(weights),
                "weight_sha256": hashlib.sha256(weights).hexdigest(),
                "files": ("model.safetensors", "config.json"),
                "files_sha256": {
                    "model.safetensors": hashlib.sha256(weights).hexdigest(),
                    "config.json": hashlib.sha256(config).hexdigest(),
                },
            }
            (root / "model.safetensors").write_bytes(weights)
            (root / "config.json").write_bytes(config)
            with patch("document_intelligence.model_manifest.MODELS", {"test": spec}):
                self.assertEqual(verify_model(root, "test")["files_sha256"], spec["files_sha256"])
                (root / "config.json").write_bytes(b'{"changed":true}')
                with self.assertRaisesRegex(ValueError, "configuration/tokenizer"):
                    verify_model(root, "test")
                (root / "config.json").write_bytes(config)
                (root / "model.safetensors").write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "weights differ"):
                    verify_model(root, "test")
                (root / "model.safetensors").write_bytes(weights)
                (root / "custom.py").write_text("unexpected")
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    verify_model(root, "test")
                (root / "custom.py").unlink()
                (root / "config.json").unlink()
                (root / "config.json").symlink_to(root / "model.safetensors")
                with self.assertRaisesRegex(ValueError, "Unexpected"):
                    verify_model(root, "test")


class CitationStyleTests(unittest.TestCase):
    def test_short_citations_are_benchmark_only_and_not_gold_labels(self):
        class Probe:
            name = "test-double"

            def __init__(self):
                self.calls = []

            def propose(self, question, evidence):
                self.calls.append(evidence)
                return json.dumps({"status": "abstain", "claims": []})

        fixture = Path("eval/document_intelligence")
        for style in ("stable-short", "runtime"):
            provider = Probe()
            report = answer_benchmark.run(
                fixture / "fixtures.json",
                fixture / "answer_labels.json",
                provider,
                citation_style=style,
            )
            self.assertEqual(report["citation_style"], style)
            self.assertTrue(provider.calls)
            for evidence in provider.calls:
                self.assertTrue(all(set(p) == {"citation_id", "text"} for p in evidence))
                if style == "stable-short":
                    self.assertEqual(
                        [p["citation_id"] for p in evidence],
                        [f"E{i}" for i in range(1, len(evidence) + 1)],
                    )
                else:
                    self.assertTrue(all(":" in p["citation_id"] for p in evidence))
            self.assertEqual(report["metrics"]["provider_error_count"], 0)

    def test_invalid_style_rejected(self):
        with self.assertRaisesRegex(ValueError, "citation style"):
            answer_benchmark.run(Path("unused"), Path("unused"), None, citation_style="unknown")


if __name__ == "__main__":
    unittest.main()
