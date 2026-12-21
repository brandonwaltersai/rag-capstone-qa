"""Experimental caller-supplied context; not automatic entity resolution."""
from eval.experiment09_pipeline import assess
from eval.experiment09_semantic import validate_scores
from eval.experiment09_provenance import verify

def assess_context(question,hypothesis,passages,ranker,nli,sources,*,scopes=None,linked_claims=None,**thresholds):
    try:
        if scopes is not None:
            if not isinstance(scopes,list) or not scopes or any(not isinstance(s,str) or not s.strip() for s in scopes):
                raise ValueError("Invalid scope metadata")
            if len(set(scopes))>1:
                return {"state":"INSUFFICIENT_EVIDENCE","evidence":[]}
        if linked_claims is None:
            return verify(assess(question,hypothesis,passages,ranker,nli,**thresholds),sources)
        # Explicit dependency graph must cover every candidate; never silently drop conflicts.
        if not 1<=len(passages)<=10 or set(linked_claims)!={p["citation_id"] for p in passages}:
            raise ValueError("Incomplete dependency context")
        individual=[validate_scores(nli.score(p["text"],linked_claims[p["citation_id"]])) for p in passages]
        joint=validate_scores(nli.score("\n".join(p["text"] for p in passages),hypothesis))
        if max([joint["contradiction"]]+[s["contradiction"] for s in individual])>=thresholds["contradiction_min"]:
            return {"state":"CONTRADICTORY_EVIDENCE","evidence":[]}
        if min([joint["entailment"]]+[s["entailment"] for s in individual])<thresholds["sufficiency_min"]:
            return {"state":"INSUFFICIENT_EVIDENCE","evidence":[]}
        return verify({"state":"ELIGIBLE_FOR_SELECTION","evidence":passages},sources)
    except Exception:
        return {"state":"SYSTEM_ERROR","evidence":[]}
