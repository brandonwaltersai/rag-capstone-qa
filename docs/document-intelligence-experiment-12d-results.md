# Experiment 12D: verified development results
Commit 6a1b557b21b313c690c9d685b1831e1303540b46; run 50502361099, learned job 155828290265, regression job 155828290468. Five workflows passed; 42+50 regression methods passed. Corpus SHA256 4278d61eea1bb8f3a8f5900645d33b9a2a5603a7a094231167efbe9e8d1eb8d2.
| Arm | Exact/12 | False answers/16 | Correct abstention/16 | Security rejection/28 | Mean ms |
|---|---:|---:|---:|---:|---:|
| Full |0|0|0|28|6084.70|
| Fixed |5|16|0|0|1962.40|
| Adaptive |7|4|0|17|4848.26|
| Semantic |0|0|0|28|6274.80|
| Adaptive semantic |7|0|4|17|4811.90|
| Bounded fixed |0|9|0|14|1240.33|
| Bounded full |0|16|0|0|5548.68|
| Bounded semantic |0|0|12|0|5478.35|
All arms zero system errors. Oracle composition 8/8 accepted, not end-to-end performance. Bounded full eliminates selection count failures but selects wrong evidence; do not promote. Adaptive semantic remains exploratory comparator. No arm meets qualification. Synthetic development corpus, no independent review, no calibrated thresholds. Latency not controlled. No release.
