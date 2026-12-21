"""Build and compare reviewer spreadsheets for the Experiment 08 manifest contract.

Reviewers fill in documents.csv, questions.csv and evidence.csv. This module adds
hashes and offsets, then applies the existing validators. A valid manifest is not
an approved benchmark.
"""
import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path

from document_intelligence.generation import MAX_CLAIMS, quote_units
from document_intelligence.ingest import InvalidDocument, chunk_sections, extract_text
from eval.experiment08_manifest import POSITIVE, digest
from eval.experiment08_pipeline import inspect_manifest
from eval.experiment11_qualification import preflight

COLUMNS = {
    "documents": ("document_id", "family_id", "split", "text", "reviewer_status"),
    "questions": ("question_id", "split", "category", "template_family_id", "question",
                  "rationale", "reviewer_status"),
    "evidence": ("question_id", "set_number", "document_id", "sentence"),
}


def _rows(directory, name):
    path = Path(directory) / f"{name}.csv"
    # utf-8-sig accepts files saved by Excel as "CSV UTF-8".
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != COLUMNS[name]:
            raise ValueError(f"{path.name}: columns must be {', '.join(COLUMNS[name])}")
        rows = []
        for number, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"{path.name} row {number}: wrong number of cells")
            row = {key: value.strip() for key, value in row.items()}
            if any(row.values()):
                rows.append(row)
    return rows


def _sentences(text):
    """Sentences the application can return, after its own chunking."""
    return {unit for chunk in chunk_sections(extract_text(text)) for unit in quote_units(chunk.text)}


def build(directory):
    """Return (manifest, errors). Errors name the row a reviewer has to fix."""
    documents, questions, evidence = (_rows(directory, name) for name in COLUMNS)
    errors = [] if documents and questions else ["add at least one document and one question"]
    texts = {}
    for document in documents:
        document["sha256"] = digest(document["text"])
        try:
            texts[document["document_id"]] = (document["text"], _sentences(document["text"]))
        except InvalidDocument:
            errors.append(f"document {document['document_id']}: text is empty or unsupported")
    known = {question["question_id"] for question in questions}
    groups = {}
    for item in evidence:
        key, source, sentence = item["question_id"], item["document_id"], item["sentence"]
        if key not in known:
            errors.append(f"evidence for unknown question: {key}")
            continue
        if source not in texts:
            errors.append(f"question {key}: unknown document {source}")
            continue
        text, sentences = texts[source]
        if sentence not in sentences:
            errors.append(f"question {key}: evidence is not one complete sentence of {source}")
        elif text.count(sentence) != 1:
            errors.append(f"question {key}: evidence sentence appears more than once in {source}")
        else:
            start = text.index(sentence)
            groups.setdefault(key, {}).setdefault(item["set_number"], []).append(
                dict(document_id=source, start=start, end=start + len(sentence), text=sentence))
    for question in questions:
        key, category = question["question_id"], question["category"]
        sets = list(groups.get(key, {}).values())
        for spans in sets:
            identities = {(span["document_id"], span["start"]) for span in spans}
            if len(identities) != len(spans) or len(spans) > MAX_CLAIMS:
                errors.append(f"question {key}: a set needs 1 to {MAX_CLAIMS} different sentences")
            if category == "multi_evidence" and len(spans) < 2:
                errors.append(f"question {key}: multi_evidence needs at least two sentences")
            if category == "cross_document" and len({span["document_id"] for span in spans}) < 2:
                errors.append(f"question {key}: cross_document needs at least two documents")
        if not question["rationale"]:
            errors.append(f"question {key}: rationale missing")
        question.update(answerable=category in POSITIVE, acceptable_gold_evidence_sets=sets,
                        expected_response_state="ANSWERED" if category in POSITIVE else
                        "CONTRADICTORY_EVIDENCE" if category == "contradiction" else "INSUFFICIENT_EVIDENCE")
    manifest = dict(status="reviewer_submission_not_approved", documents=documents, questions=questions)
    errors += inspect_manifest(manifest)["errors"]
    return manifest, errors


def compare(first, second):
    """Agreement between two independently labeled copies, before adjudication."""
    loaded = []
    for directory in (first, second):
        manifest, errors = build(directory)
        if errors:
            raise ValueError(f"{directory}: " + "; ".join(errors))
        loaded.append(manifest)
    documents = [{d["document_id"]: d["text"] for d in m["documents"]} for m in loaded]
    left, right = ({q["question_id"]: q for q in m["questions"]} for m in loaded)
    if documents[0] != documents[1] or {k: q["question"] for k, q in left.items()} != {
            k: q["question"] for k, q in right.items()}:
        raise ValueError("Both copies must contain the same documents and questions")

    def gold(question):
        return {frozenset((s["document_id"], s["start"], s["end"]) for s in spans)
                for spans in question["acceptable_gold_evidence_sets"]}
    both = [k for k in left if left[k]["answerable"] and right[k]["answerable"]]
    same = {"answerable": [k for k in left if left[k]["answerable"] == right[k]["answerable"]],
            "category": [k for k in left if left[k]["category"] == right[k]["category"]],
            "evidence": [k for k in both if gold(left[k]) == gold(right[k])]}
    totals = {"answerable": len(left), "category": len(left), "evidence": len(both)}
    return {name: dict(agreed=len(ids), total=totals[name],
                       disagreements=sorted(set(both if name == "evidence" else left) - set(ids)))
            for name, ids in same.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("build", help="check spreadsheets and write a manifest")
    command.add_argument("directory", type=Path)
    command.add_argument("--output", type=Path, help="new manifest file; omit to check only")
    command.add_argument("--full", action="store_true", help="also require the full 1,000-question contract")
    command = commands.add_parser("compare", help="report agreement between two reviewers")
    command.add_argument("first", type=Path)
    command.add_argument("second", type=Path)
    args = parser.parse_args()
    try:
        if args.command == "compare":
            print(json.dumps(compare(args.first, args.second), indent=2))
            return 0
        manifest, errors = build(args.directory)
        if args.full and not errors:
            errors = preflight(manifest)["errors"]
        if errors:
            print("\n".join(errors), file=sys.stderr)
            return 1
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print("Questions by category:", dict(Counter(q["category"] for q in manifest["questions"])))
    # Same formula as experiment08_runner, so a result can be matched to this manifest.
    print("Manifest SHA-256:", digest(json.dumps(manifest, sort_keys=True)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
