# public-floor-20261201: evidence

The best public bundle of 2026-12-01, copied unchanged from one public notebook output and shipped as
submission-014 (D-CLAUDE-20261201-01, D-CLAUDE-20261201-02). Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.32790** (ref 59185198, uploaded 2026-12-01T02:12:22Z), rank 130 of 3,994 at the
  02:45:50Z board read. The previous upload scored 27.28993 and stood at rank 2,086.
- Local G0 to G5: all PASS on zip `a86f7121...` at commit `6af05ea` (`gates-full-shot-pass.txt`, `G3.json`).
  G3 took 85 minutes on Windows. Local geometric mean 33.27694742740853 under the fixed public salt.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.2891 | 36 | 60,566.56 | 1,446.31 Toffolis, 33 rotations, zero failures in 200,540,928 shots |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots, R 1.19673 |
| dfthcsos | 13.4744 | 405 | 249,036,084.0085 | 13,108 Toffolis, lambda_eff 46.910582, 78,016 shots |

The local score is lower than Kaggle's by exactly one failed dqi shot: Kaggle's public draw had none.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts, same cost each time.
- invsqrt: fixed salt and two sweep salts, zero failures each time, worst error over tolerance 0.99882 each time.
- dqi: zero failed shots under sweep salt 0001 (ratio 80.124), two under 0002 and two under 0003 (79.45 each).
  With the one under the fixed salt, that is 1.25 failed shots a run on average over four salts.

So under an unknown salt this bundle should land between about 33.23 and 33.33, and only the decoder moves it.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-full-shot-pass.txt`, `G3.json`: the gate run.
- `upload-attempts.txt`, `kaggle-result.csv`: the single upload and Kaggle's row.
- `salt-sweep.jsonl`: every sweep run so far, pass or fail.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
