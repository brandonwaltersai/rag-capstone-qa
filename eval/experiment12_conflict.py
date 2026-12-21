"""Narrow conflict diagnostic; never upgrades a rejected response to an answer."""
import re
from document_intelligence.generation import quote_units

def classify(question,passages,chosen):
    if chosen["state"]!="INSUFFICIENT_EVIDENCE": return chosen
    ownership=re.fullmatch(r"Who (?:manages|is responsible for managing) the ([A-Za-z ]+)\?",question)
    if ownership:
        entity=re.escape(ownership[1])
        roles=set()
        for p in passages:
            for unit in quote_units(p["text"]):
                m=re.fullmatch(r"The "+entity+r" is managed by the ([A-Za-z ]+)\.",unit)
                if m: roles.add(m[1].casefold())
                m=re.fullmatch(r"The ([A-Za-z ]+) oversees the "+entity+r"\.",unit)
                if m: roles.add(m[1].casefold())
        if len(roles)>1: return {"state":"CONTRADICTORY_EVIDENCE","claims":[]}
    match=re.fullmatch(r"How often are checks required for the ([A-Za-z ]+)\?",question)
    if not match: return chosen
    pattern=r"The current "+re.escape(match[1])+r" policy requires (daily|weekly|monthly|annual) checks\."
    frequencies=set()
    for p in passages:
        for unit in quote_units(p["text"]):
            m=re.fullmatch(pattern,unit)
            if m: frequencies.add(m[1])
    if len(frequencies)>1: return {"state":"CONTRADICTORY_EVIDENCE","claims":[]}
    return chosen
