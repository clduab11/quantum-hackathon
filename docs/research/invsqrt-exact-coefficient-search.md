# invsqrt: exact integer coefficient search (research item, not started)

Status on 2026-11-30: a proposal. No code exists and nothing was run. The idea comes second-hand from a
research report dated 2026-10-28 that sits in Chris's research notebook (its section 3.5), as read by the
notebook audit of 2026-11-30. About half of that report could not be read, so every parameter below that is
not tied to a file in this repository or to the verifier is unconfirmed.

## Why it is worth a test

- D-PRA286-01 fitted three reduced-precision designs on a GPU and all three failed the integer tolerance. It
  says so itself: it rejects those fitted designs, not every fit or encoding at those widths. A float fit
  followed by rounding cannot show that no passing integer table exists. An exact search can.
- The verifier turns spare tolerance into cheaper rotations. Its docstring gives the rule: the worst case
  `n_rot * 2 eps` must fit in the tolerance left over by the simulated error,
  `2 pi min_x (tol(x) - |error(x)|)` radians, and `rotation_t_count(eps)` prices each rotation from that
  `eps`. So a table chosen for the largest minimum margin lowers the cost of every rotation, even when the
  qubit and Toffoli counts stay the same.

## The method

For each of the 256 table segments:

1. Fit a starting coefficient triple in the fixed-point format of the circuit (a minimax fit in that
   format, or lattice reduction with rounding).
2. Build a small integer box around it, one interval per coefficient.
3. Enumerate the box. For each triple, run the circuit's own integer arithmetic (same widths, same floors)
   over every input of the segment and compare with the verifier's integer target.
4. Keep the triple with the largest minimum margin `tol(x) - |error(x)|`. If no triple has a positive
   margin, those widths are infeasible on that segment.

Then search the widths by coordinate descent. Feasibility is monotone in each width, so a width that fails
on one segment can be discarded for the whole table.

The verifier's target and tolerance are in `reference_values` of
`verifiers/invsqrt/verify_submission_invsqrt.py`: `r = isqrt(floor(2^130 beta^2 / x))`, the target is `r`
rounded to nearest at bit 0, and the tolerance is `r` shifted down and capped at half a turn, in units of
2^-64 turns. Use that function as the reference; do not re-derive it.

Pseudocode, corrected from the notebook's version (there the starting fit was never used and the first
comparison ran against an empty best value):

```python
def fit_segment(a, xs, widths):
    centre = fixed_format_minimax_fit(a, widths)
    best = None
    for c in integer_box(centre, widths):
        error = abs(emulate_circuit_int(c, xs, widths) - target[xs])   # same floors as the circuit
        margin = int((tol[xs] - error).min())
        if margin > 0 and (best is None or margin > best[0]):
            best = (margin, c)
    return best            # None: these widths are infeasible on this segment


def feasible(widths):
    return all(fit_segment(a, segment_inputs(a), widths) is not None for a in range(256))
```

## Where it can run

- On our own model: `tasks/invsqrt/public_port/model.py` has `certificate`, the integer check that
  D-PRA286-01 used over all 3,133,452 inputs.
- On a public generator with source. The syed3000 v12 portfolio (Apache-2.0, pinned in
  `tasks/public_portfolio/SOURCE.json`) ships source builders for all three tasks; a copy is in the ops
  folder under `public-frontier/dataset/src/invsqrt/invsqrt_source`. We have not built from it. Its licence
  and lineage review is the one D-HERMES-20261113-01 leaves open.
- Not on a finished `.kmb`. The search needs the coefficient table and the arithmetic schedule, so it needs
  generator source. That also matches the host's prize rule (D-CLAUDE-20261130-01).

## Smallest test that can fail

Run the search on the three width sets of D-PRA286-01 (f2 = 9 with f1/fy = 16/25, 17/26 and 18/27),
starting with the segments that hold its first failing inputs (x = 1, 33 and 3,131). CPU only.

- If a segment has no triple with a positive margin at 18/27, those widths are infeasible for this
  arithmetic. Record that as a stronger negative result than D-PRA286-01 and stop.
- If all 256 segments have one, check the whole table with `certificate` (worst error over tolerance below
  1 on all 3,133,452 inputs). Only then build a circuit and run G1 and G2.

## What a result would be worth

Figures as stated in public notebooks on 2026-11-30, not measured here: the best public invsqrt has 36
qubits and cost 60,566, so 1% of its cost is about 17 Toffoli-equivalents. The notebook's own estimate, for
a 63-qubit design, was a 1.73% saving from a larger margin and up to 4.4% from table co-design. If a 2.5%
saving carried over to the 36-qubit circuit, invsqrt would go from 34.289 to 35.16 and the bundle from
33.33 to 33.61; the last gold place stood at 33.468 that day. Nothing shows that it carries over.

## Out of scope here

Table co-design by annealing (GPU-days), any upload, and any paid compute.
