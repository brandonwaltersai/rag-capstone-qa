"""Evaluate captured responses, not live inference."""
import argparse
import json
from pathlib import Path
from eval.experiment08_pipeline import inspect_manifest
from eval.experiment08_metrics import aggregate
from eval.experiment08_manifest import digest

def evaluate(manifest, responses):
    audit = inspect_manifest(manifest)
    if not audit["structural_valid"]:
        raise ValueError("invalid manifest")
    if not isinstance(responses, dict):
        raise ValueError("responses must be keyed by question ID")
    states = {"ANSWERED","INSUFFICIENT_EVIDENCE","CONTRADICTORY_EVIDENCE","SYSTEM_ERROR","SECURITY_REJECTION"}
    for response in responses.values():
        if not isinstance(response, dict) or response.get("state") not in states or not isinstance(response.get("evidence"), list):
            raise ValueError("invalid response envelope")
        if response["state"] != "ANSWERED" and response["evidence"]:
            raise ValueError("non-answer response contains evidence")
    return dict(status="exploratory_response_evaluation", benchmark_approved=False,
                manifest_sha256=digest(json.dumps(manifest,sort_keys=True)),
                responses_sha256=digest(json.dumps(responses,sort_keys=True)),
                metrics=aggregate(manifest["questions"],responses))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path)
    p.add_argument("responses",type=Path)
    args=p.parse_args()
    print(json.dumps(evaluate(json.loads(args.manifest.read_text(encoding="utf-8")),
                              json.loads(args.responses.read_text(encoding="utf-8"))),indent=2))
if __name__=="__main__":
    main()
