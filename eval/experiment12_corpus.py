"""Version 2 development corpus; historical v1 remains unchanged."""
from eval.experiment11_corpus import generate as original
from eval.experiment08_manifest import digest,normalize,validate

def audit_labels(questions):
    seen={}
    for q in questions:
        key=normalize(q["question"])
        label=(q["answerable"],q["expected_response_state"])
        if key in seen and seen[key]!=label:
            raise ValueError("Conflicting normalized question labels")
        seen[key]=label

def generate():
    data=original()
    for d in data["documents"]:
        if "-ambiguity-" in d["document_id"]:
            d["text"]=d["text"].replace(" archive "," archive annex ").replace(" facility "," facility annex ").replace(" laboratory "," laboratory annex ").replace(" network "," network annex ")
            d["sha256"]=digest(d["text"])
    for q in data["questions"]:
        if q["category"]=="ambiguity":
            q["question"]=q["question"].replace("?"," annex?")
    audit_labels(data["questions"])
    errors=validate(data["documents"],data["questions"])
    if errors: raise ValueError(errors)
    data["status"]="synthetic_development_v2_unreviewed"
    return data
