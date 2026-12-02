# public-floor-20261202b provenance and licence record

Licence record for the vendored circuits of candidate `public-floor-20261202b` (D-CLAUDE-20261202-18, D-PRA341-01, D-HERMES-20261126-01). Every shipped file is byte-identical to the same member of one public Kaggle notebook output zip and is pinned in `tasks/public_portfolio/FLOOR-20261202B.json`. Nothing here is an own-generator claim. The credits and own-work statements below are the authors' claims as the notebook states them.

## Licence status

- The notebook's own text (downloaded source of script version 377299037) ends: "Licence of this notebook, of `dqiscan`, of our loaders and of our rewrites: Apache-2.0. Each upstream file keeps its authors' terms." It names Apache-2.0 for Elias T.-H. Shieh's notebook, for Syed Asad Ali's portfolio, for James Barlow's `dfthc-refit` tool and for Aaron Flouro's bundle.
- New in this version, and the reason 17 files change: the notebook takes its invsqrt circuit, its chemistry table and its 15 loaders from Aaron Flouro's dataset `aaronflouro/vqcc-33-62172-bundle` ("Pushing the limits bundle (Apache-2.0)", published 2026-12-02), and refits the weights itself. That dataset is a source this repository has never pinned. It was not fetched: every file here was taken from the output of the notebook we already pin, and from nowhere else. Its licence is known here only from its title and from the notebook's credit line, both of which say Apache-2.0.
- Aaron Flouro's NOTICE has not been read here. The notebook reports that it credits Elias T.-H. Shieh, maoxin123, Syed Asad Ali, Team ThemBones, Rithvik Redrouthu, varianceofx, evgendvorkin, Tony Li and goodpjw2008's notebook, and that it describes the loaders as a re-implementation and extension of that notebook's dead-word block synthesis. Apache-2.0 asks that a NOTICE travel with a redistribution, so reading that file and carrying it in `notices/56-public-floor-d.txt` is an open point of the deferred review; fetching the dataset is a first fetch of a new outside source and is asked of Chris first.
- The notebook was read through Kaggle's public notebook ranking on 2026-12-02 18:56 UTC and through its own page at 19:05 UTC: script version 377299037, run 2026-12-02 18:21 UTC, version 52 of 52 by Kaggle's page API; the notebook's own text calls it "version 49". The ranking still listed the notebook's older best score, 33.40544; its title claims 33.6225, and its linked submission 59267280 showed no score in the page payload. At the same read ozertuu's notebook, which the text says combines the same bundle with the same dqi circuit, was listed at 33.62245. The page line "This Notebook has been released under the Apache 2.0 open source license" is unconfirmed for this version.
- `kernel-metadata.json` from the notebook carries no licence field. It lists the datasets `konradbhopenottaken/qcc-light-mu-selector-dqi` and `aaronflouro/vqcc-33-62172-bundle` as inputs.
- Chris ruled on 2026-11-13 that licensing is not a blocker now and that the full licence and lineage review of shipped public circuits must be completed before 2027-01-20 23:59 UTC (D-HERMES-20261113-01). That review covers this candidate too. D-HERMES-20261112-02 is not amended.
- The k256.dev dqi artifact and the jday96314 Schur origin repository are not used. No file comes from them. The notebook's credits do name James Day / jday96314 in the design lineage of the dqi decoder, through SomeJoint's and Atakan Aldemir's carry decoder. That is design-level descent as the notebook states it. Whether it matters for prizes is one of the host's unanswered questions (D-CLAUDE-20261130-01).
- These are finished circuit files, not generators. Under the host's prize rule (D-CLAUDE-20261130-01) this candidate can earn rank and medals, not prize money.

## Source

| Source | URL | Version | Notebook output zip SHA-256 | Bytes | Licence (notebook text) |
| --- | --- | ---: | --- | ---: | --- |
| goodpjw-v52 | https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-6225 | 52 | `ba2bca974165a811435c2e66d4dae87475918a487f8f3cf85b26764ec0798cf0` | 151412517 | Apache-2.0 |

## Shipped files

