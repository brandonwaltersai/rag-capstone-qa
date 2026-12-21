# Experiment 08L — verified development baselines

Source commit: f326ac90bae2ace2782c0402435b6e5bc18dc932.
CI run: https://github.com/brandonwaltersai/rag-capstone-qa/actions/runs/50483673133
Artifact: 17307698527, SHA256 7715216b9398316c64b940f6cd0b68fc3c9088ba00445a8ede8bfdaab78f8b7c.

Seven synthetic unreviewed development questions (3 positive, 4 negative).
Both lexical and hashing hybrid retrieved all gold evidence for 3/3 positives,
returned exact evidence sets for 2/3, answered 4/4 negatives, abstained on 0/4,
and had zero system errors or security rejections. Selective risk 5/7.
Mean request latency 3.483 ms lexical, 7.634 ms hashing hybrid.
Neither meets answer acceptance criteria. Retrieval passages were treated as
candidate answers, not actual generated answers. Separate retrieval queries
do not attest the answer endpoint's exact snapshot. No learned model ran.
Do not tune or claim generalization from these seven development cases.
Next: independently reviewed calibration data, learned reranking and
answerability gating; retain the deterministic provenance boundary.
