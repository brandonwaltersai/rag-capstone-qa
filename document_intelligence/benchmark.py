"""Run a synthetic, relevance-labeled retrieval benchmark without generation."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
from statistics import mean
from tempfile import TemporaryDirectory
from time import perf_counter

from .ingest import extract_text
from .retrieval import HashingEncoder, LocalSentenceEncoder
from .store import DocumentStore


def score_case(ranked: list[str], relevant: list[str], k: int) -> dict:
    if k < 1 or len(ranked) > k or len(set(ranked)) != len(ranked):
        raise ValueError("Require unique ranked results, at most k")
    gold = set(relevant)
    if not gold:
        return {"negative_retrieval": bool(ranked)}
    hits = len(set(ranked) & gold)
    first = next((i for i, value in enumerate(ranked, 1) if value in gold), None)
    return {
        "precision_at_k": hits / k,
        "recall_at_k": hits / len(gold),
        "reciprocal_rank": 1 / first if first else 0.0,
        "hit": bool(hits),
    }


def validate_fixture(fixture):
    docs = fixture["documents"]
    questions = fixture["questions"]
    ids = {d["id"] for d in docs}
    if len(ids) != len(docs) or len({q["id"] for q in questions}) != len(questions):
        raise ValueError("Duplicate document or question identifiers")
    if (
        not docs
        or not questions
        or not any(q["relevant"] for q in questions)
        or all(q["relevant"] for q in questions)
    ):
        raise ValueError("Fixture requires documents, positives and negatives")
    for question in questions:
        labels = question["relevant"]
        if not set(labels) <= ids or len(labels) != len(set(labels)):
            raise ValueError("Invalid relevance labels")


def run(fixture_path: Path, provider=None, k=3, threshold=0.35, model_id=None):
    if not 1 <= k <= 10 or not 0 < threshold <= 1:
        raise ValueError("Invalid k or similarity threshold")
    raw = fixture_path.read_bytes()
    fixture = json.loads(raw)
    validate_fixture(fixture)
    modes = ("lexical", "vector", "hybrid") if provider is not None else ("lexical",)
    results = {}
    with TemporaryDirectory() as directory:
        store = DocumentStore(Path(directory), "benchmark")
        for doc in fixture["documents"]:
            # Stable benchmark labels are document titles; one passage per document.
            added = store.add(doc["id"], "synthetic", extract_text(doc["text"]))
            if added["chunk_count"] != 1:
                raise ValueError("Benchmark requires exactly one passage per document")
        for mode in modes:
            cases = []
            for question in fixture["questions"]:
                started = perf_counter()
                ranked = store.search(question["query"], k, mode, provider, threshold)
                elapsed = (perf_counter() - started) * 1000
                ids = [p["title"] for p in ranked]
                cases.append(
                    {
                        "id": question["id"],
                        "relevant": question["relevant"],
                        "ranked": ids,
                        **score_case(ids, question["relevant"], k),
                        "latency_ms": round(elapsed, 3),
                    }
                )
            positives = [c for c in cases if c["relevant"]]
            negatives = [c for c in cases if not c["relevant"]]
            results[mode] = {
                "precision_at_k": mean(c["precision_at_k"] for c in positives),
                "recall_at_k": mean(c["recall_at_k"] for c in positives),
                "mrr_at_k": mean(c["reciprocal_rank"] for c in positives),
                "hit_rate_at_k": mean(c["hit"] for c in positives),
                "negative_retrieval_rate": mean(c["negative_retrieval"] for c in negatives),
                "mean_latency_ms": round(mean(c["latency_ms"] for c in cases), 3),
                "cases": cases,
            }
    return {
        "fixture_version": fixture["version"],
        "fixture_sha256": sha256(raw).hexdigest(),
        "python": platform.python_version(),
        "k": k,
        "min_similarity": threshold,
        "document_count": len(fixture["documents"]),
        "positive_count": sum(bool(q["relevant"]) for q in fixture["questions"]),
        "negative_count": sum(not q["relevant"] for q in fixture["questions"]),
        "encoder": provider.name if provider is not None else None,
        "operator_supplied_model_id": model_id,
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--fixture", type=Path, default=Path("eval/document_intelligence/fixtures.json")
    )
    parser.add_argument(
        "--backend", choices=("hashing", "lexical", "sentence-transformers"), default="hashing"
    )
    parser.add_argument("--model-path", type=Path)
    parser.add_argument(
        "--model-id", help="Operator-supplied model version or digest for recorded provenance"
    )
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--threshold", type=float, default=0.35)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.backend == "sentence-transformers":
        if not args.model_path or not args.model_id:
            parser.error("Learned retrieval requires --model-path and --model-id")
        provider = LocalSentenceEncoder(args.model_path)
    else:
        if args.model_path or args.model_id:
            parser.error("Model arguments are only used with sentence-transformers")
        provider = HashingEncoder() if args.backend == "hashing" else None
    report = json.dumps(
        run(args.fixture, provider, args.k, args.threshold, args.model_id), indent=2
    )
    if args.output:
        args.output.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()
