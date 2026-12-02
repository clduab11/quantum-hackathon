# augment-invsqrt-shieh provenance and licence record

Licence record for the augmented circuit of candidate `augment-invsqrt-shieh` (D-CLAUDE-20261202-11, D-HERMES-20261126-01). The candidate proves the augmented-circuit path of G5 with a known answer. It is not for upload: its files are byte-identical to `public-floor-20261202` (submission-016), so it can only tie.

Nothing here is our own change to a circuit, and nothing here is a generator in the host's sense: the build takes a public compiled circuit as its input (D-CLAUDE-20261202-06). The credits below are the authors' claims as the notebooks state them.

## What is built from what

| Role | File | SHA-256 | Bytes |
| --- | --- | --- | ---: |
| Parent (declared input, kind `augmented_circuit`) | `inputs/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051-v6/invsqrt.kmb` | `c52e0b946cdd58bff7453e7b5db64c81f59cf7d7f0595263b309f575ef361bbc` | 304449 |
| After step 1 (`DEFER`) | not kept | `c04bf1d09ff7e51bede10680cdeef79e87781dfa5c179fa2bea34f28a4cafa87` | |
| Result, shipped as `invsqrt.kmb` | built by `tasks/public_portfolio/augment.py` | `4c903fac94428b7f3c6754b6867766ea5c3452c20a5a649815bc8b0494ea4e09` | 301473 |

The result is the invsqrt file of `public-floor-20261202`, pinned in `tasks/public_portfolio/FLOOR-20261202.json`. The parent is the invsqrt file of `public-floor-20261201`, pinned in `tasks/public_portfolio/FLOOR-20261201.json`.

## Sources and licences

- **Parent circuit.** The 36-qubit invsqrt circuit `c52e0b94` by maoxin123 (notebook "QCC 33.328 | 36-qubit invsqrt at 60,566", https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566). Our pinned copy is a member of the output zip of konradbhopenottaken's notebook "QCC | Best-per-task merge", version 6, https://www.kaggle.com/code/konradbhopenottaken/qcc-best-per-task-merge-lb-33-31051 , Apache-2.0 as recorded in `ledger/evidence/public-floor-20261201/provenance.md`, which also carries the upstream credits.
- **Patch lists.** By Elias T.-H. Shieh (Kaggle: b05204047elias), notebook "VQCC 33.40 SOTA | Deferred Phase-Repair via Clifford Repayment", Apache-2.0 as stated by the notebook we read them from. We did not fetch Elias T.-H. Shieh's own notebook. The lists were read, as data, from goodpjw2008's notebook "QCC | Shorter Chemistry Loaders | LB 33.40544", https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-40544 , version 50 (script version 376981251), whose own text says "Licence of this notebook, of `dqiscan`, of our loaders and of our rewrites: Apache-2.0. Each upstream file keeps its authors' terms."
  - Source file: `qcc-shorter-chemistry-loaders-lb-33-40544.ipynb`, SHA-256 `641578197a5bd3ed259ed797b6afd0df3b2d2c357a53d5732fcc50cb2d7f1bba`, 902,891 bytes, saved with `kaggle kernels pull` on 2026-12-02 and kept in the ops folder, outside the repository.
  - Code cell 12 holds `DEFER`: three patches. The cell says of them: "the patches below are theirs, as published."
  - Code cell 13 holds `PASS2`: seven edits. The cell says of them: "The seven edits below are theirs, read off their file". So the second list is goodpjw2008's reading of Elias T.-H. Shieh's published circuit.
  - Our copy is the `steps` data of `tasks/public_portfolio/AUGMENT-INVSQRT-SHIEH.json`, unchanged from the two literals. `extract_patch_lists.py` beside this file reads them out of the notebook with `ast`, without executing it, and prints the same fingerprint the recipe pins (`patch_data_sha256`, `3837b95c8e0ee8e2d1c6496ef37fa65144f67549e07dcd453eab11860da8f881`). One test recomputes the pin from the recipe; another runs the extractor on the saved notebook, when it is on the machine, and compares.
  - Because the changes are borrowed, the gate config declares the notebook as a `change_sources` entry of the `augmented_circuit` input (URL, version 50, Apache-2.0, the source file's SHA-256), so G5 holds it to the checks a borrowed circuit's source is held to.
- **Rewrite code.** The two edit kinds of `tasks/public_portfolio/augment.py` follow the rewrite code of cells 12 and 13 of the same goodpjw2008 notebook (Apache-2.0 by its own text). The module is written here, Apache-2.0, with checks the notebook cells do not have (range and overlap checks, pinned hashes at both ends of every step, no overwrite).

## Licence status

- Chris ruled on 2026-11-26 that outside circuits may ship as is or augmented by our own committed code, with the upstream licence and credit kept (D-HERMES-20261126-01).
- The full licence and lineage review of every absorbed source is due before 2027-01-20 23:59 UTC (D-HERMES-20261113-01). It covers this recipe: the parent, the patch lists and the rewrite code.
- The k256.dev dqi artifact and the jday96314 Schur origin repository are not used.
- The Apache-2.0 statements above are the notebooks' own text; no Kaggle licence field was read for them.

## How to check

- `python -m tasks.public_portfolio.augment --recipe AUGMENT-INVSQRT-SHIEH.json --out <empty dir> --data <ops folder>` builds the result in under a second and refuses any other bytes.
- `tests/test_public_portfolio_augment.py` rebuilds it and runs the real G5 rebuild check on it from a clean worktree, when kickmix and the pinned parent are on the machine.
