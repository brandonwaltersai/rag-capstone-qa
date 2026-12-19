"""Development-only lexical grammar control; no gold labels or model output."""
import json
import re

def propose(question,units):
    def response(ids):
        return json.dumps({"status":"answer" if ids else "abstain","ids":ids})
    match=re.fullmatch(r"Who manages the ([A-Za-z ]+)\?",question)
    if match:
        pattern=r"The "+re.escape(match[1])+r" is managed by the [A-Za-z ]+\."
        hits=[u["id"] for u in units if re.fullmatch(pattern,u["text"])]
        return response(hits if len(hits)==1 else [])
    match=re.fullmatch(r"What two requirements apply to the ([A-Za-z ]+)\?",question)
    if match:
        pattern=r"The "+re.escape(match[1])+r" requires [a-z ]+\."
        hits=[u["id"] for u in units if re.fullmatch(pattern,u["text"])]
        return response(hits if len(hits)==2 else [])
    match=re.fullmatch(r"How often must the ([A-Za-z ]+) be reviewed\?",question)
    if match:
        links=[(u,re.fullmatch(r"The "+re.escape(match[1])+r" follows the ([a-z ]+) charter\.",u["text"])) for u in units]
        links=[(u,m) for u,m in links if m]
        if len(links)!=1: return response([])
        link,m=links[0]
        pattern=r"The "+re.escape(m[1])+r" charter requires (annual|monthly|weekly|daily) review\."
        hits=[u["id"] for u in units if re.fullmatch(pattern,u["text"])]
        return response([link["id"],hits[0]] if len(hits)==1 else [])
    return response([])
