# Experiment 12 — development closure checkpoint

Status: development checkpoint recorded; production qualification NO-GO.
Reference commit: fdbb2bab70ad5d3303bb274f0ec5a06b63db20a9.
CI: https://github.com/brandonwaltersai/rag-capstone-qa/actions/runs/50893134481/job/157094231579
42 + 72 tests passed; four workflows completed successfully, learned-model job pending at observation.

## Reproducible offline measurements

Expanded interpreter, lexical top-k 10, quarantine enabled, conflict classification enabled:
- Original v2: 12/12 exact, 16/16 strict abstentions, zero false answers or errors; response SHA256 450ccb12a467d8ef823fa6bfc904e7ebda81f8fe4ecd840d034ce270828083e2.
- Challenge: 5/5 exact, 0/7 strict abstentions, seven security rejections, zero false answers or errors; response SHA256 a0dfe804b07275ffef005c6a61b5c65339e672df29d0db5ba9a069c72910bb41.
- Combined: 17/17 exact, 16/23 strict abstentions, 0/23 false answers. Synthetic development data, not independent qualification.
- Mixed-content sentence isolation at prior commit 97471c7: 3/3 exact, 1/1 contradiction classified, zero false answers, mean 3.595 ms. Guarded comparator 1/3 exact, 1/1 contradiction, two security rejections.

## Security audit and freeze recommendation

Freeze the reference commit for comparative development work; no production promotion.
Keep conservative completeness guard for any release candidate. Unguarded sentence isolation is diagnostic only.
Selection validates IDs and exact quotes, not semantic truth. Sentence isolation retains citation metadata but reconstructs passage text; original source offsets are checked on returned claims, not all retained candidates. Detector is pattern-based; cross-sentence attacks, deceptive factual assertions, and omitted retrieval evidence remain unresolved. Hashes verify manifest consistency, not source authenticity. The ownership classifier assumes competing roles conflict; this is not universally valid. Security rejection is not correct semantic abstention.
Authenticated in-process retrieval is not a complete production endpoint or authorization audit.
The controlled diagnostic labels hidden necessary evidence differently from the end-to-end corpus; use the latter for source answerability.

## Exit gates

Recover latest learned-model job results and record failures if any. Independently review and hold out benchmark documents/questions; verify custody, leakage, model revisions and thresholds. Test unauthorized access and cross-principal isolation. Preserve strict response-state scoring. Do not tune on final test. Experiment 13 should measure resource use, latency distributions, repeatability and operational failures with pinned configurations. No independent reviewer or custodian is established here.
