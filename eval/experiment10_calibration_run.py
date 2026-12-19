"""Exploratory threshold sweep; not an approved calibration or release gate."""
from eval.experiment10_calibration_cases import cases
from eval.experiment09_calibration import sweep
from eval.experiment09_semantic import validate_scores

def run(nli):
    rows=[]
    for r in cases():
        joint=validate_scores(nli.score(r["premise"],r["hypothesis"]))
        parts=[validate_scores(nli.score(p,r["hypothesis"])) for p in r["premise"].split(". ") if p.strip()]
        rows.append(dict(r,relevance=1.0,sufficiency=joint["entailment"],contradiction=max([joint["contradiction"]]+[p["contradiction"] for p in parts])))
    return dict(status="synthetic_unreviewed_calibration_exploration",benchmark_approved=False,rows=rows,threshold_results=sweep(rows,[(.5,s,c) for s in (.5,.7,.8,.9) for c in (.3,.5,.7)]))
