"""Canonical research-only selection orchestration; not a production policy."""

def decide(question, passages, full_passages, proposer, *, blocked=0, sentence_isolation=False, conflict_classification=False, completeness_guard=False, semantic_nli=None):
    from eval.experiment11_selection import select
    chosen=select(question,passages,proposer)
    if sentence_isolation and conflict_classification:
        from eval.experiment12_conflict import classify
        chosen=classify(q["question"],full_passages,chosen)
    if blocked and chosen["state"]=="INSUFFICIENT_EVIDENCE":
        chosen={"state":"SECURITY_REJECTION","claims":[],"reason":"quarantined_candidate_no_answer"}
    if completeness_guard:
        from eval.experiment12_completeness import guard
        chosen=guard(chosen,blocked)
    reason=chosen.get('reason')
    if semantic_nli is not None:
        from eval.experiment11_verify import verify_answer
        chosen=verify_answer(q["question"],full_passages,chosen,semantic_nli)
    if conflict_classification:
        from eval.experiment12_conflict import classify
        chosen=classify(q["question"],full_passages,chosen)
    return chosen, reason
