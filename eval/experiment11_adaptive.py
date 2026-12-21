"""Development heuristic: preserve candidate breadth unless question is explicitly single-fact."""
import re
from eval.experiment09_rerank import rerank

def adaptive(question,passages,ranker):
    ranked=[x["passage"] for x in rerank(question,passages,ranker,limit=10)]
    # Only narrow explicit single-document ownership questions; never infer
    # that a generic how/what question is single-hop.
    if re.fullmatch(r"Who manages the [a-zA-Z ]+\?",question):
        return ranked[:3]
    return ranked
