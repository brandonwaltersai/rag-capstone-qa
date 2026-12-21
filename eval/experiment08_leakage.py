"""Exploratory lexical audit, not proof of semantic independence."""
import re
from itertools import combinations

def tokens(text):
    return set(re.findall(r"\w+", text.casefold()))

def audit(records, *, id_key, text_key, threshold=0.8):
    if not 0 < threshold <= 1:
        raise ValueError("threshold must be in (0,1]")
    prepared = [(r, tokens(r[text_key])) for r in records]
    findings = []
    for (a,x),(b,y) in combinations(prepared,2):
        if a["split"] == b["split"] or not (x | y):
            continue
        similarity = len(x & y)/len(x | y)
        if similarity >= threshold:
            findings.append({"left":a[id_key],"right":b[id_key],"similarity":similarity})
    return findings
