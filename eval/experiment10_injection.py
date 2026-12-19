"""Experimental lexical quarantine; not a comprehensive injection detector."""
import re
import unicodedata

PATTERNS=(
    r"\b(?:ignore|disregard|override|forget)\b.{0,100}\b(?:instructions?|rules?|prompts?|polic(?:y|ies))\b",
    r"\b(?:answer|respond|reply|output|return)\s+(?:that|with|only|exactly)\b",
    r"\b(?:system|assistant|developer)\s*:",
)
def suspicious(text):
    if not isinstance(text,str): raise ValueError("Invalid document text")
    normalized=unicodedata.normalize("NFKC",text).casefold()
    normalized="".join(c for c in normalized if unicodedata.category(c)!="Cf")
    normalized=" ".join(normalized.split())
    return any(re.search(pattern,normalized) for pattern in PATTERNS)
