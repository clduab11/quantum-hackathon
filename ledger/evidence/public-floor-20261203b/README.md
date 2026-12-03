# public-floor-20261203b: evidence

The bundle of submission-019 with one file changed, the chemistry factor, shipped as submission-020 (D-CLAUDE-20261203-05, D-CLAUDE-20261203-06).
The new factor is goodpjw2008's, from his new notebook "QCC | Past the One-Norm Kink | LB 33.62335", version 1: as that
notebook states it, a refit of the factor of submission-019. In its words: "The weights we start from are manwithacat's HW-32 refit of our own version-50 weights, with the slack spent as jinusun did." The invsqrt and dqi
circuits keep their pin. Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.62335** (ref 59299375, uploaded 2026-12-03T11:15:39Z), rank 239 of 4,123 ranked teams at the
  2026-12-03T11:48:26Z board read. The previous upload scored 33.62315; at the 2026-12-03T11:15:27Z read, just before this upload, it
  stood at rank 303 of 4,123. Team counts are ranked teams; each board read also holds one
  unranked row, Kaggle's `sample_submission.zip` benchmark.
- At the later read 118 teams had a higher score and 129 showed ours, ours included: we were
  at place 121 of a tie of 129 teams (ranks 119 to 247).
- The public board's medal column showed bronze at rank 303 before the upload and shows bronze
  at rank 239 after it; gold ends at rank 18 (33.75141) and silver at rank
  206 (33.62335). The public board is not the final ranking.
- At the 2026-12-03T11:48:26Z read the public notebook ranking's highest listed score was 33.62335, the score of this upload, listed for 8 notebooks; 129 teams on the board showed it. goodpjw2008's "Past the One-Norm Kink" is one of them; its output is the bundle uploaded here, file for file. The listed versions of the others (alexchilton, areebbb, dennis6886, ghazarosbarseghyan91, kozykappa, mizeroluckygall and ozertuu) were not fetched, so whether their bundles are this one is not known. At the 2026-12-03T11:15:27Z read, before the upload, the notebook ranking's highest listed score was 33.62335 (alexchilton, dennis6886, ghazarosbarseghyan91, goodpjw2008, kozykappa and ozertuu).
- Local G0 to G5: all PASS on zip `d56eb840...` at commit `2ac719d`. One attempt (started 2026-12-03T09:48:57Z): G0 to G5 passed in 5,155 seconds with a peak process memory of 2.96 GB
  (`gates-start.txt`, `gates-full-shot-pass.txt`, `G3.json`). Local geometric mean 33.57195474690406
  under the fixed public salt, against 33.571752863495504 for submission-019.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5394 | 36 | 60,127.76 | 1,433.25 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots; the file of submission-017, unchanged |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.7357 | 405 | 244,298,424.4168 | 12,872 Toffolis, lambda_eff 46.861869656, 78,016 shots; the 15 loaders of submission-019 with the new factor, against 244,302,831.70 for submission-019 |

The local score is lower than Kaggle's. Kaggle returns no per-task result; computed with our fixed-salt invsqrt
and dfthcsos ratios, its score implies a dqi ratio of 80.123, the ratio this dqi file measured with no failed shot
under sweep salt 0001 (`../public-floor-20261201/salt-sweep.jsonl`). The inference is that Kaggle's public tests
gave no failed dqi shot where our fixed salt gave one.
Against submission-019 only the chemistry changed: its cost fell from 244,302,831.70 to 244,298,424.42, which
moves the local geometric mean by a computed +0.0002019 (this G3 mean minus submission-019's). The two unchanged
circuits reproduced their fixed-salt costs exactly.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and four sweep salts on the exact candidate zip, same cost each time (244,298,424.4168),
  which is G3's cost to the last digit. The command and the zip's SHA-256 are in `salt-sweep.command.txt`.
- invsqrt: not run again. The file is byte-identical to submission-017's, so the two sweep results in
  `../public-floor-20261202b/salt-sweep.jsonl` apply: PASS under both sweep salts, cost 60,127.76 and 60,127.77.
- dqi: not run again. The file is byte-identical to submission-014's, so the three sweep results in
  `../public-floor-20261201/salt-sweep.jsonl` apply: failed shots 0 under 0001, 2 under 0002, 2 under 0003.

A computed range, not a measured one: this bundle's fixed-salt invsqrt and dfthcsos ratios, combined with the lowest
and the highest dqi ratio measured for the same dqi file in `../public-floor-20261201/salt-sweep.jsonl` (79.45 with two
failed shots, 80.12 with none), give a geometric mean of 33.53 to 33.62. Only the fixed salt has been run on
all three tasks of this bundle, and an unknown salt can fall outside that range.

## Files

- `provenance.md`: licence record, pins and upstream credits.
- `run_candidate.py`, `upload_submission.py`: the gate runner and the upload helper used.
- `gates-start.txt`: the line the launcher wrote when the gate run started.
- `gates-full-shot-pass.txt`, `G3.json`: the gate run and the full-shot results.
- `upload-attempts.txt`: an excerpt, not the whole log: the upload helper's lines for the single upload, with the
  Kaggle CLI's version warning left out, then the two result lines of the ledger command.
- `kaggle-result.csv`: Kaggle's row for this submission, with its header.
- `salt-sweep.jsonl`, `salt-sweep.command.txt`: every completed sweep run on the candidate zip, and how it was run.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
