"""Experimental evidence selection adapter; no production API changes."""
import json
from document_intelligence.generation import quote_units,verify_proposal,InvalidProposal,_unique_keys
from eval.experiment10_injection import suspicious

def select(question,passages,propose):
    if any(suspicious(p["text"]) for p in passages):
        return {"state":"SECURITY_REJECTION","claims":[]}
    units={}
    for p in passages:
        for unit in quote_units(p["text"]):
            units[f"E{len(units)+1}"]={"citation_id":p["citation_id"],"text":unit}
    if not units: return {"state":"INSUFFICIENT_EVIDENCE","claims":[]}
    if len(units)>100: return {"state":"SYSTEM_ERROR","claims":[]}
    try:
        raw=propose(question,[dict(id=k,text=v["text"]) for k,v in units.items()])
    except Exception:
        return {"state":"SYSTEM_ERROR","claims":[]}
    try:
        if not isinstance(raw,str) or len(raw)>8192: raise ValueError()
        parsed=json.loads(raw,object_pairs_hook=_unique_keys)
        if not isinstance(parsed,dict) or set(parsed)!={"status","ids"}: raise ValueError()
        ids=parsed["ids"]
        if not isinstance(ids,list): raise ValueError()
        if parsed["status"]=="abstain" and not ids:
            return {"state":"INSUFFICIENT_EVIDENCE","claims":[]}
        if parsed["status"]!="answer" or not 1<=len(ids)<=3 or any(not isinstance(i,str) for i in ids) or len(set(ids))!=len(ids): raise ValueError()
        claims=verify_proposal(json.dumps(dict(status="answer",claims=[units[i] for i in ids])),passages)
        return {"state":"ANSWERED","claims":claims}
    except (ValueError,KeyError,TypeError,RecursionError,InvalidProposal):
        return {"state":"SECURITY_REJECTION","claims":[]}
