# SPDX-License-Identifier: Apache-2.0
"""Candidate public-floor-20261203b: two public notebook outputs, pinned file by file (D-CLAUDE-20261203-05).

The stager itself is covered by test_public_portfolio.py and test_public_portfolio_mix.py. These
tests pin what is specific to this candidate: the files, the gate config, the runner and the
licence records.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from ledger.benchmark_health import declared_input_problems
from ledger.gates.runner import load_config
from ledger.registers import decision_rows
from ledger.run_manifest import vendored_circuit_licence_problems
from tasks.public_portfolio import gates, generate

REPO = Path(__file__).resolve().parents[1]
PIN_NAME = 'FLOOR-20261203B.json'
PIN_PATH = REPO / 'tasks/public_portfolio' / PIN_NAME
CANDIDATE = 'public-floor-20261203b'
CONFIG = REPO / f'configs/gates/{CANDIDATE}.yaml'
MIX_CONFIG = REPO / 'configs/gates/hermes-mix-20261113.yaml'
RUNNER = REPO / f'ledger/evidence/{CANDIDATE}/run_candidate.py'
RECORD = f'ledger/evidence/{CANDIDATE}/provenance.md'
PROVENANCE = REPO / RECORD
DECISION = REPO / 'docs/decisions/D-CLAUDE-20261203-05.md'
NOTICE = REPO / 'notices/59-public-floor-g.txt'

SOURCE = 'goodpjw-v53'
URL = 'https://www.kaggle.com/code/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285'
VERSION = '53'
INPUT_DIR = 'inputs/goodpjw2008/qcc-shorter-chemistry-loaders-lb-33-62285-v53'
OUTPUT_ZIP_SHA256 = '68f1187a1eaf63b5b1781e0584d3108b91ee218f5e4807e7d29d85217d5d6285'
# The 16 chemistry files come from a second notebook output, a new notebook of the first one's author; the
# invsqrt and dqi circuits keep the first.
CHEM_SOURCE = 'goodpjw-kink-v1'
CHEM_URL = 'https://www.kaggle.com/code/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62335'
CHEM_VERSION = '1'
CHEM_INPUT_DIR = 'inputs/goodpjw2008/qcc-past-the-one-norm-kink-lb-33-62335-v1'
CHEM_OUTPUT_ZIP_SHA256 = '6b62934c1c8f72cfa68b09aaf0677d74ef3b1a7c6cf79ab1e678cc57727a4b8d'
# The factor is a refit of manwithacat's, so his notebook's address and his dataset's NOTICE stay in the records.
HW_URL = 'https://www.kaggle.com/code/manwithacat/vqcc-hedge-wizardry-notebook'
HW_NOTICE_SHA256 = 'a50a239aec3d3bacce14822a7385a2a36044040d47b303ff1b409cc0bab8eae2'
INVSQRT = ('19ac00a3612d1d20489b842bd9b4796d2a7f8e174d67fe924612db7b58aca7e1', 300783)
DQI = ('3fb3bafb43fe78f55c2d3f8b8ca996dd20738f177992cef3fca227b481ffcc0f', 1014609960)
FACTOR = ('c3a2d3a400283524817bfcf3e4f20f6e344d347852693a2a102ed4d74b4087d2', 1855560)
ANGLE_PREFIXES = {0: 'f5edd89038c4a6a7', 1: '0022d6b17fa7d8d0', 2: 'e6b62ad9444b7f0a', 3: '6621eac21cddfff6',
                  4: '15a2330bf1c0cc04', 5: '7807ab5702bc1f41', 6: '29bf1b51036385e7', 7: 'b7724a543b5c462f',
                  8: '7d534d5933291ba6', 9: '9d40a82c915fffae', 10: '4ad6d88632e14af9', 11: '3ace884bffd51590',
                  12: '21c479b4f8dbd4cd', 13: '88502ccdbb219500', 14: '0c795ad2435783b5'}
# The one file this candidate replaces (public-floor-20261203) must not ride along; the other 17 stay.
OLD_PIN_PATH = REPO / 'tasks/public_portfolio/FLOOR-20261203.json'
OLD_FILES = {
    'dfthcsos/submission.npz': 'a15f8e887e366f83c5af9d6d2a7ec899d36886a1013111887354b9a43e03309a',
}


@pytest.fixture(scope='module')
def pin():
    return json.loads(PIN_PATH.read_text(encoding='utf-8'))


# --- the pin -------------------------------------------------------------------------------------


def test_pins_are_exact(pin):
    generate.validate_pin(pin)
    by_name = {f['dataset_file']: (f['sha256'], f['size_bytes']) for f in pin['files']}
    assert by_name['invsqrt.kmb'] == INVSQRT
    assert by_name['dqi.kmb'] == DQI
    assert by_name['dfthcsos__submission.npz'] == FACTOR
    assert {k: by_name[f'dfthcsos__angle_k_{k}.kmb'][0][:16] for k in range(15)} == ANGLE_PREFIXES
    assert len(pin['files']) == 18
    assert {f['output']: f['source'] for f in pin['files']} == {
        'invsqrt.kmb': SOURCE, 'dqi.kmb': SOURCE, 'dfthcsos/submission.npz': CHEM_SOURCE,
        **{f'dfthcsos/angle_k_{k}.kmb': CHEM_SOURCE for k in range(15)}}
    assert sum(f['kind'] == 'vendored_circuit' for f in pin['files']) == 17
    (npz,) = [f for f in pin['files'] if f['kind'] == 'package_input']
    assert npz['output'] == 'dfthcsos/submission.npz'


def test_task_map(pin):
    by_task: dict[str, set] = {}
    for f in pin['files']:
        by_task.setdefault(f['task'], set()).add(f['output'])
    assert by_task == {'invsqrt': {'invsqrt.kmb'}, 'dqi': {'dqi.kmb'},
                       'dfthcsos': {f'dfthcsos/angle_k_{k}.kmb' for k in range(15)} | {'dfthcsos/submission.npz'}}


def test_source_is_pinned_by_url_version_and_licence(pin):
    assert set(pin['sources']) == {SOURCE, CHEM_SOURCE}
    source = pin['sources'][SOURCE]
    assert (source['source_url'], source['version'], source['input_dir']) == (URL, VERSION, INPUT_DIR)
    assert source['licence'] == 'Apache-2.0' and source['output_zip_sha256'] == OUTPUT_ZIP_SHA256
    chem = pin['sources'][CHEM_SOURCE]
    assert (chem['source_url'], chem['version'], chem['input_dir']) == (CHEM_URL, CHEM_VERSION, CHEM_INPUT_DIR)
    assert chem['licence'] == 'Apache-2.0' and chem['output_zip_sha256'] == CHEM_OUTPUT_ZIP_SHA256
    assert chem['script_version_id'] == 377466437
    assert pin['licence_record'] == RECORD and pin['decision'] == 'D-CLAUDE-20261203-05'


def test_only_the_factor_differs_from_the_previous_floor(pin):
    assert not set(OLD_FILES.values()) & {f['sha256'] for f in pin['files']}
    old = {f['output']: f['sha256'] for f in json.loads(OLD_PIN_PATH.read_text(encoding='utf-8'))['files']}
    assert {o: old[o] for o in OLD_FILES} == OLD_FILES
    new = {f['output']: f['sha256'] for f in pin['files']}
    assert sorted(o for o in new if new[o] != old.get(o)) == sorted(OLD_FILES)
    assert set(new) == set(old) and new['dqi.kmb'] == old['dqi.kmb'] == DQI[0]


# --- gates ---------------------------------------------------------------------------------------


def _fake_kickmix(monkeypatch, num_qubits=36):
    import sys
    from types import ModuleType

    class Circuit:
        register_data = {'x': range(22)}

        def __init__(self):
            self.num_qubits = num_qubits

        @classmethod
        def from_file(cls, path):
            return cls()

        def operation_statistics(self):
            return SimpleNamespace(num_toffoli_like=3)

    module = ModuleType('kickmix')
    module.Circuit = Circuit
    monkeypatch.setitem(sys.modules, 'kickmix', module)


def test_invsqrt_hooks_check_this_pin_and_no_other(tmp_path, monkeypatch):
    blob = b'toy floor invsqrt\n' * 3
    toy = {'files': [{'task': 'invsqrt', 'output': 'invsqrt.kmb', 'size_bytes': len(blob),
                      'sha256': hashlib.sha256(blob).hexdigest()}]}
    monkeypatch.setattr(gates, 'floor_g_pin', lambda: toy)
    _fake_kickmix(monkeypatch)
    (tmp_path / 'invsqrt.kmb').write_bytes(blob)
    result = gates.g1_floor_g_invsqrt(tmp_path)
    assert result['status'] == 'PASS' and result['sha256'] == toy['files'][0]['sha256']
    assert result['num_qubits'] == 36
    assert gates.g1_invsqrt(tmp_path)['status'].startswith('FAIL')      # the v12 pin still guards v12
    assert gates.g1_mix_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the mix pin the mix
    assert gates.g1_floor_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the first floor pin its own
    assert gates.g1_floor_b_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the second floor pin its own
    assert gates.g1_floor_c_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the third floor pin its own
    assert gates.g1_floor_d_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the fourth floor pin its own
    assert gates.g1_floor_e_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the fifth floor pin its own
    assert gates.g1_floor_f_invsqrt(tmp_path)['status'].startswith('FAIL')  # and the sixth floor pin its own
    (tmp_path / 'invsqrt.kmb').write_bytes(b'x' * len(blob))
    assert gates.g1_floor_g_invsqrt(tmp_path)['status'].startswith('FAIL')
    assert gates.g2_floor_g_invsqrt(tmp_path)['status'].startswith('FAIL')


def test_floor_g_pin_is_the_committed_file():
    assert gates.floor_g_pin() == json.loads(PIN_PATH.read_text(encoding='utf-8'))


# --- gate config ---------------------------------------------------------------------------------


@pytest.fixture(scope='module')
def config():
    return load_config(CONFIG)


@pytest.fixture(scope='module')
def raw():
    return yaml.safe_load(CONFIG.read_text(encoding='utf-8'))


def test_config_gates_are_the_mix_gates_but_for_the_hook_and_the_chemistry_shots(config, raw):
    assert [g.id for g in config.gates] == ['G0', 'G1', 'G2', 'G3', 'G4', 'G5']
    assert [g.id for g in config.gates if g.waivable] == []
    mix = yaml.safe_load(MIX_CONFIG.read_text(encoding='utf-8'))
    mine = {g['id']: g for g in raw['gates']}
    theirs = {g['id']: g for g in mix['gates']}
    for gate in ('G0', 'G4', 'G5'):
        assert mine[gate] == theirs[gate]
    assert raw['salt_label'] == mix['salt_label']
    assert mine['G1']['params']['hooks'] == {'invsqrt': 'tasks.public_portfolio.gates:g1_floor_g_invsqrt',
                                             'dqi': 'tasks.dqi.gates:g1_smoke',
                                             'dfthcsos': 'tasks.dfthcsos.gates:g1_smoke'}
    assert mine['G2']['params']['hooks'] == {'invsqrt': 'tasks.public_portfolio.gates:g2_floor_g_invsqrt',
                                             'dqi': 'tasks.dqi.gates:g2_proxy',
                                             'dfthcsos': 'tasks.dfthcsos.gates:g2_proxy'}
    # 1,219 angle words x 64 shots each; the mix's factor has 1,220 words (78,080 shots).
    assert mine['G3']['params']['expected_shots'] == {'invsqrt': 200540928, 'dqi': 102400, 'dfthcsos': 78016}
    theirs['G3']['params']['expected_shots']['dfthcsos'] = 78016
    assert mine['G3'] == theirs['G3']


def test_config_generators_stage_from_this_pin(config):
    for task in generate.TASKS:
        assert config.generators[task] == ['{python}', '-m', 'tasks.public_portfolio.generate',
                                           '--pin', PIN_NAME, '--task', task, '--out', '{out}']


def test_config_inputs_equal_the_pins(config, pin):
    flat = {e['path']: (task, e) for task, entries in config.inputs.items() for e in entries}
    where = {SOURCE: (INPUT_DIR, URL, VERSION), CHEM_SOURCE: (CHEM_INPUT_DIR, CHEM_URL, CHEM_VERSION)}
    want = {f"{where[f['source']][0]}/{f['dataset_file']}": f for f in pin['files']}
    assert set(flat) == set(want)
    for path, (task, entry) in flat.items():
        pinned = want[path]
        assert task == pinned['task'] and entry['sha256'] == pinned['sha256']
        assert declared_input_problems(task, entry) == []
        if pinned['kind'] == 'vendored_circuit':
            assert entry == {'kind': 'vendored_circuit', 'path': path, 'sha256': pinned['sha256'],
                             'source_url': where[pinned['source']][1],
                             'version': where[pinned['source']][2], 'licence': 'Apache-2.0',
                             'licence_record': RECORD}
        else:
            assert entry == {'path': path, 'sha256': pinned['sha256']}
    assert vendored_circuit_licence_problems(config.inputs) == []
    assert 'k256' not in CONFIG.read_text(encoding='utf-8').lower()


# --- runner --------------------------------------------------------------------------------------


def _runner():
    spec = importlib.util.spec_from_file_location('public_floor_g_run_candidate', RUNNER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_runner_identity():
    run = _runner()
    assert run.CANDIDATE_ID == CANDIDATE and run.PARENT_ID == 'public-floor-20261203'
    assert run.CONFIG == CONFIG and run.SOURCE == PIN_PATH
    assert re.fullmatch(r'[0-9a-f]{64}', run.ZIP_SHA256) and run.ZIP_SIZE > 0
    for rel in ('tasks/public_portfolio', f'configs/gates/{CANDIDATE}.yaml',
                f'ledger/evidence/{CANDIDATE}/run_candidate.py', RECORD,
                'docs/decisions/D-CLAUDE-20261203-05.md', 'notices/59-public-floor-g.txt',
                'ledger/benchmark_health.py', 'ledger/gates', 'harness'):
        assert rel in run.CANDIDATE_PATHS
    assert f'ledger/evidence/{CANDIDATE}' not in run.CANDIDATE_PATHS


def test_runner_clean_tree_check_covers_every_hook_module(raw):
    """The G1 and G2 hooks are imported from the checkout, so a resumed run must refuse edits to them."""
    run = _runner()
    modules = {hook.split(':')[0].replace('.', '/') + '.py'
               for gate in raw['gates'] for hook in (gate.get('params') or {}).get('hooks', {}).values()}
    assert modules == {'tasks/public_portfolio/gates.py', 'tasks/dqi/gates.py', 'tasks/dfthcsos/gates.py'}
    for module in modules:
        assert any(module == p or module.startswith(p + '/') for p in run.CANDIDATE_PATHS), module


def test_runner_refuses_another_zip(tmp_path):
    other = tmp_path / 'other.zip'
    other.write_bytes(b'not the candidate')
    with pytest.raises(ValueError, match='expected the built candidate'):
        _runner().check_zip(other)


def test_runner_resumes_only_this_zip_at_the_recorded_revision(tmp_path):
    run = _runner()
    path = tmp_path / 'manifest.json'
    recorded = SimpleNamespace(zip_sha256=run.ZIP_SHA256, generator_commit='a' * 40)
    run.check_resume(recorded, 'a' * 40, path)
    with pytest.raises(ValueError, match='another zip'):
        run.check_resume(SimpleNamespace(zip_sha256='0' * 64, generator_commit='a' * 40), 'a' * 40, path)
    with pytest.raises(ValueError, match='HEAD is ' + 'b' * 40):
        run.check_resume(recorded, 'b' * 40, path)


def test_runner_refuses_to_resume_on_other_declared_inputs(tmp_path):
    run = _runner()
    path = tmp_path / 'manifest.json'
    inputs = {'invsqrt': [{'path': 'a', 'sha256': '1' * 64}]}
    other = {'invsqrt': [{'path': 'a', 'sha256': '2' * 64}]}
    gated = SimpleNamespace(zip_sha256=run.ZIP_SHA256, generator_commit='a' * 40, gates=['G0'],
                            declared_inputs=inputs)
    run.check_resume(gated, 'a' * 40, path, inputs)
    with pytest.raises(ValueError, match='other declared inputs'):
        run.check_resume(gated, 'a' * 40, path, other)
    # A manifest written before any gate ran has recorded no inputs yet; nothing can be stale.
    fresh = SimpleNamespace(zip_sha256=run.ZIP_SHA256, generator_commit='a' * 40, gates=[],
                            declared_inputs={})
    run.check_resume(fresh, 'a' * 40, path, inputs)


def test_runner_does_not_run_past_a_stop_boundary_that_is_already_cleared():
    run = _runner()
    cleared = SimpleNamespace(gate_cleared=lambda gate: gate in ('G0', 'G1', 'G2'))
    assert run.boundary_cleared(cleared, 'G2') and not run.boundary_cleared(cleared, 'G3')
    assert not run.boundary_cleared(cleared, None)


def test_runner_refuses_a_stop_boundary_that_names_no_gate(capsys):
    with pytest.raises(SystemExit):
        _runner().main(['--stop-after', 'G6'])
    assert 'invalid choice' in capsys.readouterr().err


def _upload_helper():
    spec = importlib.util.spec_from_file_location('public_floor_g_upload',
                                                  RUNNER.with_name('upload_submission.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_upload_helper_uploads_only_the_gated_bytes(tmp_path, monkeypatch, capsys):
    helper = _upload_helper()
    assert helper.GATED_SHA256 == _runner().ZIP_SHA256
    other = tmp_path / 'swapped.zip'
    other.write_bytes(b'not the gated zip')
    monkeypatch.setattr(helper, 'LOG', str(tmp_path / 'upload.log'))

    def no_kaggle(*args, **kwargs):
        raise AssertionError('the Kaggle CLI must not be called for other bytes')

    monkeypatch.setattr(helper, 'rows', no_kaggle)
    monkeypatch.setattr(helper.subprocess, 'run', no_kaggle)
    assert helper.main(['upload_submission.py', 'a message', str(other)]) == 1
    assert 'nothing uploaded' in capsys.readouterr().err
    # A second call from the same process gets a stage folder of its own instead of failing on the first one.
    assert helper.main(['upload_submission.py', 'a message', str(other)]) == 1
    assert len(list((tmp_path / 'upload-stage').iterdir())) == 2


def test_runner_pins_and_provenance_per_task():
    run = _runner()
    expected = run.pinned_files()
    assert expected['invsqrt'] == {'invsqrt.kmb': INVSQRT[0]}
    assert expected['dqi'] == {'dqi.kmb': DQI[0]}
    assert len(expected['dfthcsos']) == 16
    assert expected['dfthcsos']['dfthcsos/submission.npz'] == FACTOR[0]
    manifest = SimpleNamespace(tasks={t: SimpleNamespace(files=dict(f)) for t, f in expected.items()})
    run.check_pins(manifest)
    manifest.tasks['dqi'].files = {'dqi.kmb': '0' * 64}
    with pytest.raises(ValueError, match='dqi'):
        run.check_pins(manifest)
    for task, record in run.provenance().items():
        assert record.parent_url == (CHEM_URL if task == 'dfthcsos' else URL)
        assert record.licence == 'Apache-2.0' and 'not certified' in record.notes


def test_runner_refuses_uncommitted_candidate_paths(monkeypatch):
    run = _runner()
    monkeypatch.setattr(run.subprocess, 'check_output', lambda argv, **kw: '?? x\n')
    with pytest.raises(ValueError, match='commit the candidate'):
        run.check_committed()


# --- records -------------------------------------------------------------------------------------


def test_decision_records_the_direction_and_the_open_review():
    (row,) = [r for r in decision_rows(REPO) if r.id == 'D-CLAUDE-20261203-05']
    text = DECISION.read_text(encoding='utf-8')
    assert len([ln for ln in text.splitlines() if ln.strip()]) == 1
    for needle in ('2027-01-20', 'licen', 'deferred', 'D-HERMES-20261113-01', 'D-HERMES-20261126-01',
                   'D-CLAUDE-20261130-01', 'goodpjw2008', 'Elias T.-H. Shieh', 'maoxin123', 'konradbhopenottaken',
                   'jday96314', 'Syed Asad Ali', 'Aaron Flouro', 'aaronflouro/vqcc-33-62172-bundle', '19ac00a3', '3fb3bafb',
                   'c3a2d3a4', 'a15f8e88', 'manwithacat', 'James Barlow', 'jinusun', 'Yes, same rules',
                   'D-CLAUDE-20261203-01', 'not prize money',
                   'No gate is waived', 'waits for'):
        assert needle in text, needle
    assert row.date == '2026-12-03'


def test_provenance_names_every_pin_the_source_and_the_limits(pin):
    text = PROVENANCE.read_text(encoding='utf-8')
    for f in pin['files']:
        assert f['sha256'] in text and f['dataset_file'] in text
    assert URL in text and OUTPUT_ZIP_SHA256 in text
    assert CHEM_URL in text and CHEM_OUTPUT_ZIP_SHA256 in text and HW_NOTICE_SHA256 in text
    assert 'manwithacat' in text and 'James Barlow' in text and HW_URL in text
    assert 'jinusun' in text and 'Yes, same rules' in text and 'Past the One-Norm Kink' in text
    lowered = text.lower()
    assert 'not certified' in lowered and '2027-01-20' in text and 'D-CLAUDE-20261203-05' in text
    assert 'k256' in lowered and 'jday96314' in text and 'unconfirmed' in lowered
    assert 'not prize money' in lowered
    assert 'Aaron Flouro' in text and 'aaronflouro/vqcc-33-62172-bundle' in text and '5180d86561d996cbd5fcaca7e6a9968f03a1aea1a3a245cee823d0e54715c29f' in text


def test_notice_is_one_valid_bullet_file_that_names_the_original_builder_first():
    text = NOTICE.read_text(encoding='utf-8')
    lines = text.splitlines()
    assert text.endswith('\n') and all(line.startswith('- ') for line in lines)
    assert 'Syed Asad Ali' in lines[0] and 'must name "Syed Asad Ali" as the original' in lines[0]
    for needle in ('goodpjw2008', 'Elias T.-H. Shieh', 'maoxin123', 'konradbhopenottaken', 'Tony Li', 'ozertuu',
                   'Aaron Flouro', 'aaronflouro/vqcc-33-62172-bundle', '5180d86561d996cbd5fcaca7e6a9968f03a1aea1a3a245cee823d0e54715c29f', '[NOTICE begins]',
                   'Apache', URL, CHEM_URL, HW_URL, 'manwithacat', 'James Barlow', HW_NOTICE_SHA256, 'jinusun',
                   'Past the One-Norm Kink',
                   '[NOTICE excerpt begins]', '[NOTICE excerpt ends]'):
        assert needle in text, needle
