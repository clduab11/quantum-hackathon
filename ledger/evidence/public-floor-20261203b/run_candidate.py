"""Run the G0-G5 chain on the exact public-floor-20261203b candidate zip (D-CLAUDE-20261203-05).

Usage, from a checkout whose candidate paths are committed:

    uv run python ledger/evidence/public-floor-20261203b/run_candidate.py [--stop-after G2]

The zip is pinned by SHA-256 below; any other bytes are refused before a manifest is written.
The manifest records the committed generator revision, and G5 rebuilds that revision in a clean
worktree from the two pinned notebook outputs (tasks/public_portfolio/FLOOR-20261203B.json).
A pre-existing manifest is resumed: gates already PASS on this zip are skipped.
This script never reserves a slot and never uploads.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

CANDIDATE_ID = 'public-floor-20261203b'
PARENT_ID = 'public-floor-20261203'
CONFIG = ROOT / 'configs/gates/public-floor-20261203b.yaml'
SOURCE = ROOT / 'tasks/public_portfolio/FLOOR-20261203B.json'
ZIP_SHA256 = 'd56eb84022a12f8da854fc96c6750ad2b2141925fd9586fda1a85cde5c036350'
ZIP_SIZE = 151_416_044
DEFAULT_ZIP = Path(os.environ.get(
    'PUBLIC_FLOOR_G_ZIP',
    'C:/Users/cld-main/Desktop/ops/quantum-hackathon-phase0-data/public-floor-20261203b/'
    'public-floor-20261203b.zip'))
DEFAULT_PACKAGE_ROOT = Path(os.environ.get(
    'PUBLIC_FLOOR_PACKAGE_ROOT', 'C:/Users/cld-main/Desktop/ops/quantum-hackathon-phase0-data'))
# A candidate is only as committed as these paths; G5 rebuilds them at the recorded revision.
# tasks/dqi and tasks/dfthcsos hold the G1 and G2 hook modules of those tasks and what they import. The hooks
# run from the checkout, not from the recorded revision, so a resumed run must refuse edits there too.
CANDIDATE_PATHS = (
    '.gitattributes',
    'tasks/public_portfolio',
    'tasks/dqi',
    'tasks/dfthcsos',
    'configs/gates/public-floor-20261203b.yaml',
    'ledger/evidence/public-floor-20261203b/run_candidate.py',
    'ledger/evidence/public-floor-20261203b/provenance.md',
    'notices/59-public-floor-g.txt',
    'docs/decisions/D-CLAUDE-20261203-05.md',
    'docs/decisions/D-HERMES-20261113-01.md',
    'docs/decisions/D-HERMES-20261112-02.md',
    'ledger/benchmark_health.py',
    'ledger/gates',
    'ledger/run_manifest.py',
    'ledger/archive.py',
    'harness',
)
NOTES = ('Apache-2.0 vendored circuits from public Kaggle notebook outputs, pinned by URL, version '
         'and SHA-256; the authors\' credits and own-work statements are recorded, not certified by '
         'this repository. Full licence review deferred to before 2027-01-20 (D-HERMES-20261113-01, '
         'D-CLAUDE-20261203-05).')


def _pin() -> dict:
    return json.loads(SOURCE.read_text(encoding='utf-8'))


def pinned_files() -> dict[str, dict[str, str]]:
    """Expected per-task archive members and SHA-256s, from the committed pin."""
    expected: dict[str, dict[str, str]] = {}
    for entry in _pin()['files']:
        output = entry['output']
        task = entry['task']
        name = output if task == 'dfthcsos' else output.split('/')[-1]
        expected.setdefault(task, {})[name] = entry['sha256']
    return expected


def provenance():
    from ledger.run_manifest import Provenance

    pin = _pin()
    records = {}
    for task in ('invsqrt', 'dqi', 'dfthcsos'):
        (source,) = {e['source'] for e in pin['files'] if e['task'] == task}
        src = pin['sources'][source]
        records[task] = Provenance(licence=src['licence'], parent_url=src['source_url'], notes=NOTES)
    return records


def check_zip(path: Path) -> Path:
    from ledger.run_manifest import sha256_file

    path = Path(path)
    if not path.is_file():
        raise ValueError(f'{path} is missing; expected the built candidate zip')
    size, digest = path.stat().st_size, sha256_file(path)
    if size != ZIP_SIZE or digest != ZIP_SHA256:
        raise ValueError(f'{path} is {size} bytes, SHA-256 {digest[:12]}; '
                         f'expected the built candidate {ZIP_SHA256[:12]} ({ZIP_SIZE} bytes)')
    return path


def check_committed() -> str:
    """Refuse dirty candidate paths, then return HEAD (the revision G5 rebuilds)."""
    dirty = subprocess.check_output(
        ['git', 'status', '--porcelain', '--', *CANDIDATE_PATHS], cwd=ROOT, text=True)
    if dirty.strip():
        raise ValueError('commit the candidate paths before gating; dirty:\n' + dirty)
    return subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()


def check_resume(manifest, head: str, path, declared_inputs=None) -> None:
    """A manifest is resumed only for this zip, at the revision and with the inputs it recorded.

    G5 rebuilds the recorded revision, while the gate hooks and the config come from the checkout, so
    resuming at another HEAD would put evidence from two revisions in one manifest. The pipeline
    overwrites the manifest's declared inputs with the config's on every call and skips gates that
    already passed, so a resume with other declared inputs would keep a G5 PASS earned on the old ones.
    """
    if manifest.zip_sha256 != ZIP_SHA256:
        raise ValueError(f'{path} records another zip; refusing to mix evidence')
    if manifest.generator_commit != head:
        raise ValueError(f'{path} recorded revision {manifest.generator_commit}, HEAD is {head}; '
                         'check out the recorded revision to resume')
    if declared_inputs is not None and manifest.gates and manifest.declared_inputs != declared_inputs:
        raise ValueError(f'{path} recorded other declared inputs than {CONFIG.name} declares now; '
                         'refusing to keep gate results that were earned on other inputs')


def boundary_cleared(manifest, stop_after) -> bool:
    """True when the gate named by --stop-after has already passed on this manifest.

    run_pipeline skips cleared gates before it looks at its stop boundary, so asking again for a
    boundary that is already cleared would run every later gate, the full-shot G3 included.
    """
    return stop_after is not None and manifest.gate_cleared(stop_after)


def check_pins(manifest) -> None:
    for task, files in pinned_files().items():
        if dict(manifest.tasks[task].files) != files:
            raise ValueError(f'{task}: zip members differ from tasks/public_portfolio/FLOOR-20261203B.json')


def main(argv=None) -> int:
    from ledger.gates.runner import copy_declared_inputs, load_config, run_pipeline, start_candidate
    from ledger.run_manifest import (GATE_IDS, MANIFESTS_DIR, ManifestError, manifest_path,
                                     read_manifest, write_manifest)

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--zip', type=Path, default=DEFAULT_ZIP)
    parser.add_argument('--package-root', type=Path, default=DEFAULT_PACKAGE_ROOT,
                        help='root holding the declared inputs G5 stages (inputs/<owner>/...)')
    parser.add_argument('--stop-after', default=None, choices=GATE_IDS,
                        help='stop after this gate; a value that names no gate is refused')
    args = parser.parse_args(argv)
    try:
        zip_path = check_zip(args.zip)
        head = check_committed()
        config = load_config(CONFIG)
        path = MANIFESTS_DIR / 'candidates' / f'{CANDIDATE_ID}.json'
        if path.exists():
            manifest = read_manifest(path)
            check_resume(manifest, head, path, copy_declared_inputs(config.inputs))
        else:
            manifest = start_candidate(zip_path, CANDIDATE_ID, provenance(),
                                       parent_candidate_id=PARENT_ID, notes=NOTES)
            if manifest.generator_commit != head:
                raise ValueError(f'manifest recorded {manifest.generator_commit}, HEAD is {head}')
            check_pins(manifest)
            path = write_manifest(manifest, manifest_path(manifest), exclusive=True)
        check_pins(manifest)
        if boundary_cleared(manifest, args.stop_after):
            print(f'{args.stop_after} is already cleared on this manifest; no gate was run')
            records = []
        else:
            records = run_pipeline(manifest, zip_path, config, stop_after=args.stop_after,
                                   manifest_file=path, package_root=args.package_root)
    except (ManifestError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'REFUSED: {exc}', file=sys.stderr)
        return 1
    for record in records:
        print(f'{record.gate} {record.status} {record.summary if hasattr(record, "summary") else ""}')
    final = read_manifest(path)
    statuses = {g.gate: g.status for g in final.gates}
    print(json.dumps({'manifest': str(path), 'gates': statuses,
                      'geometric_mean': final.geometric_mean,
                      'shipping_problems': final.shipping_problems()}, indent=1))
    return 0 if all(statuses.get(g) == 'PASS' for g in ('G0', 'G1', 'G2', 'G3', 'G4', 'G5')) \
        and not final.shipping_problems() else 1


if __name__ == '__main__':
    raise SystemExit(main())
