"""Evaluate explicit hypotheses against retrieved evidence; never release answers."""
from eval.experiment09_rerank import rerank
from eval.experiment09_semantic import validate_scores
from eval.experiment09_gate import decide

def assess(question, hypothesis, passages, ranker, nli, *, relevance_min, sufficiency_min, contradiction_min, rank_threshold):
    try:
        ranked=rerank(question,passages,ranker,threshold=rank_threshold)
        if not ranked:
            return {"state":"INSUFFICIENT_EVIDENCE","evidence":[]}
        # A rank threshold is a raw model score, not a probability.
        # Assess joint support and individual conflicting evidence.
        selected=[x["passage"] for x in ranked]
        joint=validate_scores(nli.score("\n".join(p["text"] for p in selected),hypothesis))
        individual=[validate_scores(nli.score(p["text"],hypothesis)) for p in selected]
        state=decide(1.0,joint["entailment"],max([joint["contradiction"]]+[x["contradiction"] for x in individual]),relevance_min=relevance_min,sufficiency_min=sufficiency_min,contradiction_min=contradiction_min)
        return {"state":state,"evidence":selected if state=="ELIGIBLE_FOR_SELECTION" else []}
    except Exception:
        return {"state":"SYSTEM_ERROR","evidence":[]}
