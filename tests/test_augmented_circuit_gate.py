"""G5 path for an augmented circuit (D-HERMES-20261126-01).

A declared input of kind ``augmented_circuit`` is a borrowed circuit that our own committed code
changes before it ships. It is pinned and licensed exactly like a ``vendored_circuit``, but it is
the parent, not the shipped file. G5 passes that task only when

- the parent does not ship unchanged (an unchanged copy belongs under ``vendored_circuit``),
- the clean-worktree rebuild produces the entry's named ``output`` from the pinned parent, and
  that output matches the shipped file byte for byte (the rule every file is held to),
- the ``change_record`` is a committed file at the generator commit, and
- the licence-record ticket is set.

Every source check the vendored path has (https source URL, version, SHA-256 pin, licence
whitelist, the k256.dev ban, the licence record) is repeated here for the augmented kind. The
vendored path itself is unchanged: ``tests/test_vendored_circuit_gate.py`` still asserts that a
plain vendored circuit whose bytes change fails.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from conftest import git
from ledger.archive import build_zip
from ledger.benchmark_health import (
    InputError,
    augmented_rebuild_problems,
    declared_input_problems,
    stage_inputs,
)
from ledger.gates.runner import DEFAULT_CONFIG, GATE_IDS, load_config, run_pipeline, start_candidate
from ledger.run_manifest import (
    GATE_IDS as MANIFEST_GATES,
    GateRecord,
    Provenance,
    TaskRecord,
    create_manifest,
)

PARENT_REL = "vendored/invsqrt.kmb"
PARENT_URL = "https://example.invalid/circuits/invsqrt"
PARENT_BYTES = b"frozen apache-2.0 circuit v1"
CHANGE_RECORD = "CHANGES.md"
# A toy augmenter. `patch` and `other` are two different deterministic changes of the pinned
# parent; `copy` ships the parent unchanged; `none` writes nothing for invsqrt.
AUGMENT = '''\
import os, shutil, sys
from pathlib import Path
task, out, mode = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
if task != "invsqrt":
    raise SystemExit(0)
parent = Path(os.environ["VQCC_DATA"]) / "vendored" / "invsqrt.kmb"
path = out / "invsqrt.kmb"
path.parent.mkdir(parents=True, exist_ok=True)
if mode == "patch":
    path.write_bytes(parent.read_bytes() + b" + our committed change")
elif mode == "other":
    path.write_bytes(parent.read_bytes() + b" + a change nobody committed")
elif mode == "copy":
    shutil.copyfile(parent, path)
'''


def _entry(**changes) -> dict[str, str]:
    entry = {
        "kind": "augmented_circuit",
        "path": PARENT_REL,
        "sha256": hashlib.sha256(PARENT_BYTES).hexdigest(),
        "source_url": PARENT_URL,
        "version": "1.0.0",
        "licence": "Apache-2.0",
        "licence_record": "PRA-325",
        "output": "invsqrt.kmb",
        "change_record": CHANGE_RECORD,
    }
    entry.update(changes)
    return entry


def _prepare(workspace) -> None:
    source = workspace.package_root / PARENT_REL
    source.parent.mkdir(parents=True, exist_ok=True)
    source.write_bytes(PARENT_BYTES)
    script = workspace.repo / "augment.py"
    if not script.exists():
        script.write_text(AUGMENT)
        (workspace.repo / CHANGE_RECORD).write_text("What we changed: appended our committed change.\n")
        git(workspace.repo, "add", "augment.py", CHANGE_RECORD)
        git(workspace.repo, "commit", "-q", "-m", "toy augmenter and its change record")


def _config(workspace, entry: dict[str, str], mode: str, label: str):
    raw = yaml.safe_load(workspace.config.path.read_text())
    raw["generators"]["invsqrt"] = ["{python}", "augment.py", "invsqrt", "{out}", mode]
    raw["inputs"] = {"invsqrt": [entry]}
    path = workspace.root / f"augmented-{label}.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False))
    return load_config(path)


def _zip(workspace, mode: str, label: str) -> Path:
    """The zip we would ship: invsqrt built with `mode`, the other tasks by the toy generator."""
    built = workspace.root / f"built-{label}"
    env = {**os.environ, "VQCC_DATA": str(workspace.package_root)}
    subprocess.run([sys.executable, "augment.py", "invsqrt", str(built), mode], cwd=workspace.repo,
                   check=True, env=env)
    for task in ("dqi", "dfthcsos"):
        subprocess.run([sys.executable, "gen.py", task, str(built)], cwd=workspace.repo, check=True)
    return build_zip(built, workspace.root / f"{label}.zip")


def _run(workspace, candidate_id: str, *, entry: dict[str, str] | None = None,
         shipped: str = "patch", committed: str = "patch"):
    """Gate a zip whose invsqrt was built with `shipped` against a config whose committed
    generator builds it with `committed`."""
    _prepare(workspace)
    config = _config(workspace, entry or _entry(), committed, candidate_id)
    zip_path = _zip(workspace, shipped, candidate_id)
    provenance = {t: Provenance(licence="Apache-2.0", parent_url="https://example.invalid/p")
                  for t in ("invsqrt", "dqi", "dfthcsos")}
    manifest = start_candidate(zip_path, candidate_id, provenance, salt_label=config.salt_label,
                               repo=workspace.repo)
    records = run_pipeline(manifest, zip_path, config, queue_dir=workspace.queue_dir,
                           **workspace.context())
    return manifest, records


def _g5_failed(records, candidate_id: str, workspace) -> str:
    assert records[-1].gate == "G5" and records[-1].status == "FAIL", records
    assert not (workspace.queue_dir / f"{candidate_id}.zip").exists()
    return records[-1].reason


def test_g5_passes_an_output_rebuilt_byte_for_byte_from_the_pinned_parent(workspace, fakes):
    manifest, records = _run(workspace, "augmented-ok")
    assert [(r.gate, r.status) for r in records] == [(g, "PASS") for g in GATE_IDS], records
    rebuild = manifest.latest_gate("G5").details["rebuild"]
    assert rebuild["augmented_circuits"] == {"invsqrt.kmb": PARENT_REL}
    assert rebuild["vendored_circuits"] == {}
    assert rebuild["tasks"]["invsqrt"]["identical"] is True
    assert rebuild["tasks"]["invsqrt"]["copied"] == {}
    assert manifest.declared_inputs["invsqrt"][0]["change_record"] == CHANGE_RECORD
    assert manifest.shipping_problems() == []
    assert (workspace.queue_dir / "augmented-ok.zip").exists()


def test_g5_fails_when_the_shipped_file_differs_from_the_committed_rebuild(workspace, fakes):
    """The zip holds a change nobody committed; the committed generator builds another file."""
    _, records = _run(workspace, "augmented-tampered", shipped="other", committed="patch")
    assert "rebuild differs for invsqrt" in _g5_failed(records, "augmented-tampered", workspace)


def test_g5_fails_when_the_augmented_parent_ships_unchanged(workspace, fakes):
    _, records = _run(workspace, "augmented-unchanged", shipped="copy", committed="copy")
    reason = _g5_failed(records, "augmented-unchanged", workspace)
    assert f"augmented circuit parent {PARENT_REL} ships unchanged as invsqrt.kmb" in reason
    assert "must be declared vendored_circuit" in reason
    # It is named once, as an unchanged parent, and not also as a competition-package copy.
    assert "copied competition-package circuits" not in reason


def test_the_same_changed_file_still_fails_when_declared_a_plain_vendored_circuit(workspace, fakes):
    """The augmented kind opens no door for the vendored kind: declared `vendored_circuit`,
    the very file that passes above fails on the byte comparison with its pin."""
    entry = _entry(kind="vendored_circuit")
    del entry["output"], entry["change_record"]
    _, records = _run(workspace, "vendored-but-changed", entry=entry)
    assert "not byte-identical to the pinned source" in _g5_failed(
        records, "vendored-but-changed", workspace)


def test_g5_fails_when_the_named_output_is_not_built(workspace, fakes):
    entry = _entry(output="invsqrt_other.kmb")
    _, records = _run(workspace, "augmented-no-output", entry=entry)
    assert (f"augmented circuit invsqrt_other.kmb was not built from {PARENT_REL}"
            in _g5_failed(records, "augmented-no-output", workspace))


def test_g5_fails_when_the_change_record_is_not_committed(workspace, fakes):
    entry = _entry(change_record="docs/NOT-COMMITTED.md")
    _, records = _run(workspace, "augmented-no-record", entry=entry)
    reason = _g5_failed(records, "augmented-no-record", workspace)
    assert "change record docs/NOT-COMMITTED.md of augmented circuit invsqrt.kmb" in reason
    assert "is not a committed file at" in reason


def test_missing_licence_record_is_a_shipping_problem(workspace, fakes):
    manifest, records = _run(workspace, "augmented-nolicence", entry=_entry(licence_record=""))
    assert "no licence record" in _g5_failed(records, "augmented-nolicence", workspace)
    problems = manifest.shipping_problems()
    assert any(p == f"augmented_circuit invsqrt {PARENT_REL} has no licence record"
               for p in problems), problems


def test_shipping_problems_clears_once_the_licence_record_is_set():
    tasks = {
        t: TaskRecord(task=t, provenance=Provenance(licence="own"), files={f"{t}.kmb": "ab" * 32},
                      cost=2.0, baseline_cost=4.0, measured=True)
        for t in ("invsqrt", "dqi", "dfthcsos")
    }
    manifest = create_manifest(candidate_id="ship-check", tasks=tasks, zip_sha256="cd" * 32)
    manifest.gates = [
        GateRecord(gate=g, status="PASS", timestamp_utc="t", zip_sha256=manifest.zip_sha256)
        for g in MANIFEST_GATES
    ]
    manifest.declared_inputs = {"invsqrt": [_entry(licence_record="")]}
    assert manifest.shipping_problems() == [
        f"augmented_circuit invsqrt {PARENT_REL} has no licence record"]
    manifest.declared_inputs["invsqrt"][0]["licence_record"] = "PRA-325"
    assert manifest.shipping_problems() == []


def test_a_parent_whose_bytes_differ_from_the_pin_is_refused_before_any_generator_runs(tmp_path):
    package = tmp_path / "package"
    (package / "vendored").mkdir(parents=True)
    (package / PARENT_REL).write_bytes(PARENT_BYTES + b" tampered")
    with pytest.raises(InputError, match="has SHA-256 .* pinned"):
        stage_inputs({"invsqrt": [_entry()]}, tmp_path / "staging", package)


def test_a_missing_parent_is_refused(tmp_path):
    (tmp_path / "package").mkdir()
    with pytest.raises(InputError, match="is missing"):
        stage_inputs({"invsqrt": [_entry()]}, tmp_path / "staging", tmp_path / "package")


# Every source check of the vendored path, on the augmented kind, then the two fields only an
# augmented circuit has. Each row is one regression test.
@pytest.mark.parametrize("mutate, message", [
    (lambda e: e.update(source_url="https://k256.dev/dqi/artifact"), "k256.dev"),
    (lambda e: e.update(source_url="http://example.invalid/circuits/invsqrt"), "https source_url"),
    (lambda e: e.pop("source_url"), "source_url"),
    (lambda e: e.update(version=""), "version"),
    (lambda e: e.update(sha256="not-a-hash"), "64-hex sha256 pin"),
    (lambda e: e.update(licence="no-licence"), "no-licence"),
    (lambda e: e.update(licence="reference-only"), "reference-only"),
    (lambda e: e.update(licence="own"), "licence 'own'"),
    (lambda e: e.update(path="vendored/factor.npz"), "must be a circuit file"),
    (lambda e: e.update(path="../outside/invsqrt.kmb"), "contain no '..'"),
    (lambda e: e.pop("output"), "needs an output"),
    (lambda e: e.update(output="dfthcsos/submission.npz"), "needs an output"),
    (lambda e: e.update(output="../invsqrt.kmb"), "needs an output"),
    (lambda e: e.pop("change_record"), "needs a change_record"),
    (lambda e: e.update(change_record="  "), "needs a change_record"),
    (lambda e: e.update(change_record="C:/somewhere/CHANGES.md"), "needs a change_record"),
    (lambda e: e.update(change_record="..\\\\CHANGES.md"), "needs a change_record"),
])
def test_banned_or_incomplete_augmented_sources_are_rejected(tmp_path, mutate, message):
    entry = _entry()
    mutate(entry)
    assert any(message in p for p in declared_input_problems("invsqrt", entry))
    raw = yaml.safe_load(DEFAULT_CONFIG.read_text())
    raw["inputs"] = {"invsqrt": [entry]}
    path = tmp_path / "gates.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError):
        load_config(path)


def test_a_complete_augmented_entry_has_no_schema_problem():
    assert declared_input_problems("invsqrt", _entry()) == []


def test_an_unknown_kind_is_still_rejected():
    problems = declared_input_problems("invsqrt", _entry(kind="patched_circuit"))
    assert any("input kind 'patched_circuit'" in p for p in problems), problems


def test_augmented_rebuild_problems_reads_the_rebuild(tmp_path):
    (tmp_path / CHANGE_RECORD).write_text("record")
    entry = _entry()
    pin = entry["sha256"]
    commit = "a" * 40
    # Built and changed: no problem, and the output is tied to its parent.
    assert augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": "b" * 64}, tmp_path,
                                      commit) == ([], {"invsqrt.kmb": PARENT_REL})
    # Unchanged under the named output: one problem, and nothing counts as augmented.
    problems, built = augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": pin}, tmp_path,
                                                 commit)
    assert built == {} and len(problems) == 1 and "ships unchanged as invsqrt.kmb" in problems[0]
    # Unchanged under another name while the named output is also built: still a failure.
    problems, built = augmented_rebuild_problems(
        "invsqrt", entry, {"invsqrt.kmb": "b" * 64, "spare.kmb": pin}, tmp_path, commit)
    assert built == {"invsqrt.kmb": PARENT_REL}
    assert len(problems) == 1 and "ships unchanged as spare.kmb" in problems[0]
    # Nothing built.
    problems, built = augmented_rebuild_problems("invsqrt", entry, {}, tmp_path, commit)
    assert built == {} and any("was not built from" in p for p in problems)
    # The change record is a directory, not a file.
    (tmp_path / "docs").mkdir()
    problems, _ = augmented_rebuild_problems("invsqrt", _entry(change_record="docs"),
                                             {"invsqrt.kmb": "b" * 64}, tmp_path, commit)
    assert any("is not a committed file at aaaaaaaaaaaa" in p for p in problems)
