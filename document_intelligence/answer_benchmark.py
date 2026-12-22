"""Evaluate model-assisted source selection against question-specific gold quotes.

Only this evaluator sees the gold labels; the model receives question and
retrieved evidence. No live model result is produced by the unit tests.
"""

import argparse
import json
import platform
from hashlib import sha256
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

from .benchmark import validate_fixture
from .generation import (
    MAX_CLAIMS,
    GenerationUnavailable,
    OllamaProvider,
    answer_question,
    quote_units,
)
from .ingest import extract_text
from .retrieval import HashingEncoder, LocalSentenceEncoder, RetrievalUnavailable
from .store import DocumentStore


def _gold_set(items):
    return {(item["doc"], item["text"]) for item in items}


def score_answer(result: dict, gold: list[dict], evidence: list[dict]) -> dict:
    """Score actual returned claim provenance separately from answer relevance."""
    expected = _gold_set(gold)
    returned = result.get("claims", [])
    actual = {(claim["title"], claim["text"]) for claim in returned}
    lookup = {item["citation_id"]: item for item in evidence}
    valid_citations = sum(claim["citation_id"] in lookup for claim in returned)
    source_units = sum(
        claim["citation_id"] in lookup
        and claim["title"] == lookup[claim["citation_id"]]["title"]
        and claim["text"] in quote_units(lookup[claim["citation_id"]]["text"])
        for claim in returned
    )
    counts = {
        "returned_claims": len(returned),
        "valid_citations": valid_citations,
        "verified_source_units": source_units,
        "answered": result["status"] == "answer",
    }
    if expected:
        gold_retrieved = {(p["title"], unit) for p in evidence for unit in quote_units(p["text"])}
        hits = len(expected & actual)
        counts.update(
            {
                "gold_evidence_retrieved": expected <= gold_retrieved,
                "exact_answer_match": result["status"] == "answer"
                and actual == expected
                and source_units == len(returned)
                and len(returned) == len(expected),
                "gold_unit_recall": hits / len(expected),
                "gold_unit_precision": hits / len(returned) if returned else 0.0,
            }
        )
    else:
        # Provider errors are not counted as successful abstentions.
        counts.update(
            {
                "negative_answer": result["status"] == "answer",
                "correct_abstention": result["status"] == "insufficient_evidence",
            }
        )
    return counts


