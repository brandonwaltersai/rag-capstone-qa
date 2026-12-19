"""Offline structural validation for Experiment 08 manifests (draft)."""
import hashlib
import re
from collections import Counter

SPLITS = {"development": 300, "calibration": 200, "test": 500}
TEST_CATEGORIES = {"direct": 100, "multi_evidence": 60, "cross_document": 40,
                   "missing": 100, "misleading": 80, "contradiction": 60, "ambiguity": 60}
POSITIVE = {"direct", "multi_evidence", "cross_document"}

def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def normalize(text):
    return " ".join(re.findall(r"\w+", text.casefold()))

def validate(documents, questions, *, full=False):
    """Return errors; full=True enforces counts, not independent review or custody."""
    errors = []
    docs = {}
    families = {}
    templates = {}
    texts = {}
    seen = set()
    counts = Counter()
    categories = Counter()
    def bind(index, key, split, label):
        if key in index and index[key] != split:
            errors.append(f"cross-split {label}: {key}")
        index[key] = split
    for d in documents:
        key = d["document_id"]
        if key in docs:
            errors.append(f"duplicate document: {key}")
        docs[key] = d
        if d["split"] not in SPLITS:
            errors.append(f"invalid document split: {key}")
        if not d["text"].strip() or digest(d["text"]) != d["sha256"]:
            errors.append(f"invalid document hash/text: {key}")
        bind(families, d["family_id"], d["split"], "document family")
        bind(texts, normalize(d["text"]), d["split"], "document text")
    for q in questions:
        key, split, cat = q["question_id"], q["split"], q["category"]
        if key in seen:
            errors.append(f"duplicate question: {key}")
        seen.add(key)
        counts[split] += 1
        if split not in SPLITS or cat not in TEST_CATEGORIES:
            errors.append(f"invalid split/category: {key}")
        if split == "test":
            categories[cat] += 1
        bind(templates, q["template_family_id"], split, "template family")
        bind(texts, normalize(q["question"]), split, "normalized text")
        if not q["question"].strip():
            errors.append(f"empty question: {key}")
        positive = cat in POSITIVE
        sets = q["acceptable_gold_evidence_sets"]
        if q["answerable"] is not positive or bool(sets) != positive:
            errors.append(f"inconsistent gold label: {key}")
        expected = "ANSWERED" if positive else ("CONTRADICTORY_EVIDENCE" if cat == "contradiction" else "INSUFFICIENT_EVIDENCE")
        if q["expected_response_state"] != expected:
            errors.append(f"invalid expected state: {key}")
        for group in sets:
            if not group:
                errors.append(f"empty gold set: {key}")
            for span in group:
                d = docs.get(span["document_id"])
                if d is None or d["split"] != split:
                    errors.append(f"missing/cross-split evidence: {key}")
                    continue
                a, b = span["start"], span["end"]
                if not (type(a) is int and type(b) is int and 0 <= a < b <= len(d["text"])) or d["text"][a:b] != span["text"] or not span["text"].strip():
                    errors.append(f"invalid source span: {key}")
    if full and (counts != SPLITS or categories != TEST_CATEGORIES):
        errors.append("benchmark counts do not match contract")
    return errors