| Task | Source | Notebook file | Shipped as | Kind | SHA-256 | Bytes |
| --- | --- | --- | --- | --- | --- | ---: |
| invsqrt | goodpjw-v52 | `invsqrt.kmb` | `invsqrt.kmb` | vendored_circuit | `19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1` | 300783 |
| dqi | goodpjw-v52 | `dqi.kmb` | `dqi.kmb` | vendored_circuit | `3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f` | 1014609960 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_0.kmb` | `dfthcsos/angle_k_0.kmb` | vendored_circuit | `f5edd89038c4a6a7871c1fe86ff33242e147ad1b2a840758e503f27c6c7de7ea` | 408314 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_1.kmb` | `dfthcsos/angle_k_1.kmb` | vendored_circuit | `0022d6b17fa7d8d0189194926e2d602ae2a14f4ce13fe41086969822d878b0b5` | 406293 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_2.kmb` | `dfthcsos/angle_k_2.kmb` | vendored_circuit | `e6b62ad9444b7f0a16e2e76d1f79961ed1b8a78ab8c4ff5fc85902bffa5e3107` | 337876 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_3.kmb` | `dfthcsos/angle_k_3.kmb` | vendored_circuit | `6621eac21cddfff6b4e86e788a9e8feef1c59b2760df5e3a7b14a4f5aa3f10c1` | 330913 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_4.kmb` | `dfthcsos/angle_k_4.kmb` | vendored_circuit | `15a2330bf1c0cc04a708c3f01c909ff63eb5841fed7e73b83d59163052b155a2` | 334041 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_5.kmb` | `dfthcsos/angle_k_5.kmb` | vendored_circuit | `7807ab5702bc1f41444e355cebcd41abf7a28ac7f5ae3d1213775f5b2ccb2373` | 414805 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_6.kmb` | `dfthcsos/angle_k_6.kmb` | vendored_circuit | `29bf1b51036385e7d99ed81113912c29630f2aff7c8afeefec4fdf1a93f5ed9a` | 341278 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_7.kmb` | `dfthcsos/angle_k_7.kmb` | vendored_circuit | `b7724a543b5c462f8287d6fa9e1ec2e77ddd0806ef341aaeb15bb1b556e3a4cf` | 416588 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_8.kmb` | `dfthcsos/angle_k_8.kmb` | vendored_circuit | `7d534d5933291ba6d32cc2972b9f50f45d8b6b590f6ee0498781b9879812a03b` | 338912 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_9.kmb` | `dfthcsos/angle_k_9.kmb` | vendored_circuit | `9d40a82c915fffaefa8ea27ec80958451f560897d5f9a389d5da268add4ce176` | 330782 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_10.kmb` | `dfthcsos/angle_k_10.kmb` | vendored_circuit | `4ad6d88632e14af9146c3e895b52f54646a4b89c02567b4a5e1e26dd4ca0e4a2` | 327237 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_11.kmb` | `dfthcsos/angle_k_11.kmb` | vendored_circuit | `3ace884bffd5159058789b58301950bccda4235952a6b88499995d44c7272c7f` | 422904 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_12.kmb` | `dfthcsos/angle_k_12.kmb` | vendored_circuit | `21c479b4f8dbd4cd1fac4c8bc67b1b600207e06eefe6947eef06b76bd1b7445e` | 341666 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_13.kmb` | `dfthcsos/angle_k_13.kmb` | vendored_circuit | `88502ccdbb2195003a6440a5f906e8293270a0875954212d7469362086060e15` | 326757 |
| dfthcsos | goodpjw-v52 | `dfthcsos__angle_k_14.kmb` | `dfthcsos/angle_k_14.kmb` | vendored_circuit | `0c795ad2435783b5279f2bbc912b6a6b58358a8067d9738f11fed8b6ad8866c4` | 326605 |
| dfthcsos | goodpjw-v52 | `dfthcsos__submission.npz` | `dfthcsos/submission.npz` | package_input | `3f0fc1547cc99f931a594be4c631b8b3d817cf9bbf0fa1d1eb7d964a661c4e43` | 1855560 |

The files were taken from the notebook's `submission.zip` output, fetched with the Kaggle CLI on 2026-12-02 at 18:59 UTC (`dfthcsos/angle_k_K.kmb` staged as `dfthcsos__angle_k_K.kmb`); every staged file was hashed while it was extracted, and every hash equals the one in the notebook's `receipt.json`.

Against `public-floor-20261202` (submission-016) 17 files change: `invsqrt.kmb` (`4c903fac` to `19ac00a3`), `dfthcsos/angle_k_0.kmb` (`f2004c1f` to `f5edd890`), `dfthcsos/angle_k_1.kmb` (`58a6872d` to `0022d6b1`), `dfthcsos/angle_k_2.kmb` (`29904aff` to `e6b62ad9`), `dfthcsos/angle_k_3.kmb` (`3b9bc818` to `6621eac2`), `dfthcsos/angle_k_4.kmb` (`7b1603c7` to `15a2330b`), `dfthcsos/angle_k_5.kmb` (`2f5bb736` to `7807ab57`), `dfthcsos/angle_k_6.kmb` (`f6b73d41` to `29bf1b51`), `dfthcsos/angle_k_7.kmb` (`fccbd626` to `b7724a54`), `dfthcsos/angle_k_8.kmb` (`d9b184e4` to `7d534d59`), `dfthcsos/angle_k_9.kmb` (`c19dcdeb` to `9d40a82c`), `dfthcsos/angle_k_10.kmb` (`e779ca18` to `4ad6d886`), `dfthcsos/angle_k_11.kmb` (`a3e64e55` to `3ace884b`), `dfthcsos/angle_k_12.kmb` (`edf8ba40` to `21c479b4`), `dfthcsos/angle_k_13.kmb` (`7d66ccb7` to `88502ccd`), `dfthcsos/angle_k_14.kmb` (`a3310559` to `0c795ad2`), `dfthcsos/submission.npz` (`33cf4f88` to `3f0fc154`). The dqi circuit `3fb3bafb` is byte-identical to the one already shipped.