def run(
    fixture_path: Path,
    label_path: Path,
    generator,
    *,
    mode="lexical",
    encoder=None,
    k=3,
    threshold=0.35,
    model_id=None,
    embedding_model_id=None,
    citation_style="runtime",
):
    if mode not in {"lexical", "vector", "hybrid"} or not 1 <= k <= 10 or not 0 < threshold <= 1:
        raise ValueError("Invalid retrieval configuration")
    if citation_style not in {"runtime", "stable-short"}:
        raise ValueError("Invalid benchmark citation style")
    if mode != "lexical" and encoder is None:
        raise ValueError("Vector/hybrid evaluation requires an encoder")
    raw = fixture_path.read_bytes()
    label_raw = label_path.read_bytes()
    fixture, labels = json.loads(raw), json.loads(label_raw)
    validate_fixture(fixture)
    fixture_digest = sha256(raw).hexdigest()
    if labels["retrieval_fixture_sha256"] != fixture_digest:
        raise ValueError("Answer labels do not match retrieval fixture hash")
    question_labels = labels["required_source_units"]
    if set(question_labels) != {q["id"] for q in fixture["questions"]}:
        raise ValueError("Answer labels must cover every question")
    documents = {doc["id"]: quote_units(doc["text"]) for doc in fixture["documents"]}
    for question in fixture["questions"]:
        gold = question_labels[question["id"]]
        if (
            len(gold) > MAX_CLAIMS
            or len(_gold_set(gold)) != len(gold)
            or {item["doc"] for item in gold} != set(question["relevant"])
            or any(item["text"] not in documents[item["doc"]] for item in gold)
        ):
            raise ValueError("Invalid answer labels")
    cases = []
    with TemporaryDirectory() as directory:
        store = DocumentStore(Path(directory), "answer-benchmark")
        for doc in fixture["documents"]:
            added = store.add(doc["id"], "synthetic", extract_text(doc["text"]))
            if added["chunk_count"] != 1:
                raise ValueError("Benchmark requires one passage per document")
        for question in fixture["questions"]:
            expected = question_labels[question["id"]]
            evidence = []
            started = perf_counter()
            try:
                evidence = store.search(question["query"], k, mode, encoder, threshold)
                if citation_style == "stable-short":
                    # Benchmark-only deterministic aliases, not source labels.
                    # The gate verifies the same request-scoped evidence snapshot.
                    evidence = [dict(p, citation_id=f"E{i}") for i, p in enumerate(evidence, 1)]
                result = answer_question(question["query"], evidence, generator)
            except (GenerationUnavailable, RetrievalUnavailable) as exc:
                result = {"status": "provider_error", "reason": type(exc).__name__, "claims": []}
            cases.append(
                {
                    "id": question["id"],
                    "gold": expected,
                    "retrieved": [p["title"] for p in evidence],
                    "returned": [{"doc": c["title"], "text": c["text"]} for c in result["claims"]],
                    "status": result["status"],
                    "reason": result["reason"],
                    "latency_ms": round((perf_counter() - started) * 1000, 3),
                    **score_answer(result, expected, evidence),
                }
            )
    positives = [c for c in cases if c["gold"]]
    negatives = [c for c in cases if not c["gold"]]
    total_claims = sum(c["returned_claims"] for c in cases)
    return {
        "fixture_version": fixture["version"],
        "fixture_sha256": fixture_digest,
        "answer_label_version": labels["version"],
        "answer_label_sha256": sha256(label_raw).hexdigest(),
        "python": platform.python_version(),
        "generator": generator.name,
        "operator_supplied_generator_id": model_id,
        "retrieval_mode": mode,
        "citation_style": citation_style,
        "encoder": encoder.name if encoder else None,
        "operator_supplied_embedding_model_id": embedding_model_id,
        "k": k,
        "min_similarity": threshold,
        "positive_count": len(positives),
        "negative_count": len(negatives),
        "metrics": {
            "positive_answer_rate": mean(c["answered"] for c in positives),
            "exact_answer_match_rate": mean(c["exact_answer_match"] for c in positives),
            "gold_evidence_retrieval_rate": mean(c["gold_evidence_retrieved"] for c in positives),
            "gold_unit_recall": mean(c["gold_unit_recall"] for c in positives),
            "gold_unit_precision": mean(c["gold_unit_precision"] for c in positives),
            "negative_answer_rate": mean(c["negative_answer"] for c in negatives),
            "negative_correct_abstention_rate": mean(c["correct_abstention"] for c in negatives),
            "verification_rejection_count": sum(
                c["status"] == "verification_failed" for c in cases
            ),
            "provider_error_count": sum(c["status"] == "provider_error" for c in cases),
            "returned_claim_count": total_claims,
            "citation_id_validity": sum(c["valid_citations"] for c in cases) / total_claims
            if total_claims
            else None,
            "exact_source_unit_rate": sum(c["verified_source_units"] for c in cases) / total_claims
            if total_claims
            else None,
            "mean_latency_ms": round(mean(c["latency_ms"] for c in cases), 3),
        },
        "cases": cases,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture", type=Path, default=Path("eval/document_intelligence/fixtures.json")
    )
    parser.add_argument(
        "--labels", type=Path, default=Path("eval/document_intelligence/answer_labels.json")
    )
    parser.add_argument("--model", required=True, help="Preinstalled local Ollama model")
    parser.add_argument(
        "--model-id", required=True, help="Operator-supplied immutable model identity"
    )
    parser.add_argument("--port", type=int, default=11434)
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("--mode", choices=("lexical", "vector", "hybrid"), default="lexical")
    parser.add_argument(
        "--embedding-backend", choices=("none", "hashing", "sentence-transformers"), default="none"
    )
    parser.add_argument("--embedding-model-path", type=Path)
    parser.add_argument("--embedding-model-id")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--threshold", type=float, default=0.35)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.embedding_backend == "sentence-transformers":
        if not args.embedding_model_path or not args.embedding_model_id:
            parser.error("Learned embeddings require a local path and model ID")
        encoder = LocalSentenceEncoder(args.embedding_model_path)
    else:
        if args.embedding_model_path or args.embedding_model_id:
            parser.error("Model path/ID only apply to learned embeddings")
        encoder = HashingEncoder() if args.embedding_backend == "hashing" else None
    generator = OllamaProvider(args.model, args.port, args.timeout)
    report = run(
        args.fixture,
        args.labels,
        generator,
        mode=args.mode,
        encoder=encoder,
        k=args.k,
        threshold=args.threshold,
        model_id=args.model_id,
        embedding_model_id=args.embedding_model_id,
    )
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved report: {args.output}")
    # An all-error run must not look like a successful benchmark.
    if report["metrics"]["provider_error_count"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
