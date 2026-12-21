"""Exploratory threshold sweep; not an approved calibration or release gate."""
from eval.experiment10_calibration_cases import cases
from eval.experiment09_calibration import sweep
from eval.experiment09_semantic import validate_scores

from eval.experiment10_constraints import numeric_guard,current_policy,scoped_premise

def run(nli):
    rows=[]
    for r in cases():
        joint=validate_scores(nli.score(r["premise"],r["hypothesis"]))
        parts=[validate_scores(nli.score(p,r["hypothesis"])) for p in r["premise"].split(". ") if p.strip()]
        rows.append(dict(r,relevance=1.0,sufficiency=joint["entailment"],contradiction=max([joint["contradiction"]]+[p["contradiction"] for p in parts])))
    structured=[]
    for r in rows:
        premise=scoped_premise(current_policy(r["premise"],r["hypothesis"]),r["hypothesis"])
        guard=numeric_guard(premise,r["hypothesis"])
        joint=validate_scores(nli.score(premise,r["hypothesis"]))
        parts=[validate_scores(nli.score(p,r["hypothesis"])) for p in premise.split(". ") if p.strip()]
        structured.append(dict(r,guard=guard,sufficiency=0.0 if guard in ("UNKNOWN","UNSUPPORTED") else joint["entailment"],contradiction=max([joint["contradiction"]]+[p["contradiction"] for p in parts])))
    grid=[(.5,s,c) for s in (.5,.7,.8,.9) for c in (.3,.5,.7)]
    return dict(structured_rows=structured,structured_threshold_results=sweep(structured,grid),status="synthetic_unreviewed_calibration_exploration",benchmark_approved=False,rows=rows,threshold_results=sweep(rows,[(.5,s,c) for s in (.5,.7,.8,.9) for c in (.3,.5,.7)]))