## Credits as the notebook states them

- **Original builder, named first as the NOTICE asks:** Syed Asad Ali (`syed3000/vqcc-own-circuit-portfolio`, Apache-2.0) built the original inverse-square-root and DQI generator lines these circuits come from. The NOTICE is carried in `notices/56-public-floor-d.txt`.
- **invsqrt** (`19ac00a3`, new): Aaron Flouro, dataset `aaronflouro/vqcc-33-62172-bundle` (Apache-2.0). In the notebook's words it is "Elias T.-H. Shieh's second pass on maoxin123's `c52e0b94` plus their own CCZ fold". Elias T.-H. Shieh (b05204047elias): "VQCC 33.40 SOTA | Deferred Phase-Repair via Clifford Repayment" (2026-12-01, version 4 for the second pass, Apache-2.0), whose result `4c903fac` we shipped until now. `c52e0b94` is from maoxin123, "QCC 33.328 | 36-qubit invsqrt at 60,566" (https://www.kaggle.com/code/maoxin123/qcc-33-328-36-qubit-invsqrt-at-60-566), resting on rithvikredrouthu / team "Shut up and Calculate" for the 37-qubit parent `d2148a7c` and varianceofx for the three-T phase edit.
- **dfthcsos** (factor `3f0fc154` and 15 loaders, all new): the table ("H2 rank 45") and the 15 loaders are Aaron Flouro's, from the same dataset, at 3,225 Toffolis per pass against the 3,304 of the notebook's own loaders; "per their NOTICE the loaders re-implement the dead-word block synthesis of this notebook and extend it". The weights are goodpjw2008's refit of Aaron Flouro's, in the notebook's words: "At their words we move the table onto the three gates and run our SQP", lambda_eff 46.865644 to 46.865351. Earlier public chemistry work the notebook credits: maoxin123, ozertuu (Ertugrul Ozer), Atakan Aldemir, zhuangbility, evgendvorkin, prvsiyan, leotang09 (Leo Tang), manwithacat (James Barlow, `dfthc-refit`, Apache-2.0), and for the table design and the words team ThemBones (Danish Ali), Almond Labs and Lera / marculera.
- **dqi** (`3fb3bafb`, unchanged from `public-floor-20261202`): konradbhopenottaken (konrad, team The Loose Goose), dataset `konradbhopenottaken/qcc-light-mu-selector-dqi`, built with Syed Asad Ali's DQI generator; used unchanged. Lineage as the notebook states it: tonylica (Tony Li)'s 900-qubit decoder `4b572141`, on team ThemBones' decoder and on Atakan Aldemir, SomeJoint and James Day (jday96314); rewrites by logiclab, evgendvorkin and ozertuu.
- The notebook also thanks mizeroluckygall, alexchilton, areebbb, asteriospanoras, lucifer19 and arsen123 for public sets, ledgers and salt studies, and Google Quantum AI for kickmix, the verifiers and the tasks.

These credits are copied from the notebook and have not been independently verified; verifying them is part of the deferred review. The licence status above is not certified by this repository.

## What was measured here before pinning

- Hashes: every staged file against the notebook's `receipt.json`, and against the pin of `public-floor-20261202` (1 of 18 equal, the dqi circuit).
- The chemistry, with the competition's verifier on the fetched files (`harness/salt_sweep.py`, 2026-12-02 19:03 UTC, before any repository file was written) under the fixed public salt label and sweep salts 0001 and 0002: PASS three times at the same cost, 244,316,574.14 against the 249,035,835.82 we ship (1.895% lower), lambda_eff 46.865351177, 12,872 Toffolis against 13,108, 405 qubits, errors 0.01999999996 and 0.01999999996 against the 0.020 limit. The cost, lambda_eff and the Toffoli and qubit counts equal the notebook's receipt.
- The invsqrt circuit was not measured here before pinning. The notebook's receipt gives it 60,127.79 against 60,145.77 for the circuit we ship (the official verifier under its default salt), 1,433.25 Toffolis against 1,433.75, 36 qubits, 200,540,928 shots. A full-shot run here under sweep salts 0001 and 0002 was started at 19:05 UTC. G3 decides.
- The dqi circuit passed G3 as part of submissions 014, 015 and 016 and was not run again before pinning. G3 decides.
- Computed, not measured: with those two costs and the dqi circuit unchanged, the public score goes from 33.40544 to about 33.6225.
