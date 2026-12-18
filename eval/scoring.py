"""Provider-independent evaluation helpers; no model calls or secrets."""
from collections import defaultdict, deque
import random

SCORING_VERSION = "2.0"

def select_cases(rows, max_rows=120, seed=42):
    """Reserve all expected escalation cases, then balance answers across lanes."""
    rows = list(rows)
    if max_rows <= 0:
        raise ValueError("max_rows must be positive")
    if not rows:
        raise ValueError("evaluation set is empty")
    if len({str(row["prompt_id"]) for row in rows}) != len(rows):
        raise ValueError("prompt IDs must be unique")
    rng = random.Random(seed)
    negatives = [r for r in rows if r["expected_type"] == "ESCALATE"]
    if len(negatives) > max_rows:
        raise ValueError("row budget cannot accommodate all escalation cases")
    groups = defaultdict(list)
    for row in rows:
        if row["expected_type"] == "ANSWER":
            groups[str(row["lane"])].append(row)
        elif row["expected_type"] != "ESCALATE":
            raise ValueError("expected_type must be ANSWER or ESCALATE")
    queues = []
    for lane in sorted(groups):
        candidates = sorted(groups[lane], key=lambda r: str(r["prompt_id"]))
        rng.shuffle(candidates)
        queues.append(deque(candidates))
    selected = sorted(negatives, key=lambda r: str(r["prompt_id"]))
    while len(selected) < max_rows and any(queues):
        for queue in queues:
            if queue and len(selected) < max_rows:
                selected.append(queue.popleft())
    rng.shuffle(selected)
    return selected

def _ids(value):
    if isinstance(value, str):
        return {part.strip() for part in value.split(",") if part.strip()}
    return {str(part) for part in (value or []) if str(part).strip()}

def score_case(case, output):
    """Never use citation membership or retrieval presence as relevance/correctness."""
    retrieved = {str(hit["KB_ID"]) for hit in output.get("retrieved", [])}
    cited = _ids(output.get("citations"))
    expected = case["expected_type"]
    actual = output.get("type")
    expected_reason = str(case.get("expected_reason") or "").strip().lower()
    reason = str(output.get("reason") or "").strip().lower()
    gold = _ids(case.get("expected_kb_ids"))
    return {
        "prompt_id": case["prompt_id"],
        "expected_type": expected,
        "expected_reason": expected_reason,
        "lane_expected": case.get("lane", ""),
        "lane_actual": output.get("lane") or "",
        "type": actual,
        "reason": reason,
        "has_retrieved": bool(retrieved),
        "citation_valid": bool(cited) and cited <= retrieved if actual == "ANSWER" else None,
        "gold_retrieval_hit": bool(gold & retrieved) if expected == "ANSWER" and gold else None,
        "outcome_correct": actual == expected and (expected != "ESCALATE" or not expected_reason or reason == expected_reason),
        "latency_s": float(output["latency_s"]),
    }

def summarize(records):
    records = list(records)
    if not records:
        raise ValueError("no evaluation results")
    def rate(values):
        vals = [v for v in values if v is not None]
        return sum(bool(v) for v in vals) / len(vals) if vals else None
    answers = [r for r in records if r["type"] == "ANSWER"]
    expected_answers = [r for r in records if r["expected_type"] == "ANSWER"]
    expected_escalations = [r for r in records if r["expected_type"] == "ESCALATE"]
    return {
        "scoring_version": SCORING_VERSION,
        "eval_rows": len(records),
        "answer_count": len(answers),
        "escalate_count": sum(r["type"] == "ESCALATE" for r in records),
        "citation_validity_rate": rate(r["citation_valid"] for r in answers),
        "retrieval_presence_rate": rate(r["has_retrieved"] for r in expected_answers),
        "gold_labeled_answer_cases": sum(r["gold_retrieval_hit"] is not None for r in expected_answers),
        "gold_retrieval_hit_rate": rate(r["gold_retrieval_hit"] for r in expected_answers),
        "answer_correctness_rate": None,  # requires independently labeled answer evaluation
        "evidence_entailment_rate": None,  # requires claim-level evidence assessment
        "outcome_reason_accuracy": rate(r["outcome_correct"] for r in records),
        "escalation_recall": rate(r["type"] == "ESCALATE" for r in expected_escalations),
        "unexpected_escalation_rate": rate(r["type"] == "ESCALATE" for r in expected_answers),
    }
