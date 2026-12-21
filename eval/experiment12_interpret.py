"""Template expansion, not evidence of out-of-distribution generalization."""
import json,re
from eval.experiment12_deterministic import propose as baseline

def propose(question,units):
    def response(ids):
        return json.dumps(dict(status="answer" if ids else "abstain",ids=ids))
    def hits(pattern):
        return [u["id"] for u in units if re.fullmatch(pattern,u["text"])]
    m=re.fullmatch(r"Who (?:manages|is responsible for managing) the ([A-Za-z ]+)\?",question)
    if m:
        e=re.escape(m[1])
        found=hits(r"(?:The "+e+r" is managed by the [A-Za-z ]+|The [A-Za-z ]+ oversees the "+e+r")\.")
        return response(found if len(found)==1 else [])
    m=re.fullmatch(r"How long are audit records retained at the ([A-Za-z ]+)\?",question)
    if m:
        found=hits(r"The "+re.escape(m[1])+r" retains audit records for [1-9][0-9]* days\.")
        return response(found if len(found)==1 else [])
    m=re.fullmatch(r"What must happen before launch at the ([A-Za-z ]+)\?",question)
    if m:
        e=re.escape(m[1])
        a=hits(r"Before launch, the "+e+r" requires inspection\.")
        b=hits(r"A signed checklist is mandatory before launch at the "+e+r"\.")
        return response(a+b if len(a)==len(b)==1 else [])
    m=re.fullmatch(r"How frequently should the ([A-Za-z ]+) be reviewed\?",question)
    if m:
        links=[(u,re.fullmatch(r"The "+re.escape(m[1])+r" adopts the ([a-z ]+) protocol\.",u["text"])) for u in units]
        links=[(u,x) for u,x in links if x]
        if len(links)!=1: return response([])
        u,x=links[0]
        found=hits(r"The "+re.escape(x[1])+r" protocol mandates (?:annual|quarterly|monthly|weekly|daily) review\.")
        return response([u["id"]]+found if len(found)==1 else [])
    return baseline(question,units)
