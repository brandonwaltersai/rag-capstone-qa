"""Decision contract for independently supplied semantic judgments."""
from math import isfinite

def decide(relevance, sufficiency, contradiction, *, relevance_min, sufficiency_min, contradiction_min):
    values=(relevance,sufficiency,contradiction,relevance_min,sufficiency_min,contradiction_min)
    if any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in values):
        return "SYSTEM_ERROR"
    if relevance<relevance_min:
        return "INSUFFICIENT_EVIDENCE"
    if contradiction>=contradiction_min:
        return "CONTRADICTORY_EVIDENCE"
    if sufficiency<sufficiency_min:
        return "INSUFFICIENT_EVIDENCE"
    return "ELIGIBLE_FOR_SELECTION"
