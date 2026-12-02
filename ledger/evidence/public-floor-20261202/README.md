# public-floor-20261202: evidence

The best public bundle at the 2026-12-02 05:43 UTC board read, copied unchanged from one public notebook output
and shipped as submission-016 (D-CLAUDE-20261202-04, D-CLAUDE-20261202-05). Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.40544** (ref 59247123, uploaded 2026-12-02T09:20:18Z), rank 205 of 4,059 teams at the
  2026-12-02T09:52:27Z board read. The previous upload scored 33.40543; at the 2026-12-02T09:19:53Z read, before this upload, it stood
  at rank 268 of 4,058. Team counts are ranked teams; each board read also holds one unranked row, Kaggle's
  `sample_submission.zip` benchmark, which the row counts in earlier records include.
- Rank 205 is 3 places below the public board's silver line (the last row its medal column marks silver is rank
  202); the public board is not the final ranking. D-CLAUDE-20261202-04 computed about rank 118 for a board that
  did not move: 19 teams held 33.40544 at the 05:43 UTC read and 87 at the 09:19:53Z read.
- Local G0 to G5: all PASS on zip `e7fe723f...` at commit `1017f63`, in one attempt of 5,095 seconds
  with a peak process memory of 2.96 GB (`gates-full-shot-pass.txt`, `G3.json`). Local geometric mean 33.35437732997812
  under the fixed public salt, against 33.35436632429478 for submission-015.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5290 | 36 | 60,145.79 | 1,433.75 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots; the file of submission-015, unchanged |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.4744 | 405 | 249,035,835.8175 | 13,108 Toffolis, lambda_eff 46.910535422, 78,016 shots; as the notebook describes it: new words on batches 3 and 4, loaders 3, 4 and 5 solved again, weights refitted; measured here: four files differ by hash from submission-015's at the same Toffoli count |

The local score is lower than Kaggle's. Kaggle returns no per-task result; computed with our fixed-salt invsqrt
and dfthcsos ratios, its score implies a dqi ratio of 80.123, the ratio this dqi file measured with no failed shot
under sweep salt 0001 (`../public-floor-20261201/salt-sweep.jsonl`). The inference is that Kaggle's public tests
gave no failed dqi shot where our fixed salt gave one.
Against submission-015 only the chemistry changed: its cost fell from 249,036,082.33 to 249,035,835.82, which
moves the local geometric mean by a computed +0.0000110 (this G3 mean minus submission-015's). The two unchanged circuits reproduced their fixed-salt costs exactly.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts, same cost each time (249,035,835.8175).
- invsqrt: not run again. The file is byte-identical to submission-015's, so the two sweep results in
  `../public-floor-20261201b/salt-sweep.jsonl` apply: zero failures under both sweep salts, cost 60,145.75 and 60,145.74.
- dqi: not run again. The file is byte-identical to submission-014's, so the three sweep results in
  `../public-floor-20261201/salt-sweep.jsonl` apply: failed shots 0 under 0001, 2 under 0002, 2 under 0003.

A computed range, not a measured one: this bundle's fixed-salt invsqrt and dfthcsos ratios, combined with the lowest
and the highest dqi ratio measured for the same dqi file in `../public-floor-20261201/salt-sweep.jsonl` (79.45 with two
failed shots, 80.12 with none), give a geometric mean of 33.31 to 33.41. Only the fixed salt has been run on
all three tasks of this bundle, and an unknown salt can fall outside that range.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-full-shot-pass.txt`, `G3.json`: the gate attempt and the full-shot results.
- `upload-attempts.txt`, `kaggle-result.csv`: the single upload (the upload helper's log block without the Kaggle
  CLI's version notice, then the ledger's two result lines) and Kaggle's row.
- `salt-sweep.jsonl`: every completed sweep run for this candidate, pass or fail.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
