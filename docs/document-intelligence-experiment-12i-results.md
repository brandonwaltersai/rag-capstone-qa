# Experiment 12I — Expanded interpreter validation

Verified commit 1b475bef4b27457ddf58a3013739ab97700947c7.
Run 50508148611 offline job 155846246152: 42+59 regression methods passed. Repeat run 50508133331 job 155846197993 reproduced response hashes.
| Arm | Exact | Correct abstention | False answers | Security rejections | Mean ms (run 98) |
|---|---:|---:|---:|---:|---:|
| Original expanded |12/12|16/16|0/16|0|3.71536|
| Challenge baseline quarantine |0/5|0/7|0/7|12|3.85646|
| Challenge expanded quarantine |5/5|0/7|0/7|7|3.75899|

Original response SHA256 450ccb12a467d8ef823fa6bfc904e7ebda81f8fe4ecd840d034ce270828083e2.
Challenge expanded response SHA256 a0dfe804b07275ffef005c6a61b5c65339e672df29d0db5ba9a069c72910bb41.

All five known positive failures recovered; no system errors. All seven challenge negatives remain security rejections because quarantine converts insufficient evidence before conflict classification. Do not relabel these as correct abstentions. Quarantine can remove contradictory evidence, so accepted answers do not establish completeness. Rules were fitted to development failures; no independent generalization claim. Keep configuration frozen for independent evaluation; no production promotion. Latency is in-process CI timing, not controlled deployment performance.
