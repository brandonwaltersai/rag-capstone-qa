"""Preregistered experiment on disjoint, synthetic development and held-out corpora."""

import argparse
import json
import os
import platform
import resource
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from . import answer_benchmark
from .generation import SYSTEM_PROMPT
from .learned_benchmark import MAX_INPUT_TOKENS, MAX_NEW_TOKENS, LocalTransformersProposal
from .model_manifest import verify_model
from .retrieval import LocalSentenceEncoder
from .unit_selection import UNIT_PROMPT, LexicalUnitBaseline, UnitSelectionProvider

ROOT = Path("eval/document_intelligence/unit-selection")
SPLITS = {
    "development": (
        "7c12d7bca5b42058a042aa3159d9a778fa52c4178aa8bc59d2cf1ba74b266451",
        "c78336e5914d4d38b1ad19c970f2e0bb1c92ef0cb5bc6689a1d199ba09e7fa5b",
    ),
    "heldout": (
        "8c0ef161bcd139b811f94ece206c29225d7c73076c4fc8c45d4f7472a1abe5d9",
        "57dea9624f10b3e97fba7d418a5f0c04c8c34d0d04d3093b210d898eaec860c4",
    ),
}
ARMS = {
    "lexical-unit": (None, "id"),
    "smol-quote": ("generation", "quote"),
    "smol-unit": ("generation", "id"),
    "qwen-unit": ("generation_qwen", "id"),
}
K = 3
MIN_SIMILARITY = 0.35
UNIT_OUTPUT_TOKENS = 96


def verify_splits():
    results = {}
    for split, (fixture_hash, labels_hash) in SPLITS.items():
        fixture = ROOT / f"{split}-fixture.json"
        labels = ROOT / f"{split}-labels.json"
        if (
            sha256(fixture.read_bytes()).hexdigest() != fixture_hash
            or sha256(labels.read_bytes()).hexdigest() != labels_hash
        ):
            raise ValueError(f"Frozen {split} data changed")
        results[split] = (fixture, labels)
    left, right = (json.loads(results[x][0].read_bytes()) for x in SPLITS)
    if (
        {d["id"] for d in left["documents"]} & {d["id"] for d in right["documents"]}
        or {d["text"] for d in left["documents"]} & {d["text"] for d in right["documents"]}
        or {q["query"] for q in left["questions"]} & {q["query"] for q in right["questions"]}
    ):
        raise ValueError("Development and held-out fixtures overlap")
    return results


def acceptance(metrics):
    """Provisional lab criteria, fixed before the held-out evaluation."""
    checks = {
        "exact_answer_match_at_least_80pct": metrics["exact_answer_match_rate"] >= 0.80,
        "negative_correct_abstention_at_least_75pct": metrics["negative_correct_abstention_rate"]
        >= 0.75,
        "zero_negative_answers": metrics["negative_answer_rate"] == 0,
        "nonzero_claims_and_all_citations_exact": (
            metrics["returned_claim_count"] > 0
            and metrics["citation_id_validity"] == 1
            and metrics["exact_source_unit_rate"] == 1
        ),
        "zero_provider_errors": metrics["provider_error_count"] == 0,
    }
    return {"checks": checks, "all_met": all(checks.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--arm", required=True, choices=ARMS)
    parser.add_argument("--model-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--threads", type=int, choices=(1, 2, 4, 8), default=4)
    args = parser.parse_args()
    splits = verify_splits()
    os.environ.update(
        {
            "HF_HUB_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "TOKENIZERS_PARALLELISM": "false",
        }
    )
    import torch

    torch.set_num_threads(args.threads)
    torch.set_num_interop_threads(1)
    torch.manual_seed(0)
    info = verify_model(args.model_dir / "embedding", "embedding")
    started = perf_counter()
    encoder = LocalSentenceEncoder(args.model_dir / "embedding")
    runtime = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "threads": args.threads,
        "embedding_load_ms": round((perf_counter() - started) * 1000, 3),
        "package_versions": {
            p: version(p)
            for p in (
                "torch",
                "transformers",
                "sentence-transformers",
                "huggingface-hub",
                "safetensors",
                "numpy",
            )
        },
    }
    kind, contract = ARMS[args.arm]
    model_info = verify_model(args.model_dir / kind, kind) if kind else None
    prompt = UNIT_PROMPT if contract == "id" else SYSTEM_PROMPT
    budget = UNIT_OUTPUT_TOKENS if contract == "id" else MAX_NEW_TOKENS
    started = perf_counter()
    backend = (
        LocalTransformersProposal(
            args.model_dir / kind, system_prompt=prompt, max_new_tokens=budget
        )
        if kind
        else LexicalUnitBaseline()
    )
    runtime["generator_load_ms"] = round((perf_counter() - started) * 1000, 3)
    generator = UnitSelectionProvider(backend) if contract == "id" else backend
    args.output_dir.mkdir(parents=True, exist_ok=True)
    # Quote arm is a matched held-out ablation; all unit arms run both splits.
    for split, (fixture, labels) in splits.items():
        if args.arm == "smol-quote" and split == "development":
            continue

        def stats():
            return {
                **(generator.statistics() if contract == "id" else {}),
                **(backend.statistics() if kind else {}),
            }

        before = stats()
        report = answer_benchmark.run(
            fixture,
            labels,
            generator,
            mode="hybrid",
            encoder=encoder,
            k=K,
            threshold=MIN_SIMILARITY,
            model_id=(model_info["repo"] + "@" + model_info["revision"] if kind else backend.name),
            embedding_model_id=info["repo"] + "@" + info["revision"],
            citation_style="stable-short",
        )
        delta = {k: v - before.get(k, 0) for k, v in stats().items()}
        payload = {
            "experiment_version": "source-unit-selection-v1",
            "arm": args.arm,
            "split": split,
            "model": model_info,
            "embedding": info,
            "runtime": runtime,
            "contract": contract,
            "prompt_sha256": sha256(prompt.encode()).hexdigest() if kind else None,
            "decoding": "greedy-float32" if kind else "deterministic-token-overlap",
            "max_input_tokens": MAX_INPUT_TOKENS if kind else None,
            "max_new_tokens": budget if kind else None,
            "statistics": delta,
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "acceptance": acceptance(report["metrics"]) if split == "heldout" else None,
            "evaluation": report,
        }
        path = args.output_dir / f"{args.arm}-{split}.json"
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        print(
            "UNIT_EXPERIMENT",
            args.arm,
            split,
            json.dumps(report["metrics"]),
            json.dumps(delta),
            "acceptance",
            json.dumps(payload["acceptance"]),
            flush=True,
        )
        if report["metrics"]["provider_error_count"]:
            raise SystemExit("Provider error: incomplete experiment")


if __name__ == "__main__":
    main()
