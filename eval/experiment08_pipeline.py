"""Offline manifest audit. Passing structural checks is not benchmark approval."""
import json
from pathlib import Path
from jsonschema import Draft202012Validator
from eval.experiment08_manifest import validate
from eval.experiment08_leakage import audit

def inspect_manifest(payload, *, full=False, threshold=0.8):
    schema = json.loads(Path(__file__).with_name("experiment08_manifest.schema.json").read_text(encoding="utf-8"))
    errors = [e.message for e in Draft202012Validator(schema).iter_errors(payload)]
    if not errors:
        errors = validate(payload["documents"], payload["questions"], full=full)
    if errors:
        return dict(structural_valid=False, errors=errors, lexical_findings=None, benchmark_approved=False)
    findings = {
        "documents": audit(payload["documents"], id_key="document_id", text_key="text", threshold=threshold),
        "questions": audit(payload["questions"], id_key="question_id", text_key="question", threshold=threshold),
    }
    return dict(structural_valid=True, errors=[], lexical_findings=findings, benchmark_approved=False)

def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--full", action="store_true")
    args = parser.parse_args()
    report = inspect_manifest(json.loads(args.manifest.read_text(encoding="utf-8")), full=args.full)
    print(json.dumps(report, indent=2))
    return 0 if report["structural_valid"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
