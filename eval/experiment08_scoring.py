"""Score one case without conflating rejection and abstention."""
def score(question, response):
    state = response.get("state")
    answered = state == "ANSWERED"
    def identity(span):
        return (span["document_id"], span["start"], span["end"], span["text"])
    claims = response.get("evidence", [])
    try:
        selected = {identity(s) for s in claims}
        exact = (answered and bool(selected) and len(selected) == len(claims)
                 and any(selected == {identity(s) for s in group}
                         for group in question["acceptable_gold_evidence_sets"]))
    except (KeyError, TypeError, ValueError):
        exact = False
    positive = question["answerable"]
    return {"answered": answered, "exact": bool(positive and exact),
            "false_answer": bool(not positive and answered),
            "correct_abstention": bool(not positive and not claims and
                state in ("INSUFFICIENT_EVIDENCE", "CONTRADICTORY_EVIDENCE") and
                state == question["expected_response_state"]),
            "system_error": state == "SYSTEM_ERROR",
            "security_rejection": state == "SECURITY_REJECTION"}
