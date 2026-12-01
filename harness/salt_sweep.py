"""Run the package verifiers on one submission under several salts and record every result.

G3 (`harness/score_local.py`) checks one fixed public salt. Kaggle's final board uses a salt we do
not know, so a circuit that passes once can still fail there. This sweep runs the same full-shot
verifiers under a fixed list of salt labels and writes one JSON line per (task, salt), pass or
fail.

It selects nothing. Labels come from their index, every result is kept, and no submission byte
changes between runs, so this is measurement and not nonce or seed grinding (AGENTS.md).
"""
import argparse
import collections
import json
import math
from pathlib import Path
import sys
import time

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from harness.runtime import LOCAL_SALT, load_metric
from harness.verification import task_calls

# Cheapest verifier first, so a sweep that is stopped early still covers the fast tasks.
TASKS = ('dfthcsos', 'dqi', 'invsqrt')
LABEL_PREFIX = 'PRX334_PRIVATE_SALT_SWEEP_'


def salt_labels(count, first=1):
    """`count` labels starting at index `first`. A label depends on its index and nothing else."""
    if count < 0 or first < 1:
        raise ValueError('count must be >= 0 and first must be >= 1.')
    return [f'{LABEL_PREFIX}{index:04d}' for index in range(first, first + count)]


def record(task, salt, run):
    """Call one verifier and describe the outcome. A verifier exception is a recorded failure."""
    start = time.monotonic()
    try:
        result = run()
    except Exception as error:  # the invsqrt verifier raises on its first failing shot
        return {'task': task, 'salt': salt, 'status': 'FAIL', 'seconds': time.monotonic() - start,
                'error': f'{type(error).__name__}: {error}'[:500]}
    cost = result.get('score')
    passed = (result.get('status') == 'PASS' and isinstance(cost, (int, float))
              and math.isfinite(cost) and cost > 0)
    row = {'task': task, 'salt': salt, 'status': 'PASS' if passed else 'FAIL',
           'seconds': time.monotonic() - start, 'cost': cost, 'Q': result.get('num_qubits'),
           'toffoli': result.get('toffoli_count')}
    if task == 'dqi':
        row['failures'] = result.get('value_errors', 0) + result.get('phase_errors', 0)
        row['repetition'] = result.get('repetition_factor')
    elif task == 'invsqrt':
        row['worst_error_over_tolerance'] = result.get('worst_error_over_tolerance')
        row['rotation_eps'] = result.get('rotation_eps')
    else:
        metrics = result.get('metrics', {})
        row.update({key: metrics.get(key) for key in ('error_1', 'error_2', 'E_gap', 'Lambda')})
        row['lambda_eff'] = result.get('lambda_eff')
    return row


def finished(path):
    """The (task, salt) pairs already written to `path`, so a stopped sweep can resume."""
    if not path.exists():
        return set()
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
    return {(row['task'], row['salt']) for row in rows}


def sweep(checked, tasks, salts, out, calls=task_calls):
    """Verify every task under every salt, appending one line per run. Returns the new rows."""
    skip, rows = finished(out), []
    for task in tasks:
        for salt in salts:
            if (task, salt) in skip:
                continue
            print(f'Verifying {task} under {salt} (full shots)...', file=sys.stderr, flush=True)
            row = record(task, salt, calls(checked, salt)[task])
            with out.open('a', encoding='utf-8', newline='\n') as handle:
                handle.write(json.dumps(row, allow_nan=False) + '\n')
            rows.append(row)
    return rows


def summary(rows):
    """Per task: runs, passes, the spread of cost, and the numbers that decide a private-salt pass."""
    report = {}
    for task in sorted({row['task'] for row in rows}):
        mine = [row for row in rows if row['task'] == task]
        passed = [row for row in mine if row['status'] == 'PASS']
        costs = [row['cost'] for row in passed]
        entry = {'runs': len(mine), 'passes': len(passed),
                 'cost_min': min(costs) if costs else None, 'cost_max': max(costs) if costs else None}
        if task == 'dqi':
            counts = collections.Counter(row['failures'] for row in passed)
            entry['failed_shots_histogram'] = {str(k): counts[k] for k in sorted(counts)}
        if task == 'invsqrt':
            worst = [row['worst_error_over_tolerance'] for row in passed
                     if row.get('worst_error_over_tolerance') is not None]
            entry['worst_error_over_tolerance_max'] = max(worst) if worst else None
        report[task] = entry
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=(
        'Example: python harness/salt_sweep.py candidate.zip --out sweep.jsonl --count 5. '
        'Needs the same environment as harness/score_local.py. Appends to --out and skips pairs '
        'already there. Exits 1 if any run failed.'))
    parser.add_argument('submission', type=Path)
    parser.add_argument('--out', type=Path, required=True, help='JSON-lines file to append to')
    parser.add_argument('--tasks', nargs='+', choices=TASKS, default=list(TASKS))
    parser.add_argument('--count', type=int, default=5, help='number of sweep salts (default 5)')
    parser.add_argument('--first', type=int, default=1, help='index of the first sweep salt')
    parser.add_argument('--public-salt', action='store_true',
                        help='also run the fixed public salt that G3 uses')
    args = parser.parse_args(argv)
    salts = ([LOCAL_SALT] if args.public_salt else []) + salt_labels(args.count, args.first)
    from harness.archive import unpack
    from ledger.gates.g0_preflight import parse_submission
    metric = load_metric()
    with unpack(args.submission) as root:
        for task in args.tasks:  # one task's circuits in memory at a time; the dqi file is large
            checked = parse_submission(root, metric, tasks=[task])
            sweep(checked, [task], salts, args.out)
            del checked
    rows = [json.loads(line) for line in args.out.read_text(encoding='utf-8').splitlines() if line.strip()]
    print(json.dumps(summary(rows), allow_nan=False, indent=1))
    return 1 if any(row['status'] != 'PASS' for row in rows) else 0


if __name__ == '__main__':
    sys.exit(main())
