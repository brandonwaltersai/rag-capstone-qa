"""Bounded structured guards. Unknown grammar never establishes support."""
import re
from math import inf

WORDS=dict(zip("zero one two three four five six seven eight nine ten".split(),range(11)))
PAT=r"(at least|at most|exactly) (\d+|zero|one|two|three|four|five|six|seven|eight|nine|ten) ([a-z]+)"
def constraint(text):
    matches=list(re.finditer(PAT,text.casefold()))
    if len(matches)!=1: return None
    if re.search(r"\d[.,]\d",text) or re.search(r"\b(?:and|or|unless|except|not)\b",text,re.I): return None
    m=matches[0]
    op,n,unit=m.groups()
    n=int(n) if n.isdigit() else WORDS[n]
    bounds={"at least":(n,inf),"at most":(0,n),"exactly":(n,n)}[op]
    return (unit,bounds,text[:m.start()].strip().casefold(),text[m.end():].strip().casefold())

def numeric_guard(premise,hypothesis):
    p,h=constraint(premise),constraint(hypothesis)
    if h is None:
        if re.search(r"\b(?:at least|at most|exactly|between|no more than|no fewer than|minimum|maximum|more than|less than)\b",hypothesis,re.I):
            return "UNKNOWN"
        return "NOT_APPLICABLE"
    if p is None or (p[0],p[2],p[3])!=(h[0],h[2],h[3]): return "UNKNOWN"
    a,b=p[1]; c,d=h[1]
    return "SUPPORTED" if c<=a and b<=d else "UNSUPPORTED"

def current_policy(premise,hypothesis):
    if not hypothesis.startswith("The current policy "): return premise
    parts=premise.split(". ")
    if not all(p.startswith(("The current policy ","The retired policy ")) for p in parts): return premise
    current=[p for p in parts if p.startswith("The current policy ")]
    return ". ".join(current) if current else premise

def scoped_premise(premise,hypothesis):
    m=re.match(r"([A-Z][a-z]+) office requests ",hypothesis)
    if not m: return premise
    parts=premise.split(". ")
    if not all(re.fullmatch(r"[A-Z][a-z]+ office requests go to [A-Z][a-z]+\.?",p) for p in parts): return premise
    selected=[p for p in parts if p.startswith(m[1]+" office requests ")]
    return ". ".join(selected) if selected else premise
