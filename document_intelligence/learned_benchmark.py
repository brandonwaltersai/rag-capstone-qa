"""Reproduce the pinned CPU-only MiniLM/SmolLM2 synthetic experiments.

This is an evaluation-only Transformers adapter; it is not a new production
API backend. No external inference, tools, model downloads or private data.
"""

import argparse
import json
import os
import platform
import resource
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from time import perf_counter

from . import answer_benchmark, benchmark
from .generation import MAX_MODEL_CONTEXT_CHARS, SYSTEM_PROMPT, GenerationUnavailable
from .model_manifest import verify_model
from .retrieval import HashingEncoder, LocalSentenceEncoder

FIXTURE = Path("eval/document_intelligence/fixtures.json")
LABELS = Path("eval/document_intelligence/answer_labels.json")
FIXTURE_SHA256 = "cdb49a19e420a0c77f409ad479f14a6eb2151d3739e9ee52954fb0acddd863ca"
LABELS_SHA256 = "d43e8c0e45fccfdf833277a23d06d17e020977d551c2fbcba96b894dd6266814"
K = 3
THRESHOLD = 0.35
MAX_INPUT_TOKENS = 2048
MAX_NEW_TOKENS = 256


class LocalTransformersProposal:
    """Ask a verified local causal model using the same strict quote prompt."""

    name = "transformers-cpu-greedy-experiment"

    def __init__(self, model_path, *, system_prompt=SYSTEM_PROMPT, max_new_tokens=MAX_NEW_TOKENS):
        if not 1 <= max_new_tokens <= MAX_NEW_TOKENS:
            raise ValueError("Invalid generation token budget")
        self.system_prompt = system_prompt
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig

        self.torch = torch
        self.tokenizer = AutoTokenizer.from_pretrained(
            str(model_path), local_files_only=True, trust_remote_code=False
        )
        self.model = (
            AutoModelForCausalLM.from_pretrained(
                str(model_path),
                local_files_only=True,
                trust_remote_code=False,
                use_safetensors=True,
                torch_dtype=torch.float32,
            )
            .to("cpu")
            .eval()
        )
        eos = self.model.generation_config.eos_token_id
        self.eos_ids = {eos} if isinstance(eos, int) else set(eos or [])
        if not self.eos_ids:
            raise ValueError("Missing model EOS token")
        self.config = GenerationConfig(
            do_sample=False,
            max_new_tokens=max_new_tokens,
            pad_token_id=self.tokenizer.pad_token_id
            if self.tokenizer.pad_token_id is not None
            else min(self.eos_ids),
            eos_token_id=eos,
            use_cache=True,
        )
        self.calls = 0
        self.truncated = 0
        self.generated_tokens = 0

    def propose(self, question, evidence):
        context = json.dumps({"question": question, "sources": evidence}, ensure_ascii=False)
        if len(context) > MAX_MODEL_CONTEXT_CHARS:
            raise GenerationUnavailable("Context too large")
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": context},
        ]
        inputs = self.tokenizer.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_tensors="pt",
            return_dict=True,
        )
        input_length = inputs["input_ids"].shape[-1]
        if input_length > MAX_INPUT_TOKENS:
            raise GenerationUnavailable("Token limit exceeded")
        self.calls += 1
        with self.torch.inference_mode():
            generated = self.model.generate(**inputs, generation_config=self.config)
        ids = generated[0, input_length:].tolist()
        self.generated_tokens += len(ids)
        if not ids or ids[-1] not in self.eos_ids:
            self.truncated += 1
            # A truncated or incomplete proposal is not a successful answer
            # or abstention; the existing gate rejects the empty proposal.
            return ""
        return self.tokenizer.decode(ids, skip_special_tokens=True)

    def statistics(self):
        return {
            "calls": self.calls,
            "incomplete_proposals": self.truncated,
            "generated_tokens": self.generated_tokens,
        }


def save(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--threads", type=int, default=4, choices=(1, 2, 4, 8))
    parser.add_argument("--phase", choices=("all", "retrieval", "answer"), default="all")
    args = parser.parse_args()
    if sha256(FIXTURE.read_bytes()).hexdigest() != FIXTURE_SHA256:
        raise ValueError("Frozen fixture changed")
    if sha256(LABELS.read_bytes()).hexdigest() != LABELS_SHA256:
        raise ValueError("Frozen answer labels changed")
    # Set offline settings BEFORE loading package clients.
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
    args.output_dir.mkdir(parents=True, exist_ok=True)
    embedding_info = verify_model(args.model_dir / "embedding", "embedding")
    embedding_id = embedding_info["repo"] + "@" + embedding_info["revision"]
    start = perf_counter()
    encoder = LocalSentenceEncoder(args.model_dir / "embedding")
    embedding_load_ms = (perf_counter() - start) * 1000
    runtime = {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "threads": args.threads,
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
        "embedding_load_ms": round(embedding_load_ms, 3),
    }
    if args.phase in {"all", "retrieval"}:
        baseline = benchmark.run(FIXTURE, HashingEncoder(), K, THRESHOLD)
        learned = benchmark.run(FIXTURE, encoder, K, THRESHOLD, embedding_id)
        retrieval = {
            "embedding": embedding_info,
            "runtime": runtime,
            "baseline": baseline,
            "learned": learned,
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        }
        save(args.output_dir / "learned-retrieval.json", retrieval)
        for label, report in (("hashing", baseline), ("learned", learned)):
            for mode, metrics in report["results"].items():
                print(
                    "RETRIEVAL",
                    label,
                    mode,
                    json.dumps({k: v for k, v in metrics.items() if k != "cases"}),
                    flush=True,
                )
    if args.phase in {"all", "answer"}:
        generation_info = verify_model(args.model_dir / "generation", "generation")
        generation_id = generation_info["repo"] + "@" + generation_info["revision"]
        start = perf_counter()
        generator = LocalTransformersProposal(args.model_dir / "generation")
        runtime = dict(runtime, generation_load_ms=round((perf_counter() - start) * 1000, 3))
        for mode in ("lexical", "hybrid"):
            before = generator.statistics()
            report = answer_benchmark.run(
                FIXTURE,
                LABELS,
                generator,
                mode=mode,
                encoder=encoder if mode == "hybrid" else None,
                k=K,
                threshold=THRESHOLD,
                model_id=generation_id,
                embedding_model_id=embedding_id if mode == "hybrid" else None,
                citation_style="stable-short",
            )
            stats = {k: v - before[k] for k, v in generator.statistics().items()}
            output = {
                "generation": generation_info,
                "embedding": embedding_info if mode == "hybrid" else None,
                "runtime": runtime,
                "max_input_tokens": MAX_INPUT_TOKENS,
                "max_new_tokens": MAX_NEW_TOKENS,
                "decoding": "greedy-float32",
                "prompt_sha256": sha256(SYSTEM_PROMPT.encode()).hexdigest(),
                "generation_statistics": stats,
                "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "evaluation": report,
            }
            save(args.output_dir / f"learned-answer-{mode}.json", output)
            print("ANSWER", mode, json.dumps(report["metrics"]), json.dumps(stats), flush=True)
            if report["metrics"]["provider_error_count"]:
                raise SystemExit("Provider errors; answer experiment incomplete")


if __name__ == "__main__":
    main()
