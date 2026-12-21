"""Experimental sentence isolation; never establishes trust or completeness."""
from document_intelligence.generation import quote_units
from eval.experiment10_injection import suspicious

def isolate(passages):
    clean=[]
    blocked=0
    for p in passages:
        if not suspicious(p["text"]):
            clean.append(p)
            continue
        blocked+=1
        # Retain original citation metadata; only exact original units survive.
        # Multiple surviving units remain in one passage to preserve citation IDs.
        units=[u for u in quote_units(p["text"]) if u and p["text"].count(u)==1 and not suspicious(u)]
        if units:
            clean.append(dict(p,text="\n".join(units)))
    return clean,blocked
