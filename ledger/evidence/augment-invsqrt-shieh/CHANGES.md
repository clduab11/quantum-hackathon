# What the augment-invsqrt-shieh recipe changes in its parent

Change record for the `augmented_circuit` input of candidate `augment-invsqrt-shieh` (D-CLAUDE-20261202-11). G5 checks that this file is committed at the generator commit.

**None of these changes is ours.** Both steps are Elias T.-H. Shieh's published work, read from goodpjw2008's notebook (see `provenance.md` beside this file). The recipe exists to prove that the gate can pass a circuit rebuilt from a pinned public parent by committed code. Our own changes, when we have one, go in a new recipe with its own change record.

Parent: the 36-qubit invsqrt circuit `c52e0b94` (maoxin123), 35,560 operations without REGISTER lines.
Result: `4c903fac`, 35,480 operations without REGISTER lines, the file submission-016 ships.

## Step 1, `deferred_repair`: three deferred phase repairs (`c52e0b94` to `c04bf1d0`)

A measurement that resets a wire holding f(x) leaves a sign that depends on f(x). The parent pays that sign back at once by computing f again with Toffolis. Where the same sign can be paid later by Z and CZ gates on wires the circuit holds anyway, the repair needs no Toffoli. Each patch removes or shortens one repair and inserts its repayment gates, conditioned on the measurement bit.

| Patch | Operations replaced (parent index) | Replaced by | Repayment gates inserted | Toffolis saved per shot, as the notebook states |
| --- | --- | --- | ---: | ---: |
| bit 291 | 6,451 to 6,897 (447 operations) | nothing | 25 | 10.0625 |
| bit 517 | 11,573 to 11,585 (13 operations) | 13 operations | 62 | 0.75 |
| bit 1179 | 21,410 (1 operation) | 1 operation | 23 | 0.5 |

Total as the notebook states: 11.3125 Toffolis per shot.

## Step 2, `line_edits`: one repair repaid by phase gates (`c04bf1d0` to `4c903fac`)

Seven edits. The measurement `HMR q24 b1408` is rewritten to write bit 2124, so bit 1408 stays 0 and the repair it conditioned never runs. Nine `Z_POW` gates under `if b2124` pay the same phase. The notebook states 1.25 Toffolis per shot saved for 3.5 T gates per shot added.

## What we measured on the result

Under our fixed salt, Google's verifier reads 36 qubits, 1,433.75 Toffolis and 4.50 T gates per shot and cost 60,145.79 for `4c903fac` (G3 of `public-floor-20261202`; D-CLAUDE-20261201-10 compares it gate by gate with the parent). The "saved per shot" figures above are the notebook's, not ours.
