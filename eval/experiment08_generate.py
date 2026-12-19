"""Generate exploratory synthetic development/calibration fixtures only."""
import argparse
import json
from pathlib import Path
from eval.experiment08_manifest import digest, validate

def generate():
    documents, questions = [], []
    for split, count in (("development", 300), ("calibration", 200)):
        for i in range(count):
            key = f"{split}-{i:04d}"
            # Deliberately simple smoke-test templates, not independent benchmark families.
            entity = f"Fictional {split} service {i:04d}"
            days = 10 + i % 71
            text = f"{entity} requires a review every {days} days."
            doc = dict(document_id=key, family_id=key, split=split, text=text, sha256=digest(text))
            documents.append(doc)
            positive = i % 2 == 0
            if split == "development":
                question = f"How often is {entity} reviewed?" if positive else f"Who approves changes to {entity}?"
            else:
                question = f"What review interval applies to {entity}?" if positive else f"Which person authorizes modifications to {entity}?"
            questions.append(dict(question_id=key, split=split,
                category="direct" if positive else "missing",
                template_family_id=f"{split}-{'direct' if positive else 'missing'}",
                question=question, answerable=positive,
                expected_response_state="ANSWERED" if positive else "INSUFFICIENT_EVIDENCE",
                acceptable_gold_evidence_sets=[[dict(document_id=key,start=0,end=len(text),text=text)]] if positive else [],
                reviewer_status="synthetic_unreviewed"))
    errors = validate(documents, questions)
    if errors:
        raise ValueError(errors)
    return {"status":"exploratory_smoke_fixture_only", "documents":documents,"questions":questions}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    payload = json.dumps(generate(), sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    with args.output.open("x", encoding="utf-8") as f:
        f.write(payload)
    print("SHA-256:", digest(payload))

if __name__ == "__main__":
    main()
