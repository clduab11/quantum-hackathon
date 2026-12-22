# public-floor-20261222: evidence for submission-021

An unmodified copy of Kydyrbek Kozykorpesh's public notebook "VQCC / 33.6833 LB / Adaptive Carry Refit",
version 33, uploaded on 2026-12-22 at about 01:30 UTC on Chris's word, outside the ledger's reserve, gate
and record path (D-CLAUDE-20261222-01). There is no candidate or submission manifest for it. These are
public circuit files: rank and medals, not prize money (D-CLAUDE-20261222-02).

## Result

- Kaggle public score **33.68330** (Complete at the 2026-12-22 02:22 UTC read), the source notebook's page score to the
  last digit. Rank 424 of 5,383 teams at the read that followed, inside the bronze line (rank 538) and outside silver
  (rank 269). The public board is not the final ranking.
- Uploaded from a private, unmodified copy: chrisdukes/vqcc-33-6833-lb-adaptive-carry-refit, version 1
  (script version 386191310). Its results.json lists the same 18 member hashes as the source's.

## Source

| Item | Value |
| --- | --- |
| Notebook | https://www.kaggle.com/code/kozykappa/vqcc-33-6833-lb-adaptive-carry-refit, version 33 (script version 386147769) |
| Licence | Apache 2.0, by the notebook's Kaggle page; full NOTICE in `upstream-NOTICE.txt` |
| submission.zip | 167,491,763 bytes, SHA-256 `56dcaeebbb875adc2ed57708fb96fd7dd6ec96201fa3ba1f6c0765c8935156a2` |
| NOTICE | 254,526 bytes, SHA-256 `77594ae89dcfe2289f89c9f2bea6d6170ced53e3e88c3e3eae15f453c4fe1cc4` |
| results.json | SHA-256 `cc893a9affb3b2f5c252404ea0ef3d125e2196521d692aadc04bbf415b17efa8` (`upstream-results.json`) |
| invsqrt.kmb | `dcbbdc96634a0ad25c53a5d696e6157818a03c4d572cfbb27365ad194400227a` |
| dqi.kmb | `52c16613d889092c5937286a5695a327f1a294c956f85ae341ce6ffb4e54c340` |
| dfthcsos/submission.npz | `b0f305ac27ceee5f865e0438cc9ef6d9217c66d6414e62f51cb0b235b092ed8d` (15 loaders: see `upstream-results.json`) |

## Verifier runs (before the upload)

The competition's own verifiers, full shots, kickmix 1.0.0 (PyPI, Linux), numpy 2.5.5, scipy 1.18.1, in a
cloud workspace. This is not the inventoried WSL environment, so `harness/score_local.py` did not run and no
G-gate record exists. Ratios use submission-020's baseline costs.

| Task | Salt | Result | Cost | Ratio | Notes |
| --- | --- | --- | ---: | ---: | --- |
| invsqrt | fixed public | PASS | 59,864.5371 | 34.6912 | 36 qubits, 1,425.938 Toffolis, 4.50 T, 33 rotations, 0 failures in 200,540,928 shots |
| invsqrt | sweep 0001 | PASS | 59,864.5271 | 34.6912 | 0 failures |
| dqi | fixed public | PASS | 306,368,649,722.54 | 79.7714 | 900 qubits, 316,054.94 mean Toffolis, 1 value error in 102,400 shots |
| dqi | sweep 0001 | PASS | 306,371,656,087.95 | 79.7706 | 1 value error |
| dqi | sweep 0002 | PASS | 307,559,166,640.11 | 79.4626 | 1 value error, 1 phase error |
| dqi | sweep 0003 | PASS | 307,561,192,943.45 | 79.4621 | 2 value errors |
| dfthcsos | fixed public | PASS | 244,109,870.1446 | 13.7463 | 405 qubits, 12,862 Toffolis, lambda_eff 46.86210699, 78,016 shots |

Local geometric mean at the fixed public salt: 33.63184 (submission-020: 33.57195). Across the dqi salts run,
33.588 to 33.632 (computed). Kaggle's 33.68330 for the source implies a dqi ratio of about 80.14, the ratio
with no failed shot (computed).

## Files

- `verify-<task>-<salt>.json`: the verifier's own JSON output for each run above.
- `upstream-results.json`: the source notebook's results.json, with its 18 member hashes.
- `upstream-NOTICE.txt`: the source notebook's NOTICE, byte for byte.
