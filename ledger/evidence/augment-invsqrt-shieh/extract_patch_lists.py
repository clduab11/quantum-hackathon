# SPDX-License-Identifier: Apache-2.0
"""Read Elias T.-H. Shieh's two invsqrt patch lists out of a saved public notebook, as data.

    python extract_patch_lists.py NOTEBOOK.ipynb OUT.json

The notebook is goodpjw2008's "QCC | Shorter Chemistry Loaders | LB 33.40544", version 50
(Apache-2.0 by its own text), saved with `kaggle kernels pull`. Its code cells 12 and 13 hold two
JSON literals, `DEFER` and `PASS2`, which the notebook credits to Elias T.-H. Shieh
("VQCC 33.40 SOTA | Deferred Phase-Repair via Clifford Repayment", Apache-2.0). This script
parses the cells with `ast` and never executes them. It writes the two literals, unchanged, with
the SHA-256 of the notebook file they were read from, so the committed recipe
`tasks/public_portfolio/AUGMENT-INVSQRT-SHIEH.json` can be checked against its source.

`patch_data_sha256` is computed here the way `tasks.public_portfolio.augment.patch_data_sha256`
computes it for a recipe: over the list of steps, each reduced to its kind and its edit data, in
canonical JSON. So the value this script prints is the value the recipe pins, and a test compares
the two whenever the saved notebook is on the machine.
"""
from __future__ import annotations

import ast
import hashlib
import json
import sys
from pathlib import Path

NAMES = ('DEFER', 'PASS2')


def literal(cells: list[dict], name: str):
    """The value of `name = json.loads('<string literal>')` in the notebook's code cells."""
    found = []
    for index, cell in enumerate(cells):
        if cell.get('cell_type') != 'code':
            continue
        source = cell['source'] if isinstance(cell['source'], str) else ''.join(cell['source'])
        if f'{name} = json.loads(' not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and isinstance(node.targets[0], ast.Name) and node.targets[0].id == name
                    and isinstance(node.value, ast.Call) and node.value.args
                    and isinstance(node.value.args[0], ast.Constant)
                    and isinstance(node.value.args[0].value, str)):
                found.append((index, json.loads(node.value.args[0].value)))
    if len(found) != 1:
        raise SystemExit(f'expected exactly one {name} literal, found {len(found)}')
    return found[0]


def canonical(value) -> bytes:
    """One byte form for a JSON value, so its SHA-256 is stable across writers."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('ascii')


def extract(notebook: Path) -> dict:
    """The two literals, where they were read, and the fingerprint the recipe pins."""
    raw = notebook.read_bytes()
    cells = json.loads(raw.decode('utf-8'))['cells']
    result = {'source_file': notebook.name, 'source_file_sha256': hashlib.sha256(raw).hexdigest(),
              'source_file_size_bytes': len(raw), 'cells': {}}
    for name in NAMES:
        index, value = literal(cells, name)
        result['cells'][name] = index
        result[name] = value
    steps = [{'kind': 'deferred_repair', 'patches': result['DEFER']},
             {'kind': 'line_edits', 'edits': result['PASS2']['edits']}]
    result['patch_data_sha256'] = hashlib.sha256(canonical(steps)).hexdigest()
    return result


def main(argv: list[str]) -> int:
    notebook, out = Path(argv[1]), Path(argv[2])
    result = extract(notebook)
    out.write_text(json.dumps(result, indent=1, sort_keys=True) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps({k: v for k, v in result.items() if k not in NAMES}, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
