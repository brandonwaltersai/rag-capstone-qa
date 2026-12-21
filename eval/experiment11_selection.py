"""Experimental evidence selection adapter; no production API changes."""
import json
from document_intelligence.generation import quote_units,verify_proposal,InvalidProposal,_unique_keys
from eval.experiment10_injection import suspicious

def select(question,passages,propose):
    if any(suspicious(p["text"]) for p in passages):
        return {"state":"SECURITY_REJECTION","claims":[],"reason":"document_instruction"}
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
    def rejected(reason): return {"state":"SECURITY_REJECTION","claims":[],"reason":reason}
    try:
        if not isinstance(raw,str) or len(raw)>8192: return rejected("response_size_or_type")
        try:
            parsed=json.loads(raw,object_pairs_hook=_unique_keys)
        except (ValueError,TypeError,RecursionError,InvalidProposal):
            return rejected("json_parse")
        if not isinstance(parsed,dict) or set(parsed)!={"status","ids"}: return rejected("response_schema")
        ids=parsed["ids"]
        if not isinstance(ids,list): return rejected("ids_type")
        if parsed["status"]=="abstain" and not ids:
            return {"state":"INSUFFICIENT_EVIDENCE","claims":[]}
        if parsed["status"]!="answer": return rejected("status")
        if not 1<=len(ids)<=3: return rejected("selection_count")
        if any(not isinstance(i,str) for i in ids): return rejected("id_type")
        if len(set(ids))!=len(ids): return rejected("duplicate_id")
        if any(i not in units for i in ids): return rejected("unknown_id")
        claims=verify_proposal(json.dumps(dict(status="answer",claims=[units[i] for i in ids])),passages)
        return {"state":"ANSWERED","claims":claims}
    except (ValueError,KeyError,TypeError,RecursionError,InvalidProposal):
        return rejected("provenance_or_contract")
