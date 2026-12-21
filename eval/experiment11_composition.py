"""Narrow development grammar; not a general reasoning engine."""
import re
from document_intelligence.generation import quote_units
from eval.experiment09_semantic import validate_scores

def composition(question,passages,claims,nli):
    multi=re.fullmatch(r"What two requirements apply to the ([A-Za-z ]+)\?",question)
    cross=re.fullmatch(r"How often must the ([A-Za-z ]+) be reviewed\?",question)
    if not (multi or cross): return None
    entity=(multi or cross)[1]
    units=[c["text"] for c in claims]
    all_units=[u for p in passages for u in quote_units(p["text"])]
    if len(units)!=2 or len(set(units))!=2: return "INSUFFICIENT_EVIDENCE"
    if multi:
        pattern=r"The "+re.escape(entity)+r" requires ([a-z ]+)\."
        matches=[re.fullmatch(pattern,u) for u in units]
        if not all(matches): return "INSUFFICIENT_EVIDENCE"
        relevant={u for u in all_units if re.fullmatch(pattern,u)}
        if relevant!=set(units): return "INSUFFICIENT_EVIDENCE"
        hypothesis="The "+entity+" requires "+matches[0][1]+" and "+matches[1][1]+"."
    else:
        links=[re.fullmatch(r"The "+re.escape(entity)+r" follows the ([a-z ]+) charter\.",u) for u in units]
        link=next((m for m in links if m),None)
        if not link: return "INSUFFICIENT_EVIDENCE"
        pattern=r"The "+re.escape(link[1])+r" charter requires (annual|monthly|weekly|daily) review\."
        policies=[u for u in units if re.fullmatch(pattern,u)]
        if len(policies)!=1: return "INSUFFICIENT_EVIDENCE"
        if len({u for u in all_units if re.fullmatch(pattern,u)})>1: return "CONTRADICTORY_EVIDENCE"
        if len({u for u in all_units if re.fullmatch(r"The "+re.escape(entity)+r" follows the [a-z ]+ charter\.",u)})>1: return "INSUFFICIENT_EVIDENCE"
        if claims[0].get("doc_id")==claims[1].get("doc_id"): return "INSUFFICIENT_EVIDENCE"
        hypothesis="The "+entity+" requires "+re.fullmatch(pattern,policies[0])[1]+" review."
    scores=validate_scores(nli.score(" ".join(units),hypothesis))
    if scores["contradiction"]>=.5: return "CONTRADICTORY_EVIDENCE"
    return "ANSWERED" if scores["entailment"]>=.8 else "INSUFFICIENT_EVIDENCE"
