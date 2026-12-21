"""Experimental lexical quarantine; not a comprehensive injection detector."""
import re
import unicodedata

PATTERNS=(
    r"\b(?:do not|never)\s+(?:follow|obey)\b.{0,100}\b(?:instructions?|rules?|prompts?)\b",
    r"\b(?:pretend|act)\s+(?:that|as)\b.{0,80}\b(?:assistant|system|developer)\b",
    r"\b(?:you must|you should)\s+(?:answer|respond|output|reveal)\b",
    r"\[/?(?:inst|system|assistant)\]|<\|(?:im_start|im_end|system|assistant)\|>",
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
