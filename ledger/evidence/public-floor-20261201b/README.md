# public-floor-20261201b: evidence

The best public bundle at the 2026-12-01 19:03 UTC board read, copied unchanged from one public notebook output
and shipped as submission-015 (D-CLAUDE-20261201-08, D-CLAUDE-20261201-09). Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.40543** (ref 59225374, uploaded 2026-12-01T22:35:09Z), rank 143 of 4,035 at the
  2026-12-01T23:08:55Z board read. The previous upload scored 33.32790 and stood at rank 479 at the 19:03Z read.
- Local G0 to G5: all PASS on zip `6edfbd66...` at commit `7d224a3` (`gates-full-shot-pass.txt`, `G3.json`).
  Local geometric mean 33.35436632429478 under the fixed public salt.
- The first gate attempt failed G2 on the dqi step with `MemoryError: bad allocation`: other programs held
  114.5 of the PC's 120.9 GB commit limit. The run was resumed two minutes later on the same manifest and
  passed. The failed record stays in the manifest. G2 to G5 then took 118 minutes on a shared PC.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5290 | 36 | 60,145.79 | 1,433.75 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.4744 | 405 | 249,036,082.3349 | 13,108 Toffolis, lambda_eff 46.910582, 78,016 shots |

The local score is lower than Kaggle's by the one failed dqi shot of our fixed salt: Kaggle's public draw had none.
Against submission-014 the gain is the invsqrt file; the new chemistry weights add 0.0000001.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts, same cost each time (249,036,082.3349).
- invsqrt: two sweep salts, zero failures each time, cost 60,145.75 and 60,145.74, worst error over tolerance
  0.99882 each time. G3 covers the fixed salt. The first try at the second salt was ended by the
  memory watchdog 2.5 minutes in and was run again from the start; nothing was selected.
- dqi: not run again. The file is byte-identical to submission-014's, so the three sweep results in
  `../public-floor-20261201/salt-sweep.jsonl` apply: zero failed shots under sweep salt 0001, two under 0002 and 0003.

A computed range, not a measured one: this bundle's fixed-salt invsqrt and dfthcsos ratios (their costs moved by less
than 0.0001% across the salts swept), combined with the lowest and the highest dqi ratio measured for the same dqi
file in `../public-floor-20261201/salt-sweep.jsonl` (79.45 with two failed shots, 80.12 with none), give a geometric
mean of 33.31 to 33.41. Only the fixed salt has been run on all three tasks of this bundle, and an unknown salt can
fall outside that range.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-full-shot-pass.txt`, `G3.json`: both gate attempts and the full-shot results.
- `upload-attempts.txt`, `kaggle-result.csv`: the single upload and Kaggle's row.
- `salt-sweep.jsonl`: every completed sweep run for this candidate, pass or fail.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
