# SPDX-License-Identifier: Apache-2.0
"""Build an augmented circuit: a hash-pinned public parent changed by committed, deterministic edits.

    python -m tasks.public_portfolio.augment --recipe NAME.json --out DIR [--data ROOT]

This is the generator behind a declared input of kind ``augmented_circuit`` (D-HERMES-20261126-01).
A recipe is a bare JSON file beside this module. It pins one parent circuit (path beneath
``<data>``, size and SHA-256), lists the edit steps in order, and pins the SHA-256 and size of the
result. Nothing here searches or chooses: the same parent and recipe always give the same bytes.

The edits work on the circuit's kmx text, one operation per line. Two step kinds exist:

``deferred_repair``  (the rewrite of cell 12 of goodpjw2008's notebook, version 50; the patches
    are Elias T.-H. Shieh's, Apache-2.0) Operations are counted without the REGISTER lines. Each
    patch replaces operations ``start`` to ``stop - 1`` by ``body`` and inserts, before operation
    index ``cut`` of the parent, a NEG, Z or CZ gate (zero, one or two qubits) conditioned on the
    listed measurement bits.
``line_edits``  (the rewrite of cell 13 of the same notebook) Each edit ``[index, old, new]``
    replaces the lines ``old`` found at line ``index`` of the full text, REGISTER lines included,
    by ``new``. An edit whose ``old`` lines are not there stops the build.

Between steps the text is written to kmb and read back, as the source notebook does, and a step
that names ``dst_sha256`` must hit it. The result is checked against the recipe before anything
is written under ``--out``; it is then written to ``<name>.partial``, hashed once more and renamed.
An occupied output is never overwritten, and like the stager this module never deletes: if that
last hash fails, the ``.partial`` stays for inspection. ``--data``
defaults to $VQCC_DATA; no network. kickmix converts between kmb and kmx.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from pathlib import Path, PurePosixPath

TASKS = ('invsqrt', 'dqi', 'dfthcsos')
REGISTER_PREFIXES = ('APPEND_TO_REGISTER', 'REGISTER')
PARTIAL = '.partial'
_HEX = re.compile(r'[0-9a-f]{64}')
_RECIPE_NAME = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]*\.json')
# Gate name by number of qubits in a deferred-repair edit: a bare sign, Z on one wire, CZ on two.
REPAIR_GATES = ('NEG', 'Z', 'CZ')


class RecipeError(ValueError):
    """The recipe is malformed, or the circuit it meets is not the one it was written for."""


# --- The two edit kinds, on kmx text lines (no kickmix needed) -----------------------------------


def split_registers(lines: list[str]) -> tuple[list[str], list[str]]:
    """(register lines, operation lines); blank lines are dropped, as the source rewrite does."""
    registers = [line for line in lines if line.startswith(REGISTER_PREFIXES)]
    operations = [line for line in lines if line.strip() and not line.startswith(REGISTER_PREFIXES)]
    return registers, operations


def repair_lines(qubits: list[int], bits: list[int]) -> list[str]:
    """The kmx lines of one repayment gate on `qubits`, run only when every bit in `bits` is 1."""
    if not 0 <= len(qubits) < len(REPAIR_GATES) or not bits:
        raise RecipeError(f'a repair edit needs 0 to 2 qubits and at least one bit, got {qubits} {bits}')
    gate = ' '.join((REPAIR_GATES[len(qubits)], *(f'q{q}' for q in qubits)))
    if len(bits) == 1:
        return [f'{gate} if b{bits[0]}']
    return [f'PUSH_CONDITION if b{b}' for b in bits] + [gate] + ['POP_CONDITION'] * len(bits)


def deferred_repair(lines: list[str], patches: list[dict]) -> list[str]:
    """Replace each patch's operation range by its body and insert its repayment gates."""
    registers, operations = split_registers(lines)
    inserts: dict[int, list[str]] = {}
    starts: dict[int, dict] = {}
    for patch in patches:
        start, stop = patch['start'], patch['stop']
        if not 0 <= start < stop <= len(operations) or start in starts:
            raise RecipeError(f'patch range {start}..{stop} does not fit {len(operations)} operations')
        starts[start] = patch
        for cut, qubits, bits in patch['edits']:
            if not 0 <= cut <= len(operations):
                raise RecipeError(f'repair cut {cut} is outside the {len(operations)} operations')
            inserts.setdefault(cut, []).extend(repair_lines(qubits, bits))
    ordered = sorted(starts)
    for left, right in zip(ordered, ordered[1:]):
        if starts[left]['stop'] > right:
            raise RecipeError(f'patch ranges starting at {left} and {right} overlap')
    for cut in inserts:  # a gate placed inside a range that is replaced would vanish unseen
        for start in ordered:
            if start < cut < starts[start]['stop']:
                raise RecipeError(f'repair cut {cut} lies inside the replaced range '
                                  f'{start}..{starts[start]["stop"]}')
    out, index = list(registers), 0
    while index <= len(operations):
        out.extend(inserts.get(index, []))
        if index in starts:
            out.extend(starts[index]['body'])
            index = starts[index]['stop']
        else:
            if index < len(operations):
                out.append(operations[index])
            index += 1
    return out


