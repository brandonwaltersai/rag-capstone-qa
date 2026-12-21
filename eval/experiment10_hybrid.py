"""Experimental hybrid assessment; never releases answers."""
from eval.experiment10_constraints import numeric_guard
from eval.experiment10_injection import suspicious
from eval.experiment10_context import assess_context
from eval.experiment10_discovery import discover
from eval.experiment09_provenance import verify

def assess_hybrid(question,hypothesis,passages,ranker,nli,sources,**thresholds):
    try:
        if any(suspicious(p['text']) for p in passages):
            return {'state':'SECURITY_REJECTION','evidence':[]}
        # Source map must be supplied by the trusted caller, not document text.
        if passages:
            checked=verify({"state":"ELIGIBLE_FOR_SELECTION","evidence":passages},sources)
            if checked["state"]!="PROVENANCE_VERIFIED_CANDIDATES":
                return {"state":"SECURITY_REJECTION","evidence":[]}
        # Numerical support must be explicit; unsupported or unknown constraints
        # cannot be rescued by learned entailment. Preserve all conflict evidence.
        guard=numeric_guard("\n".join(p["text"] for p in passages),hypothesis)
        if guard in ("UNKNOWN","UNSUPPORTED"):
            return {"state":"INSUFFICIENT_EVIDENCE","evidence":[]}
        return assess_context(question,hypothesis,passages,ranker,nli,sources,**thresholds,**discover(question,passages))
    except Exception:
        return {"state":"SYSTEM_ERROR","evidence":[]}
