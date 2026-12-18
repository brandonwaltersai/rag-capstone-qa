"""Run an unassisted evaluation with versioned, non-overwriting artifacts."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from eval.scoring import SCORING_VERSION, select_cases, score_case, summarize

def run(max_rows=120, seed=42):
    import pandas as pd
    from src import config, data_prep
    from src.indexing import build_or_load_index
    from src.pipeline import answer_query

    kb_csv = utt_csv = None
    if not config.KB_CLEAN_PATH.exists() or not config.EVAL_PROMPTS_PATH.exists():
        kb_csv, utt_csv = data_prep.fetch_raw_csvs()
    kb = data_prep.load_or_build_kb(kb_csv)
    if not config.EVAL_PROMPTS_PATH.exists():
        data_prep.build_eval_prompts(utt_csv)
    eval_df = pd.read_csv(config.EVAL_PROMPTS_PATH, keep_default_na=False)
    selected = select_cases(eval_df.to_dict("records"), max_rows, seed)
    index = build_or_load_index(kb)
    records = []
    for case in selected:
        # Gold lane/type are used solely for scoring, never supplied to the router.
        out = answer_query(str(case["utterance_text"]), kb, index)
        records.append(score_case(case, out))
    frame = pd.DataFrame(records)
    summary = summarize(records)
    summary.update(latency_mean_s=float(frame.latency_s.mean()),
                   latency_p95_s=float(frame.latency_s.quantile(.95)))
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    run_dir = config.LOG_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    manifest = {
        "run_id": run_id, "scoring_version": SCORING_VERSION, "seed": seed,
        "max_rows": max_rows, "generation_model": config.GEN_MODEL,
        "embedding_model": config.EMBED_MODEL, "lane_mode": "unassisted",
        "top_k": config.TOPK_DEFAULT, "threshold": config.ESCALATION_THRESHOLD,
        "evaluation_sha256": hashlib.sha256(config.EVAL_PROMPTS_PATH.read_bytes()).hexdigest(),
        "knowledge_base_sha256": hashlib.sha256(config.KB_CLEAN_PATH.read_bytes()).hexdigest(),
        "selected_prompt_ids": [r["prompt_id"] for r in selected],
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    (run_dir / "kpi_summary.json").write_text(json.dumps(summary, indent=2))
    pd.DataFrame([summary]).to_csv(run_dir / "kpi_summary.csv", index=False)
    frame.to_csv(run_dir / "eval_results.csv", index=False)
    print(run_dir)
    print(json.dumps(summary, indent=2))
    return pd.DataFrame([summary])

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-rows", type=int, default=120)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    run(args.max_rows, args.seed)