def line_edits(lines: list[str], edits: list[list]) -> list[str]:
    """Apply `[index, old, new]` replacements, last first, each only where `old` is found."""
    out = list(lines)
    previous_start = None
    for index, old, new in sorted(edits, key=lambda edit: -edit[0]):
        if previous_start is not None and index + len(old) > previous_start:
            raise RecipeError(f'line edits at {index} and {previous_start} overlap')
        if not 0 <= index <= len(out) or out[index:index + len(old)] != old:
            raise RecipeError(f'line edit at {index}: the lines to replace are not there')
        out[index:index + len(old)] = new
        previous_start = index
    return out


def apply_step(lines: list[str], step: dict) -> list[str]:
    if step.get('kind') == 'deferred_repair':
        return deferred_repair(lines, step['patches'])
    if step.get('kind') == 'line_edits':
        return line_edits(lines, step['edits'])
    raise RecipeError(f'unknown step kind {step.get("kind")!r}')


# --- The recipe ----------------------------------------------------------------------------------


def load_recipe(name: str) -> dict:
    """The recipe `name`, a bare JSON file name beside this module (no paths, no traversal)."""
    if not isinstance(name, str) or not _RECIPE_NAME.fullmatch(name) or '..' in name:
        raise RecipeError(f'--recipe {name!r} must be a bare NAME.json file beside the generator')
    return json.loads(Path(__file__).with_name(name).read_text(encoding='utf-8'))


