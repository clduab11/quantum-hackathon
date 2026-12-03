# SPDX-License-Identifier: Apache-2.0
"""The augmented-circuit generator and its first recipe (D-CLAUDE-20261202-11).

Three layers:

- the two edit kinds on kmx text lines, with toy lines and no kickmix;
- the committed recipe AUGMENT-INVSQRT-SHIEH.json against its own pins and against the pins of
  the candidates that already ship its parent and its result;
- the real thing, when kickmix and the pinned parent are on this machine: the recipe rebuilds the
  public invsqrt circuit 4c903fac byte for byte from c52e0b94, and the real G5 rebuild check passes
  it as an ``augmented_circuit`` from a clean worktree. Those tests skip elsewhere (CI holds no
  circuit files).
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import git
from ledger.benchmark_health import declared_input_problems, rebuild_in_clean_worktree
from ledger.gates.runner import load_config
from tasks.public_portfolio import augment

REPO = Path(__file__).resolve().parents[1]
RECIPE_NAME = 'AUGMENT-INVSQRT-SHIEH.json'
CONFIG = REPO / 'configs/gates/augment-invsqrt-shieh.yaml'
RECIPE = augment.load_recipe(RECIPE_NAME)
DATA = Path(os.environ.get('PUBLIC_FLOOR_PACKAGE_ROOT',
                           'C:/Users/cld-main/Desktop/ops/quantum-hackathon-phase0-data'))
PARENT = DATA.joinpath(*RECIPE['parent']['path'].split('/'))
SOURCES = ('tasks/__init__.py', 'tasks/public_portfolio/__init__.py', 'tasks/public_portfolio/augment.py',
           'tasks/public_portfolio/generate.py', 'tasks/public_portfolio/SOURCE.json',
           f'tasks/public_portfolio/{RECIPE_NAME}', RECIPE['change_record'])


def _have_kickmix() -> bool:
    try:
        import kickmix  # noqa: F401
    except Exception:
        return False
    return True


needs_real_inputs = pytest.mark.skipif(
    not (_have_kickmix() and PARENT.is_file()),
    reason='needs kickmix and the pinned parent circuit under the ops inputs folder')

NOTEBOOK = DATA.joinpath('inputs', 'goodpjw2008', 'qcc-shorter-chemistry-loaders-lb-33-40544-run376981251',
                         'source', RECIPE['patch_source']['read_from']['source_file'])

LINES = ['REGISTER q 4', 'X q0', 'CCX q0 q1 q2', 'HMR q2 b7', 'CCX q0 q1 q2 if b7', 'X q3', 'Z q1']


# --- deferred_repair ---------------------------------------------------------------------------


def test_deferred_repair_replaces_the_range_and_inserts_the_repayment_before_its_cut():
    patch = {'start': 3, 'stop': 4, 'body': ['S q0'],              # operation 3 is the repair
             'edits': [[5, [1], [7]], [5, [], [7]], [6, [0, 3], [7, 9]]]}
    out = augment.deferred_repair(LINES, [patch])
    assert out == ['REGISTER q 4', 'X q0', 'CCX q0 q1 q2', 'HMR q2 b7', 'S q0', 'X q3',
                   'Z q1 if b7', 'NEG if b7', 'Z q1',
                   'PUSH_CONDITION if b7', 'PUSH_CONDITION if b9', 'CZ q0 q3',
                   'POP_CONDITION', 'POP_CONDITION']


def test_a_repayment_gate_may_sit_at_either_end_of_a_replaced_range():
    """The published patches place gates exactly at `stop`; `start` is as harmless."""
    patch = {'start': 1, 'stop': 3, 'body': [], 'edits': [[1, [0], [7]], [3, [1], [7]]]}
    assert augment.deferred_repair(LINES, [patch]) == [
        'REGISTER q 4', 'X q0', 'Z q0 if b7', 'Z q1 if b7', 'CCX q0 q1 q2 if b7', 'X q3', 'Z q1']


def test_deferred_repair_with_an_empty_body_removes_the_range():
    out = augment.deferred_repair(LINES, [{'start': 3, 'stop': 4, 'body': [], 'edits': []}])
    assert out == [line for line in LINES if line != 'CCX q0 q1 q2 if b7']


def test_deferred_repair_counts_operations_without_register_lines_and_drops_blank_lines():
    lines = ['REGISTER q 2', '', 'X q0', 'APPEND_TO_REGISTER q 1', 'X q1']
    out = augment.deferred_repair(lines, [{'start': 1, 'stop': 2, 'body': ['Z q1'], 'edits': []}])
    assert out == ['REGISTER q 2', 'APPEND_TO_REGISTER q 1', 'X q0', 'Z q1']


@pytest.mark.parametrize('patches, message', [
    ([{'start': 4, 'stop': 99, 'body': [], 'edits': []}], 'does not fit'),
    ([{'start': 2, 'stop': 2, 'body': [], 'edits': []}], 'does not fit'),
    ([{'start': 1, 'stop': 4, 'body': [], 'edits': []},
      {'start': 3, 'stop': 5, 'body': [], 'edits': []}], 'overlap'),
    ([{'start': 1, 'stop': 2, 'body': [], 'edits': [[99, [0], [7]]]}], 'outside'),
    ([{'start': 1, 'stop': 2, 'body': [], 'edits': [[2, [0, 1, 2], [7]]]}], '0 to 2 qubits'),
    ([{'start': 1, 'stop': 2, 'body': [], 'edits': [[2, [0], []]]}], 'at least one bit'),
    # A repayment gate placed strictly inside a replaced range would vanish without a trace.
    ([{'start': 1, 'stop': 4, 'body': [], 'edits': [[2, [0], [7]]]}], 'lies inside the replaced range'),
    ([{'start': 1, 'stop': 3, 'body': [], 'edits': []},
      {'start': 4, 'stop': 5, 'body': [], 'edits': [[2, [0], [7]]]}], 'lies inside the replaced range'),
])
def test_deferred_repair_refuses_patches_that_do_not_fit(patches, message):
    with pytest.raises(augment.RecipeError, match=message):
        augment.deferred_repair(LINES, patches)


# --- line_edits --------------------------------------------------------------------------------


def test_line_edits_replace_only_where_the_old_lines_are_found():
    edits = [[1, ['X q0'], ['Y q0', 'Z q0']], [6, [], ['T q1']]]
    out = augment.line_edits(LINES, edits)
    assert out == ['REGISTER q 4', 'Y q0', 'Z q0', 'CCX q0 q1 q2', 'HMR q2 b7', 'CCX q0 q1 q2 if b7',
                   'X q3', 'T q1', 'Z q1']
    assert augment.line_edits(LINES, list(reversed(edits))) == out   # order of the list is irrelevant


@pytest.mark.parametrize('edits, message', [
    ([[1, ['X q1'], ['Y q0']]], 'are not there'),
    ([[99, [], ['Y q0']]], 'are not there'),
    ([[1, ['X q0', 'CCX q0 q1 q2'], ['Y q0']], [2, ['CCX q0 q1 q2'], ['Z q0']]], 'overlap'),
])
def test_line_edits_refuse_an_edit_that_does_not_match_the_circuit(edits, message):
    with pytest.raises(augment.RecipeError, match=message):
        augment.line_edits(LINES, edits)


def test_an_unknown_step_kind_is_refused():
    with pytest.raises(augment.RecipeError, match='unknown step kind'):
        augment.apply_step(LINES, {'kind': 'search'})


# --- the committed recipe ----------------------------------------------------------------------


def test_the_committed_recipe_is_valid_and_its_patch_data_matches_its_pin():
    augment.validate_recipe(RECIPE)
    assert RECIPE['patch_source']['patch_data_sha256'] == augment.patch_data_sha256(RECIPE)
    assert [step['kind'] for step in RECIPE['steps']] == ['deferred_repair', 'line_edits']
    assert len(RECIPE['steps'][0]['patches']) == 3 and len(RECIPE['steps'][1]['edits']) == 7
    # The chain is closed: parent -> c04bf1d0 -> result, each step naming both ends.
    first, second = RECIPE['steps']
    assert first['src_sha256'] == RECIPE['parent']['sha256']
    assert first['dst_sha256'] == second['src_sha256'] and second['dst_sha256'] == RECIPE['result']['sha256']
    assert first['dst_sha256'].startswith('c04bf1d0')


def test_the_recipe_names_where_the_patch_lists_were_read_and_whose_they_are():
    source = RECIPE['patch_source']
    assert 'Elias T.-H. Shieh' in source['author'] and source['licence'] == 'Apache-2.0'
    read = source['read_from']
    assert read['source_url'].startswith('https://www.kaggle.com/code/goodpjw2008/')
    assert read['version'] == '50' and read['run_id'] == 376981251 and read['cells'] == {'DEFER': 12, 'PASS2': 13}
    assert len(read['source_file_sha256']) == 64
    for key in ('licence_record', 'change_record'):
        assert (REPO / RECIPE[key]).is_file(), RECIPE[key]


@pytest.mark.skipif(not NOTEBOOK.is_file(), reason='needs the saved notebook source under the ops inputs folder')
def test_the_patch_lists_are_the_literals_of_the_saved_notebook():
    """The committed extractor, run on the saved notebook, gives the fingerprint the recipe pins,
    the source file hash the recipe and the gate config name, and the same edit data."""
    path = REPO / 'ledger/evidence/augment-invsqrt-shieh/extract_patch_lists.py'
    spec = importlib.util.spec_from_file_location('extract_patch_lists', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    found = module.extract(NOTEBOOK)
    read = RECIPE['patch_source']['read_from']
    assert found['patch_data_sha256'] == RECIPE['patch_source']['patch_data_sha256']
    assert found['source_file_sha256'] == read['source_file_sha256']
    assert found['cells'] == read['cells']
    assert found['DEFER'] == RECIPE['steps'][0]['patches']
    assert found['PASS2']['edits'] == RECIPE['steps'][1]['edits']
    assert (found['PASS2']['src'], found['PASS2']['dst']) == (
        RECIPE['steps'][1]['src_sha256'], RECIPE['result']['sha256'])


def test_the_recipe_parent_and_result_are_the_circuits_two_shipped_candidates_pin():
    """The parent is the invsqrt of public-floor-20261201 and the result is the invsqrt of
    public-floor-20261202 (and of submission-016): the recipe adds nothing of its own."""
    def invsqrt_pin(name):
        pin = json.loads((REPO / 'tasks/public_portfolio' / name).read_text(encoding='utf-8'))
        entry = next(e for e in pin['files'] if e['task'] == 'invsqrt')
        holder = pin['sources'][entry['source']] if 'sources' in pin else pin
        return entry, f"{holder['input_dir']}/{entry['dataset_file']}"
    parent, parent_path = invsqrt_pin(RECIPE['parent']['pin'])
    assert (RECIPE['parent']['sha256'], RECIPE['parent']['size_bytes'], RECIPE['parent']['path']) == (
        parent['sha256'], parent['size_bytes'], parent_path)
    assert parent['sha256'].startswith('c52e0b94')
    shipped, _ = invsqrt_pin('FLOOR-20261202.json')
    assert (RECIPE['result']['sha256'], RECIPE['result']['size_bytes']) == (
        shipped['sha256'], shipped['size_bytes'])
    assert shipped['sha256'].startswith('4c903fac')


@pytest.mark.parametrize('mutate, message', [
    (lambda r: r.update(schema=2), 'unsupported recipe schema'),
    (lambda r: r.update(task='chemistry'), 'unsupported task'),
    (lambda r: r['parent'].update(sha256='c52e0b94'), 'parent needs a 64-hex sha256'),
    (lambda r: r['parent'].update(path='../invsqrt.kmb'), 'plain relative path'),
    (lambda r: r['parent'].update(path='inputs/x/factor.npz'), 'parent path must be a .kmb circuit'),
    (lambda r: r['result'].update(size_bytes=0), 'result needs a positive size_bytes'),
    (lambda r: r.update(output='dqi.kmb'), 'does not belong to task invsqrt'),
    (lambda r: r.update(output='invsqrt.npz'), 'output must be a .kmb circuit'),
    (lambda r: r['result'].update(sha256=r['parent']['sha256']), 'the result is the parent'),
    (lambda r: r.update(steps=[]), 'non-empty "steps"'),
    (lambda r: r['steps'][0].update(kind='search'), 'unknown kind'),
    (lambda r: r['steps'][1].update(edits=[]), 'non-empty "edits"'),
    (lambda r: r['steps'][1].update(dst_sha256='ab' * 32), 'not the result'),
    (lambda r: r['steps'][0]['patches'][0].update(start=6452), 'patch_data_sha256 does not match'),
    (lambda r: r['steps'][0].update(patches=[{}]), 'a patch needs integer start and stop'),
    (lambda r: r['steps'][0]['patches'][0].update(body='X q0'), 'a patch needs integer start and stop'),
    (lambda r: r['steps'][0]['patches'][0].update(start=6451.0), 'a patch needs integer start and stop'),
    (lambda r: r['steps'][0]['patches'][0]['edits'].append([1, [0]]), 'a repair edit is'),
    (lambda r: r['steps'][0]['patches'][0]['edits'].append([1, ['q0'], [7]]), 'a repair edit is'),
    (lambda r: r['steps'][1]['edits'].append([1.5, [], ['X q0']]), 'a line edit is'),
    (lambda r: r['steps'][1]['edits'].append([1, 'X q0', ['X q0']]), 'a line edit is'),
    (lambda r: r['steps'][1]['edits'].append([-1, [], ['X q0']]), 'a line edit is'),
])
def test_a_malformed_or_edited_recipe_is_refused(mutate, message):
    recipe = copy.deepcopy(RECIPE)
    mutate(recipe)
    with pytest.raises(augment.RecipeError, match=message):
        augment.validate_recipe(recipe)


@pytest.mark.parametrize('name', ['../SOURCE.json', 'sub/NAME.json', 'NAME.txt', '', 'C:/x.json'])
def test_a_recipe_name_must_be_a_bare_json_file_beside_the_generator(name):
    with pytest.raises(augment.RecipeError, match='bare NAME.json'):
        augment.load_recipe(name)


def test_build_refuses_a_parent_that_is_missing_or_not_the_pinned_bytes(tmp_path):
    with pytest.raises(augment.RecipeError, match='parent circuit is missing'):
        augment.build(RECIPE, tmp_path / 'data', tmp_path / 'out')
    parent = tmp_path.joinpath('data', *RECIPE['parent']['path'].split('/'))
    parent.parent.mkdir(parents=True)
    parent.write_bytes(b'not the pinned circuit')
    with pytest.raises(augment.RecipeError, match='the recipe pins'):
        augment.build(RECIPE, tmp_path / 'data', tmp_path / 'out')
    assert not (tmp_path / 'out').exists()        # nothing is written before the parent checks out


# --- the gate config of the proof candidate ------------------------------------------------------


def test_the_proof_config_declares_the_parent_as_an_augmented_circuit():
    config = load_config(CONFIG)
    assert config.generators['invsqrt'] == ['{python}', '-m', 'tasks.public_portfolio.augment',
                                            '--recipe', RECIPE_NAME, '--out', '{out}']
    (entry,) = config.inputs['invsqrt']
    assert declared_input_problems('invsqrt', entry) == []
    assert entry['kind'] == 'augmented_circuit'
    assert (entry['path'], entry['sha256']) == (RECIPE['parent']['path'], RECIPE['parent']['sha256'])
    assert (entry['source_url'], entry['version'], entry['licence']) == (
        RECIPE['parent']['source_url'], RECIPE['parent']['version'], 'Apache-2.0')
    assert entry['output'] == RECIPE['output']
    assert entry['licence_record'] == RECIPE['licence_record']
    assert entry['change_record'] == RECIPE['change_record']
    # The patch lists are borrowed: their source is declared and held to the borrowed-source checks.
    read = RECIPE['patch_source']['read_from']
    assert entry['change_sources'] == [{'source_url': read['source_url'], 'version': read['version'],
                                        'licence': RECIPE['patch_source']['licence'],
                                        'sha256': read['source_file_sha256']}]
    # The other two tasks are the shipped candidate's, unchanged.
    shipped = yaml.safe_load((REPO / 'configs/gates/public-floor-20261202.yaml').read_text(encoding='utf-8'))
    raw = yaml.safe_load(CONFIG.read_text(encoding='utf-8'))
    for task in ('dqi', 'dfthcsos'):
        assert raw['inputs'][task] == shipped['inputs'][task]
        assert raw['generators'][task] == shipped['generators'][task]
    assert raw['gates'] == shipped['gates']


# --- the real rebuild ----------------------------------------------------------------------------


@needs_real_inputs
def test_the_recipe_rebuilds_the_shipped_invsqrt_byte_for_byte(tmp_path):
    report = augment.build(RECIPE, DATA, tmp_path / 'out')
    built = tmp_path / 'out' / 'invsqrt.kmb'
    assert hashlib.sha256(built.read_bytes()).hexdigest() == RECIPE['result']['sha256']
    assert report['step_sha256'] == [RECIPE['steps'][0]['dst_sha256'], RECIPE['result']['sha256']]
    assert sorted(p.name for p in (tmp_path / 'out').iterdir()) == ['invsqrt.kmb']   # no stray files
    with pytest.raises(FileExistsError, match='refusing to overwrite'):
        augment.build(RECIPE, DATA, tmp_path / 'out')


@needs_real_inputs
def test_the_real_g5_rebuild_passes_the_recipe_as_an_augmented_circuit(tmp_path):
    """The G5 core, with the real generator argv and the real declared input, from a clean
    worktree of a repository that holds exactly the committed generator files."""
    repo = tmp_path / 'repo'
    for rel in SOURCES:
        target = repo / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(REPO / rel, target)
    git(repo, 'init', '-q', '-b', 'main')
    git(repo, 'config', 'user.email', 'test@example.invalid')
    git(repo, 'config', 'user.name', 'test')
    git(repo, 'config', 'core.autocrlf', 'false')
    git(repo, 'add', '.')
    git(repo, 'commit', '-q', '-m', 'generator and recipe')
    commit = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=repo, capture_output=True, text=True,
                            check=True).stdout.strip()
    config = load_config(CONFIG)
    inputs = {'invsqrt': config.inputs['invsqrt']}
    expected = {'invsqrt': {'invsqrt.kmb': RECIPE['result']['sha256']}}
    result = rebuild_in_clean_worktree(commit, {'invsqrt': config.generators['invsqrt']}, expected,
                                       repo=repo, inputs=inputs, package_root=DATA)
    assert result['status'] == 'PASS', result
    assert result['augmented_circuits'] == {'invsqrt.kmb': RECIPE['parent']['path']}
    assert result['vendored_circuits'] == {} and result['tasks']['invsqrt']['copied'] == {}
    # The same rebuild fails when the manifest expects any other bytes.
    wrong = {'invsqrt': {'invsqrt.kmb': RECIPE['parent']['sha256']}}
    result = rebuild_in_clean_worktree(commit, {'invsqrt': config.generators['invsqrt']}, wrong,
                                       repo=repo, inputs=inputs, package_root=DATA)
    assert result['status'].startswith('FAIL: rebuild differs for invsqrt'), result['status']
