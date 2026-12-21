"""Experimental veto; unsupported question grammar abstains, never self-entails."""
import re
from eval.experiment09_semantic import validate_scores
from eval.experiment10_constraints import numeric_guard

def verify_answer(question,passages,chosen,nli):
    if chosen["state"]!="ANSWERED": return chosen
    def reject(state): return {"state":state,"claims":[]}
    try:
        from eval.experiment11_composition import composition
        state=composition(question,passages,chosen["claims"],nli)
        if state is not None: return chosen if state=="ANSWERED" else reject(state)
        match=re.fullmatch(r"Who manages the ([A-Za-z ]+)\?",question)
        if not match or len(chosen["claims"])!=1:
            return reject("INSUFFICIENT_EVIDENCE")
        entity=match[1]
        claim=chosen["claims"][0]["text"]
        role=re.fullmatch(r"The "+re.escape(entity)+r" is managed by (the [A-Za-z ]+)\.",claim)
        if not role: return reject("INSUFFICIENT_EVIDENCE")
        hypothesis=role[1]+" manages the "+entity+"."
        # Inspect every retrieved passage, not just selected evidence.
        for p in passages:
            for unit in p["text"].split(". "):
                other=re.fullmatch(r"The "+re.escape(entity)+r" is managed by (the [A-Za-z ]+)\.?",unit)
                if other and other[1].casefold()!=role[1].casefold():
                    return reject("CONTRADICTORY_EVIDENCE")
        if numeric_guard(claim,hypothesis) not in ("SUPPORTED","NOT_APPLICABLE"):
            return reject("INSUFFICIENT_EVIDENCE")
        scores=validate_scores(nli.score(claim,hypothesis))
        if scores["contradiction"]>=.5: return reject("CONTRADICTORY_EVIDENCE")
        if scores["entailment"]<.8: return reject("INSUFFICIENT_EVIDENCE")
        return chosen
    except Exception:
        return reject("SYSTEM_ERROR")
