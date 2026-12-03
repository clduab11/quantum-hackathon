# public-floor-20261203: evidence

The bundle of submission-018 with one file changed, the chemistry factor, shipped as submission-019 (D-CLAUDE-20261203-03, D-CLAUDE-20261203-04).
The new factor is from manwithacat's notebook "VQCC Hedge Wizardry Notebook", version 35 (entry HW-32); in that
notebook's words: "A weights-only refit of goodpjw2008's public chemistry family `2464e562c0c9` (words and loaders unchanged)". The invsqrt and dqi circuits keep their pin. Licence and credits: `provenance.md`.

## Result

- Kaggle public score **33.62315** (ref 59287863, uploaded 2026-12-03T05:44:25Z), rank 184 of 4,111 ranked teams at the
  2026-12-03T06:17:09Z board read. The previous upload scored 33.62285; at the 2026-12-03T05:43:35Z read, just before this upload, it
  stood at rank 278 of 4,111. Team counts are ranked teams; each board read also holds one
  unranked row, Kaggle's `sample_submission.zip` benchmark.
- At the later read 142 teams had a higher score and 42 showed ours, ours included: we were
  at the last place of a tie of 42 teams (ranks 143 to 184).
- The public board's medal column showed bronze at rank 278 before the upload and shows silver
  at rank 184 after it; gold ends at rank 18 (33.71332) and silver at rank
  205 (33.62307). The public board is not the final ranking.
- This was not the highest listed public notebook score when it was uploaded or at the later read. At the 2026-12-03T05:43:35Z read, before the upload, the notebook ranking's highest listed score was 33.62317 (dennis6886 and jinusun), which 12 teams on the board showed; a notebook by ozertuu carried 33.62335 in its title at a listed score of 33.62315, and 4 teams on the board showed 33.62335. At the 2026-12-03T06:17:09Z read it was 33.62335 (goodpjw2008 and ozertuu), which 20 teams on the board showed. The notebooks listed above this upload at that read (ozertuu, goodpjw2008, jinusun, dennis6886) were not fetched, so whether any of their files are ours is not known. goodpjw2008's is a new notebook, "Past the One-Norm Kink", not a version of the one we pin.
- Local G0 to G5: all PASS on zip `cd9b2d40...` at commit `7bb3620`. One attempt (started 2026-12-03T03:43:31Z): G0 to G5 passed in 7,189 seconds with a peak process memory of 2.95 GB
  (`gates-full-shot-pass.txt`, `G3.json`). Local geometric mean 33.571752863495504
  under the fixed public salt, against 33.571450128336295 for submission-018.

| Task | Ratio | Qubits | Cost | Notes |
| --- | ---: | ---: | ---: | --- |
| invsqrt | 34.5394 | 36 | 60,127.76 | 1,433.25 Toffolis and 4.50 T gates per shot, 33 rotations, zero failures in 200,540,928 shots; the file of submission-017, unchanged |
| dqi | 79.7565 | 900 | 306,425,940,832 | 316,114 mean Toffolis, one value error in 102,400 shots; the file of submission-014, unchanged |
| dfthcsos | 13.7354 | 405 | 244,302,831.7019 | 12,872 Toffolis, lambda_eff 46.862715071, 78,016 shots; the 15 loaders of submission-018 with the new factor, against 244,309,440.86 for submission-018 |

The local score is lower than Kaggle's. Kaggle returns no per-task result; computed with our fixed-salt invsqrt
and dfthcsos ratios, its score implies a dqi ratio of 80.123, the ratio this dqi file measured with no failed shot
under sweep salt 0001 (`../public-floor-20261201/salt-sweep.jsonl`). The inference is that Kaggle's public tests
gave no failed dqi shot where our fixed salt gave one.
Against submission-018 only the chemistry changed: its cost fell from 244,309,440.86 to 244,302,831.70, which
moves the local geometric mean by a computed +0.0003027 (this G3 mean minus submission-018's). The two unchanged
circuits reproduced their fixed-salt costs exactly.

## Salt sweep (`salt-sweep.jsonl`, `harness/salt_sweep.py`)

- dfthcsos: fixed salt and two sweep salts on the exact candidate zip, same cost each time (244,302,831.7019),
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
- `gates-full-shot-pass.txt`, `G3.json`: the gate run and the full-shot results.
- `upload-attempts.txt`: an excerpt, not the whole log: the upload helper's lines for the single upload, with the
  Kaggle CLI's version warning left out, then the two result lines of the ledger command.
- `kaggle-result.csv`: Kaggle's row for this submission, with its header.
- `salt-sweep.jsonl`, `salt-sweep.command.txt`: every completed sweep run on the candidate zip, and how it was run.

These are finished circuit files, not generators: rank and medals, not prize money (D-CLAUDE-20261130-01).