def canonical(value) -> bytes:
    """One byte form for a JSON value, so its SHA-256 is stable across writers."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def _safe_relative(text, what: str) -> PurePosixPath:
    if (not isinstance(text, str) or not text or '\\' in text or ':' in text or text.startswith('/')
            or any(part in ('', '.', '..') for part in text.split('/'))):
        raise RecipeError(f'{what} {text!r} must be a plain relative path without traversal')
    return PurePosixPath(text)


def _is_hash(value) -> bool:
    return isinstance(value, str) and bool(_HEX.fullmatch(value))


def _is_index(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_list_of(value, kind) -> bool:
    return isinstance(value, list) and all(isinstance(item, kind) and not isinstance(item, bool)
                                           for item in value)


def step_shape_problems(number: int, step: dict) -> list[str]:
    """Problems with the shape of one step's edit data, so a malformed recipe is refused by name
    before any circuit is read."""
    problems: list[str] = []
    if step.get('kind') == 'deferred_repair':
        for patch in step.get('patches') or []:
            if (not isinstance(patch, dict) or not _is_index(patch.get('start'))
                    or not _is_index(patch.get('stop')) or not _is_list_of(patch.get('body'), str)
                    or not isinstance(patch.get('edits'), list)):
                problems.append(f'step {number}: a patch needs integer start and stop, a body '
                                'list of lines and an edits list')
                continue
            for edit in patch['edits']:
                if (not isinstance(edit, list) or len(edit) != 3 or not _is_index(edit[0])
                        or not _is_list_of(edit[1], int) or not _is_list_of(edit[2], int)):
                    problems.append(f'step {number}: a repair edit is [cut, [qubits], [bits]]')
                    break
    elif step.get('kind') == 'line_edits':
        for edit in step.get('edits') or []:
            if (not isinstance(edit, list) or len(edit) != 3 or not _is_index(edit[0])
                    or not _is_list_of(edit[1], str) or not _is_list_of(edit[2], str)):
                problems.append(f'step {number}: a line edit is [index, [old lines], [new lines]]')
                break
    return problems


def validate_recipe(recipe: dict) -> None:
    """Fail closed on a malformed recipe. Raises RecipeError listing every problem."""
    problems: list[str] = []
    if not isinstance(recipe, dict):
        raise RecipeError('a recipe must be a JSON object')
    if recipe.get('schema') != 1:
        problems.append(f'unsupported recipe schema {recipe.get("schema")!r}')
    if recipe.get('task') not in TASKS:
        problems.append(f'unsupported task {recipe.get("task")!r}')
    for key in ('parent', 'result'):
        block = recipe.get(key)
        if not isinstance(block, dict) or not _is_hash(block.get('sha256')):
            problems.append(f'{key} needs a 64-hex sha256')
        elif not isinstance(block.get('size_bytes'), int) or block['size_bytes'] <= 0:
            problems.append(f'{key} needs a positive size_bytes')
    parent, result = recipe.get('parent') or {}, recipe.get('result') or {}
    if isinstance(parent, dict):
        try:
            path = _safe_relative(parent.get('path'), 'parent path')
            if path.suffix != '.kmb':
                problems.append('parent path must be a .kmb circuit')
        except RecipeError as exc:
            problems.append(str(exc))
    try:
        output = _safe_relative(recipe.get('output'), 'output')
        if output.suffix != '.kmb':
            problems.append('output must be a .kmb circuit')
        elif recipe.get('task') in TASKS and output.parts[0].removesuffix('.kmb') != recipe['task']:
            problems.append(f'output {recipe.get("output")!r} does not belong to task {recipe["task"]}')
    except RecipeError as exc:
        problems.append(str(exc))
    if (isinstance(parent, dict) and isinstance(result, dict) and _is_hash(parent.get('sha256'))
            and parent.get('sha256') == result.get('sha256')):
        problems.append('the result is the parent: an unchanged circuit is vendored, not augmented')
    steps = recipe.get('steps')
    if not isinstance(steps, list) or not steps or not all(isinstance(s, dict) for s in steps):
        problems.append('a recipe needs a non-empty "steps" list of objects')
    else:
        for number, step in enumerate(steps, 1):
            data_key = {'deferred_repair': 'patches', 'line_edits': 'edits'}.get(step.get('kind'))
            if data_key is None:
                problems.append(f'step {number}: unknown kind {step.get("kind")!r}')
            elif not isinstance(step.get(data_key), list) or not step[data_key]:
                problems.append(f'step {number}: needs a non-empty "{data_key}" list')
            else:
                problems.extend(step_shape_problems(number, step))
            for key in ('src_sha256', 'dst_sha256'):
                if key in step and not _is_hash(step[key]):
                    problems.append(f'step {number}: {key} must be 64 lower-case hex characters')
        last = steps[-1].get('dst_sha256')
        if isinstance(result, dict) and last is not None and last != result.get('sha256'):
            problems.append('the last step names a dst_sha256 that is not the result')
        pinned = (recipe.get('patch_source') or {}).get('patch_data_sha256')
        if pinned is not None and pinned != patch_data_sha256(recipe):
            problems.append('patch_data_sha256 does not match the patch data in "steps"')
    if problems:
        raise RecipeError('; '.join(problems))


def patch_data_sha256(recipe: dict) -> str:
    """SHA-256 of the edit data alone, in canonical JSON: the fingerprint a provenance record
    pins, so the committed patch lists can be checked against the source they were read from."""
    data = [{k: v for k, v in step.items() if k in ('kind', 'patches', 'edits')}
            for step in recipe.get('steps', [])]
    return hashlib.sha256(canonical(data)).hexdigest()


# --- kmb <-> kmx text (kickmix) ------------------------------------------------------------------


def kmb_to_lines(path: Path) -> list[str]:
    import kickmix

    buffer = io.BytesIO()
    kickmix.Circuit.from_file(str(path), 'kmb').to_file(buffer, format='kmx')
    return buffer.getvalue().decode().splitlines()


def lines_to_kmb(lines: list[str], path: Path) -> None:
    import kickmix

    kickmix.Circuit('\n'.join(lines) + '\n').to_file(str(path), format='kmb')


def _hash_file(path: Path) -> tuple[str, int]:
    digest, size = hashlib.sha256(), 0
    with path.open('rb') as stream:
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


# --- Build ---------------------------------------------------------------------------------------


def build(recipe: dict, data: Path, out: Path) -> dict:
    """Check the parent, run every step, check the result, then place it under `out`."""
    validate_recipe(recipe)
    parent = Path(data).joinpath(*PurePosixPath(recipe['parent']['path']).parts)
    if not parent.is_file():
        raise RecipeError(f'parent circuit is missing at {parent}')
    digest, size = _hash_file(parent)
    if (digest, size) != (recipe['parent']['sha256'], recipe['parent']['size_bytes']):
        raise RecipeError(f'parent {parent} has SHA-256 {digest} and {size} bytes; the recipe pins '
                          f'{recipe["parent"]["sha256"]} and {recipe["parent"]["size_bytes"]}')
    out = Path(out)
    destination = out.joinpath(*PurePosixPath(recipe['output']).parts)
    partial = destination.with_name(destination.name + PARTIAL)
    for taken in (destination, partial):
        if taken.exists() or taken.is_symlink():
            raise FileExistsError(f'{taken} already exists; refusing to overwrite')
    hashes = []
    with tempfile.TemporaryDirectory(prefix='augment-') as scratch:
        current, current_hash = parent, digest
        for number, step in enumerate(recipe['steps'], 1):
            if step.get('src_sha256', current_hash) != current_hash:
                raise RecipeError(f'step {number} expects {step["src_sha256"]}, got {current_hash}')
            lines = apply_step(kmb_to_lines(current), step)
            current = Path(scratch) / f'step{number}.kmb'
            lines_to_kmb(lines, current)
            current_hash, size = _hash_file(current)
            hashes.append(current_hash)
            if step.get('dst_sha256', current_hash) != current_hash:
                raise RecipeError(f'step {number} built {current_hash}, the recipe pins '
                                  f'{step["dst_sha256"]}')
        if (current_hash, size) != (recipe['result']['sha256'], recipe['result']['size_bytes']):
            raise RecipeError(f'built {current_hash} ({size} bytes); the recipe pins '
                              f'{recipe["result"]["sha256"]} ({recipe["result"]["size_bytes"]} bytes)')
        destination.parent.mkdir(parents=True, exist_ok=True)
        with current.open('rb') as src, partial.open('xb') as dst:
            dst.write(src.read())
    if _hash_file(partial) != (current_hash, size):
        raise RecipeError(f'{partial} changed while it was written')
    partial.rename(destination)
    return {'task': recipe['task'], 'output': recipe['output'], 'parent_sha256': digest,
            'step_sha256': hashes, 'sha256': current_hash, 'size_bytes': size}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--recipe', required=True, help='a bare NAME.json beside this module')
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--data', type=Path, default=None,
                        help='package root holding the parent (default: $VQCC_DATA)')
    args = parser.parse_args(argv)
    data = args.data or (Path(os.environ['VQCC_DATA']) if os.environ.get('VQCC_DATA') else None)
    if data is None:
        parser.error('--data or $VQCC_DATA is required')
    try:
        report = build(load_recipe(args.recipe), data, args.out)
    except (ValueError, OSError) as exc:
        print(f'error: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == '__main__':
    sys.exit(main())
