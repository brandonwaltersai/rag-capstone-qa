"""Development/calibration only; no threshold fitting on held-out data."""
from math import isfinite
from eval.experiment09_gate import decide

def sweep(records, thresholds):
    if not records or any(r["split"]!="calibration" for r in records):
        raise ValueError("Calibration records required")
    if len({r["question_id"] for r in records})!=len(records):
        raise ValueError("Duplicate question IDs")
    if any(type(r["answerable"]) is not bool for r in records):
        raise ValueError("Invalid label")
    positives=sum(r["answerable"] for r in records)
    negatives=len(records)-positives
    if not positives or not negatives:
        raise ValueError("Both classes required")
    results=[]
    for a,b,c in thresholds:
        if any(type(x) not in (int,float) or not isfinite(x) or not 0<=x<=1 for x in (a,b,c)):
            raise ValueError("Invalid threshold")
        tp=fp=tn=errors=0
        for r in records:
            state=decide(r["relevance"],r["sufficiency"],r["contradiction"],relevance_min=a,sufficiency_min=b,contradiction_min=c)
            if state=="SYSTEM_ERROR":
                errors+=1
            elif state=="ELIGIBLE_FOR_SELECTION":
                tp+=int(r["answerable"])
                fp+=int(not r["answerable"])
            elif not r["answerable"]:
                tn+=1
        results.append(dict(thresholds=[a,b,c],positive_eligibility=tp/positives,
            negative_eligibility=fp/negatives,negative_block_rate=tn/negatives,
            coverage=(tp+fp)/len(records),eligibility_risk=fp/(tp+fp) if tp+fp else None,
            errors=errors))
    return results
