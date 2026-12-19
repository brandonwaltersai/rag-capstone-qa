"""Aggregate case scores; undefined ratios are None, never zero."""
from eval.experiment08_scoring import score

def aggregate(questions, responses):
    ids = [q["question_id"] for q in questions]
    if len(set(ids)) != len(ids) or set(ids) != set(responses):
        raise ValueError("response IDs must match unique question IDs")
    rows = [(q, score(q, responses[q["question_id"]])) for q in questions]
    n = len(rows)
    pos = sum(q["answerable"] for q, _ in rows)
    neg = n - pos
    counts = {k: sum(s[k] for _, s in rows) for k in
              ("answered", "exact", "false_answer", "correct_abstention", "system_error", "security_rejection")}
    def ratio(a,b):
        return a/b if b else None
    return dict(total=n, positive=pos, negative=neg, **counts,
        exact_accuracy=ratio(counts["exact"],pos),
        abstention_accuracy=ratio(counts["correct_abstention"],neg),
        false_answer_rate=ratio(counts["false_answer"],neg),
        coverage=ratio(counts["answered"],n),
        answerable_coverage=ratio(sum(q["answerable"] and s["answered"] for q,s in rows),pos),
        selective_risk=ratio(counts["answered"]-counts["exact"],counts["answered"]))
