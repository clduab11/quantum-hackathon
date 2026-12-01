"""The multi-salt sweep records every run, resumes, and leaves G3's fixed salt alone."""
import inspect
import json
import types

import pytest

from harness import salt_sweep
from harness.runtime import LOCAL_SALT
from harness.verification import task_calls
from ledger.gates.g0_preflight import parse_submission


def test_labels_depend_only_on_their_index():
    assert salt_sweep.salt_labels(3) == ['PRX334_PRIVATE_SALT_SWEEP_0001', 'PRX334_PRIVATE_SALT_SWEEP_0002',
                                         'PRX334_PRIVATE_SALT_SWEEP_0003']
    assert salt_sweep.salt_labels(2, first=4) == ['PRX334_PRIVATE_SALT_SWEEP_0004',
                                                  'PRX334_PRIVATE_SALT_SWEEP_0005']
    assert salt_sweep.salt_labels(0) == []
    for count, first in ((-1, 1), (1, 0)):
        with pytest.raises(ValueError):
            salt_sweep.salt_labels(count, first)


def test_g3_still_verifies_under_the_fixed_public_salt():
    assert inspect.signature(task_calls).parameters['salt'].default == LOCAL_SALT


def _fake_calls(log):
    """Verifier stand-ins: dqi fails more shots on salt 2, invsqrt raises on salt 2."""
    def calls(checked, salt):
        second = salt.endswith('0002')

        def dqi():
            log.append(('dqi', salt))
            return {'status': 'PASS', 'score': 3.0e11 * (1.0046 if second else 1.0), 'num_qubits': 900,
                    'toffoli_count': 316111.1, 'value_errors': 1 if second else 0, 'phase_errors': 0,
                    'repetition_factor': 1.1967 if second else 1.1913}

        def invsqrt():
            log.append(('invsqrt', salt))
            if second:
                raise AssertionError('shot 7: error exceeds tolerance')
            return {'status': 'PASS', 'score': 60566.5, 'num_qubits': 36, 'toffoli_count': 1446.3,
                    'worst_error_over_tolerance': 0.9988, 'rotation_eps': 3e-13}

        def dfthcsos():
            log.append(('dfthcsos', salt))
            return {'status': 'PASS', 'score': 2.49e8, 'num_qubits': 405, 'toffoli_count': 13108.0,
                    'lambda_eff': 46.91, 'metrics': {'error_1': 0.0199, 'error_2': 0.0199,
                                                     'E_gap': 3.9149, 'Lambda': 283.0}}
        return {'dqi': dqi, 'invsqrt': invsqrt, 'dfthcsos': dfthcsos}
    return calls


def test_sweep_keeps_every_result_and_resumes(tmp_path):
    out, log = tmp_path / 'sweep.jsonl', []
    salts = salt_sweep.salt_labels(2)
    rows = salt_sweep.sweep({}, salt_sweep.TASKS, salts, out, calls=_fake_calls(log))
    assert len(rows) == 6 and len(log) == 6
    written = [json.loads(line) for line in out.read_text(encoding='utf-8').splitlines()]
    assert written == rows
    by_key = {(row['task'], row['salt']): row for row in rows}
    assert by_key[('dqi', salts[1])]['failures'] == 1            # failed shots are priced, not fatal
    assert by_key[('dqi', salts[1])]['status'] == 'PASS'
    failed = by_key[('invsqrt', salts[1])]
    assert failed['status'] == 'FAIL' and 'exceeds tolerance' in failed['error']
    assert by_key[('dfthcsos', salts[0])]['error_2'] == 0.0199

    # A second call adds nothing for finished pairs, and one more salt adds three rows.
    assert salt_sweep.sweep({}, salt_sweep.TASKS, salts, out, calls=_fake_calls(log)) == []
    assert len(log) == 6
    more = salt_sweep.sweep({}, salt_sweep.TASKS, salt_sweep.salt_labels(3), out, calls=_fake_calls(log))
    assert len(more) == 3 and len(out.read_text(encoding='utf-8').splitlines()) == 9


def test_summary_reports_what_decides_a_private_pass(tmp_path):
    out = tmp_path / 'sweep.jsonl'
    rows = salt_sweep.sweep({}, salt_sweep.TASKS, salt_sweep.salt_labels(2), out, calls=_fake_calls([]))
    report = salt_sweep.summary(rows)
    assert report['dqi'] == {'runs': 2, 'passes': 2, 'cost_min': 3.0e11, 'cost_max': 3.0e11 * 1.0046,
                             'failed_shots_histogram': {'0': 1, '1': 1}}
    assert report['invsqrt']['runs'] == 2 and report['invsqrt']['passes'] == 1
    assert report['invsqrt']['worst_error_over_tolerance_max'] == 0.9988
    assert report['dfthcsos']['passes'] == 2


class _FakeMetric:
    """Records which files G0's parser reads; stands in for the Kaggle metric module."""

    def __init__(self):
        self.read = []

    def find_one(self, root, pattern, what, is_dir=False):
        return next(iter(root.glob(pattern)))

    def read_circuit(self, path, spec):
        self.read.append(path.name)
        return types.SimpleNamespace(num_registers=1)

    def read_npz(self, path, spec):
        self.read.append(path.name)
        return {'tree_edges': 'edges', 'U': 'u'}


def _submission(tmp_path):
    (tmp_path / 'dfthcsos').mkdir()
    for name in ('invsqrt.kmb', 'dqi.kmb', 'dfthcsos/angle_k_0.kmb', 'dfthcsos/angle_k_1.kmb',
                 'dfthcsos/submission.npz'):
        (tmp_path / name).write_bytes(b'x')
    return tmp_path


def test_parser_reads_only_the_named_task(tmp_path):
    metric = _FakeMetric()
    checked = parse_submission(_submission(tmp_path), metric, tasks=['dfthcsos'])
    assert sorted(metric.read) == ['angle_k_0.kmb', 'angle_k_1.kmb', 'submission.npz']
    assert set(checked) == {'angles', 'tree_edges', 'factorization'}
    assert checked['tree_edges'] == 'edges' and checked['factorization'] == {'U': 'u'}

    metric = _FakeMetric()
    assert set(parse_submission(tmp_path, metric, tasks=['invsqrt'])) == {'invsqrt'}
    assert metric.read == ['invsqrt.kmb']


def test_g0_still_parses_every_task(tmp_path):
    metric = _FakeMetric()
    checked = parse_submission(_submission(tmp_path), metric)
    assert list(checked) == ['invsqrt', 'dqi', 'angles', 'tree_edges', 'factorization']
    assert sorted(metric.read) == ['angle_k_0.kmb', 'angle_k_1.kmb', 'dqi.kmb', 'invsqrt.kmb', 'submission.npz']
    with pytest.raises(ValueError):
        parse_submission(tmp_path, metric, tasks=['chemistry'])
