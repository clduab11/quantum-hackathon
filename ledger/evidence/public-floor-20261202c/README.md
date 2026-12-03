# public-floor-20261202c: evidence

A public bundle copied unchanged from version 53 of the public notebook we already pinned (goodpjw2008) and shipped
as submission-018 (D-CLAUDE-20261203-01, D-CLAUDE-20261203-02). Against submission-017 one file changes, the chemistry factor; in the notebook's
words: "Our refit of Aaron Flouro's weights, again". Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.62285** (ref 59281112, uploaded 2026-12-03T02:13:55Z), rank 222 of 4,105 ranked teams at the
  2026-12-03T02:44:26Z board read. The previous upload scored 33.62252; at the 2026-12-03T02:13:27Z read, just before this upload, it
  stood at rank 250 of 4,104. Team counts are ranked teams; each board read also holds one
  unranked row, Kaggle's `sample_submission.zip` benchmark.
- The public board's medal column showed bronze at rank 250 before the upload and shows bronze
  at rank 222 after it; gold ends at rank 18 (33.69920) and silver at rank
  205 (33.62285). The public board is not the final ranking.
- This was not the highest listed public notebook score when it was uploaded or at the 2026-12-03T02:44:26Z read: the public notebook ranking's highest listed score was 33.62307 (manwithacat) at both reads, and 7 teams on the board showed that score at the later one. A notebook by ozertuu carried 33.62315 in its title at a listed score of 33.62285; 5 teams on the board showed 33.62315. Neither bundle had been fetched or measured here when these reads were taken.
- Local G0 to G5: all PASS on zip `6601d49c...` at commit `a985583`. Two attempts. The first (started 2026-12-03T00:33:21Z) stopped at G2 after 144 seconds with a memory error in the dqi step (`MemoryError: bad allocation`; the chemistry and invsqrt parts of G2 had passed); it is not a verdict on a circuit, and the dqi file is the one already shipped. The second (started 2026-12-03T00:36:55Z) resumed from the cleared gates and passed G2 to G5 in 5,774 seconds with a peak process memory of 2.95 GB
  (`gates-full-shot-pass.txt`, `G3.json`). Local geometric mean 33.571450128336295
  under the fixed public salt, against 33.57112339803959 for submission-017.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5394 | 36 | 60,127.76 | 1,433.25 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots; the file of submission-017, unchanged |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.7350 | 405 | 244,309,440.8645 | 12,872 Toffolis, lambda_eff 46.863982856, 78,016 shots; the 15 loaders of submission-017 with a new factor (in the notebook's words: "Our refit of Aaron Flouro's weights, again"), against 244,316,574.14 for submission-017 |

The local score is lower than Kaggle's. Kaggle returns no per-task result; computed with our fixed-salt invsqrt
and dfthcsos ratios, its score implies a dqi ratio of 80.123, the ratio this dqi file measured with no failed shot
under sweep salt 0001 (`../public-floor-20261201/salt-sweep.jsonl`). The inference is that Kaggle's public tests
gave no failed dqi shot where our fixed salt gave one.
Against submission-017 only the chemistry changed: its cost fell from 244,316,574.14 to 244,309,440.86, which
moves the local geometric mean by a computed +0.0003267 (this G3 mean minus submission-017's). The two unchanged
circuits reproduced their fixed-salt costs exactly.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts on the candidate's files, same cost each time (244,309,440.8645),
  which is G3's cost to the last digit. The rows carry no input hash and the command was not saved.
- invsqrt: not run again. The file is byte-identical to submission-017's, so the two sweep results in
  `../public-floor-20261202b/salt-sweep.jsonl` apply: zero failures under both sweep salts, cost 60,127.76 and 60,127.77.
- dqi: not run again. The file is byte-identical to submission-014's, so the three sweep results in
  `../public-floor-20261201/salt-sweep.jsonl` apply: failed shots 0 under 0001, 2 under 0002, 2 under 0003.

A computed range, not a measured one: this bundle's fixed-salt invsqrt and dfthcsos ratios, combined with the lowest
and the highest dqi ratio measured for the same dqi file in `../public-floor-20261201/salt-sweep.jsonl` (79.45 with two
failed shots, 80.12 with none), give a geometric mean of 33.53 to 33.62. Only the fixed salt has been run on
all three tasks of this bundle, and an unknown salt can fall outside that range.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-full-shot-pass.txt`, `G3.json`: both gate attempts and the full-shot results. The per-task results of the
  failed G2 attempt, with its `MemoryError: bad allocation`, are in `ledger/manifests/submissions/submission-018.json` (gates).
- `upload-attempts.txt`: an excerpt, not the whole log: the upload helper's lines for the single upload, with the
  Kaggle CLI's version warning left out, then the two result lines of the ledger command.
- `kaggle-result.csv`: Kaggle's row for this submission, with its header.
- `salt-sweep.jsonl`: every completed sweep run for this candidate, pass or fail.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
