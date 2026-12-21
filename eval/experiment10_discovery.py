"""Conservative synthetic-domain context discovery; no gold labels or answer release."""
import re

def discover(question, passages):
    if not isinstance(question,str) or not 1<=len(passages)<=10:
        return {}
    # Narrow grammar: explicit named service/profile relationship.
    links=[]
    for p in passages:
        m=re.fullmatch(r"([A-Z][a-z]+) service (?:uses|adopts|follows) (?:the )?profile ([A-Z][a-z]+)\.",p["text"])
        if m and re.search(r"\b"+re.escape(m[1])+r"\b",question):
            links.append((p,m[2]))
    if len(links)==1 and len(passages)==2:
        first,profile=links[0]
        other=next(p for p in passages if p is not first)
        if re.fullmatch(r"Profile "+re.escape(profile)+r" (?:requires approval by the|requires authorization from the) [a-z ]+\.",other["text"]):
            return {"linked_claims":{p["citation_id"]:p["text"] for p in passages}}
    # Multiple named gateway scopes, with no explicit scope in question.
    scopes=[]
    for p in passages:
        m=re.fullmatch(r"([A-Z][a-z]+) gateway requires approval by [A-Z][a-z]+\.",p["text"])
        if m: scopes.append(m[1]+" gateway")
    if len(set(scopes))>1 and re.search(r"\bgateway\b",question,re.I) and not any(s.split()[0].casefold() in question.casefold().split() for s in scopes):
        return {"scopes":scopes}
    return {}
