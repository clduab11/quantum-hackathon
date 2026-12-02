# public-floor-20261202b: evidence

A public bundle copied unchanged from the newest output of the public notebook we already pinned (goodpjw2008,
version 52) and shipped as submission-017 (D-CLAUDE-20261202-18, D-CLAUDE-20261202-23). Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.62252** (ref 59274302, uploaded 2026-12-02T23:16:22Z), rank 137 of 4,101 ranked teams at the
  2026-12-02T23:36:56Z board read. The previous upload scored 33.40544; at the 2026-12-02T23:15:32Z read, just before this upload, it
  stood at rank 358 of 4,101. Team counts are ranked teams; each board read also holds one
  unranked row, Kaggle's `sample_submission.zip` benchmark.
- The public board's medal column showed bronze at rank 358 before the upload and shows silver
  at rank 137 after it; gold ends at rank 18 (33.63710) and silver at rank
  205 (33.61945). The public board is not the final ranking.
- Local G0 to G5: all PASS on zip `9c755563...` at commit `89b6b2c`, in one attempt of 6,704 seconds
  with a peak process memory of 2.96 GB (`gates-full-shot-pass.txt`, `G3.json`). Local geometric mean 33.57112339803959
  under the fixed public salt, against 33.35437732997812 for submission-016.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5394 | 36 | 60,127.76 | 1,433.25 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots; new file `19ac00a3` (Aaron Flouro's, on Elias T.-H. Shieh's and maoxin123's circuit), against 60,145.79 for submission-016 |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.7346 | 405 | 244,316,574.1444 | 12,872 Toffolis, lambda_eff 46.865351177, 78,016 shots; new table and 15 loaders (Aaron Flouro's, weights refit by goodpjw2008), against 249,035,835.82 and 13,108 Toffolis for submission-016 |

The local score is lower than Kaggle's. Kaggle returns no per-task result; computed with our fixed-salt invsqrt
and dfthcsos ratios, its score implies a dqi ratio of 80.123, the ratio this dqi file measured with no failed shot
under sweep salt 0001 (`../public-floor-20261201/salt-sweep.jsonl`). The inference is that Kaggle's public tests
gave no failed dqi shot where our fixed salt gave one.
Against submission-016 the invsqrt circuit and the chemistry changed; together they move the local geometric mean by a
computed +0.2167461 (this G3 mean minus submission-016's). The unchanged dqi circuit reproduced its fixed-salt
cost exactly.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts on the exact candidate zip, same cost each time (244,316,574.1444).
- invsqrt: two sweep salts on the exact candidate zip, full shots: zero failures under both, cost 60,127.76 and 60,127.77, the
  worst input at 0.9988 of its tolerance. A first attempt on the fetched bundle was stopped by the memory
  watchdog before its first salt ended and left no row. The fixed salt is G3's.
- dqi: not run again. The file is byte-identical to submission-014's, so the three sweep results in
  `../public-floor-20261201/salt-sweep.jsonl` apply: failed shots 0 under 0001, 2 under 0002, 2 under 0003. A run of 17 more salts on this file was started on
  2026-12-02 and paused for lack of memory with none finished.

A computed range, not a measured one: this bundle's fixed-salt invsqrt and dfthcsos ratios, combined with the lowest
and the highest dqi ratio measured for the same dqi file in `../public-floor-20261201/salt-sweep.jsonl` (79.45 with two
failed shots, 80.12 with none), give a geometric mean of 33.53 to 33.62. Only the fixed salt has been run on
all three tasks of this bundle, and an unknown salt can fall outside that range.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-full-shot-pass.txt`, `G3.json`: the gate attempt and the full-shot results.
- `upload-attempts.txt`, `kaggle-result.csv`: the single upload and Kaggle's row.
- `salt-sweep.jsonl`: every completed sweep run for this candidate, pass or fail.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
