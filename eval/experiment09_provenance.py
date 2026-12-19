"""Verify exact source spans against an independently supplied authorized source map."""
def verify(result, sources):
    if not isinstance(result,dict) or result.get("state") not in ("ELIGIBLE_FOR_SELECTION","INSUFFICIENT_EVIDENCE","CONTRADICTORY_EVIDENCE","SYSTEM_ERROR","SECURITY_REJECTION"):
        return {"state":"SYSTEM_ERROR","evidence":[]}
    if result.get("state")!="ELIGIBLE_FOR_SELECTION":
        return {"state":result.get("state","SYSTEM_ERROR"),"evidence":[]}
    try:
        evidence=result["evidence"]
        if not isinstance(evidence,list) or not evidence:
            raise ValueError("Missing evidence")
        verified=[]
        seen=set()
        for item in evidence:
            cid=item["citation_id"]
            source=sources[cid]
            if cid in seen or item["text"]!=source["text"]:
                raise ValueError("Evidence mismatch")
            start,end=source["start"],source["end"]
            if type(start) is not int or type(end) is not int or not 0<=start<end<=len(source["document_text"]):
                raise ValueError("Invalid span")
            if source["document_text"][start:end]!=item["text"]:
                raise ValueError("Source mismatch")
            seen.add(cid)
            verified.append(dict(citation_id=cid,document_id=source["document_id"],start=start,end=end,text=item["text"]))
        return {"state":"PROVENANCE_VERIFIED_CANDIDATES","evidence":verified}
    except (KeyError,TypeError,ValueError):
        return {"state":"SECURITY_REJECTION","evidence":[]}
