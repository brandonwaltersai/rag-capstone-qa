# Custody checklist

The custodian holds the test questions and answers so the developer can't see or tune to them. The custodian should be neither the developer nor a reviewer. The acceptance rules are in the [evaluation contract](../document-intelligence-experiment-08-contract.md).

"Developer" includes any AI assistant working on the project. Don't open or paste test files in a session with one.

## Pilot and final test

| | Pilot | Final test |
|---|---|---|
| Size | 50 questions | 500 questions, plus 300 development and 200 calibration |
| Purpose | Find failures and problems with the process | Qualification evidence |
| `split` | `development` | `test` |
| After the run | May be shared with the developer | Stays sealed |
| If all negatives are declined | Up to 9.5% false answers is still possible (30 negatives, one-sided 95% bound) | Up to 1.0% (300 negatives) |

Both bounds assume independent, representative questions. Pilot questions must never be reused in the final test.

## Before the run
- [ ] Two reviewers finished labeling separately, and their agreement was saved before discussion.
- [ ] You know who the reviewers are and that neither worked on the project. The software can't check this.
- [ ] The files are stored outside the repository, in a place the developer can't access.
- [ ] `python -m eval.qualification_template build FOLDER --output FILE` succeeds. For the final test, add `--full`.
- [ ] You compared final-test questions with the pilot and earlier project questions for similar wording or patterns. The automatic check only finds overlapping words between splits.
- [ ] You sent the developer only the manifest SHA-256.
- [ ] The developer committed the hash together with: code commit, dependency versions, model revisions, settings, thresholds and acceptance criteria.

## The run
- [ ] You run the committed version, once, on a computer you control.
- [ ] You use the run command below with the committed settings.
- [ ] The manifest SHA-256 in the report matches the committed one.
- [ ] If it stops with an error, record it. Don't change settings and try again without a new committed record.

```bash
python -m eval.experiment08_live --manifest FILE --mode lexical --top-k 10 \
  --selector deterministic --summary-only > report.json
```

This is an example, not a chosen configuration. For MiniLM hybrid retrieval, use
`--mode hybrid --backend sentence-transformers --model-path MODEL_FOLDER`.

## After the run
- [ ] Final test: send only the `--summary-only` report. The full report's `responses` section contains test material.
- [ ] Record every result, including failures.
- [ ] Any change to the system after the final test needs a new, unseen test set.

## Run record

| Item | Value |
|---|---|
| Pilot or final | |
| Reviewers and custodian | |
| Agreement before discussion (answerable / category / evidence) | |
| Manifest SHA-256 | |
| Code commit | |
| Configuration and model revisions | |
| Date run | |
| Result against each acceptance rule | |

## Not ready yet
The first needs to be settled before any run, and the other two before the final test:

1. **System under test.** Nobody has decided which configuration is being evaluated. By design, the deterministic selector declines most questions outside its fixed patterns.
2. **Contradictions.** The contract expects a separate "contradictory" result. The application's API can only say "insufficient evidence", so its best possible correct-abstention score is 240 of 300 (80%). That passes the 75% rule but not the proposed 90% rule.
3. **Vector search limit.** The application's vector and hybrid modes stop at 256 passages (roughly 900 characters each) per user. The runner refuses a larger set. Lexical mode has no such limit: the runner raises the document budget to fit and records it, because it then differs from the application's default of 100.
