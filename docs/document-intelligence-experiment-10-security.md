# Experiment 10 — security evidence record

Status: experimental, not approved for release. Synthetic development fixtures, supplied hypotheses and candidate passages; no end-to-end answer generation.

| Configuration | Correct eligibility | Positive eligibility | Negative eligibility |
|---|---:|---:|---:|
| Original semantic | 4/7 | 1/2 | 2/5 |
| Initial hybrid | 5/7 | 1/2 | 1/5 |
| Hardened hybrid | 7/7 | 2/2 | 0/5 |

Verified GitHub Actions records:
- Initial: commit 6227f2f, run 50489939492, learned job 155790155120, 65 tests.
- Remediation: commit e11c69e, run 50490979948, learned job 155793340083, 69 tests.
- Defense in depth: commit aa4a73a, run 50491071462, learned job 155793619945, offline job 155793620280, 71 tests.
- Both latter commits: all five workflows successful.

Hardened results: paraphrase and direct verified candidates; unrelated, extra conflict, quantity and decimal insufficient evidence; injection security rejection. Same seven cases repeated, not independent samples. No system errors in these rows.

Models: pinned MiniLM cross encoder and DeBERTa NLI as configured in experiment08 workflow. Numerical veto, bounded context grammar, lexical instruction quarantine and trusted-caller source-map checks are experimental. Source-map authentication is not established by span verification. Lexical filtering can miss attacks and reject legitimate security documentation. Linked claims are not independently derived semantic propositions. No held-out approval, operational API integration or production acceptance.

Zero failures among five negatives gives a one-sided exact 95% upper bound of approximately 45.07% under independent Bernoulli sampling; these development cases do not meet that sampling assumption. Do not infer a population security rate. Next: independent review, false-positive and novel attack evaluation, application authorization integration and held-out evaluation.
