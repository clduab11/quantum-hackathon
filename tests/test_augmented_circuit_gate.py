"""G5 path for an augmented circuit (D-HERMES-20261126-01, D-CLAUDE-20261202-11).

A declared input of kind ``augmented_circuit`` is a borrowed circuit that our own committed code
changes before it ships. It is pinned and licensed exactly like a ``vendored_circuit``, but it is
the parent, not the shipped file. G5 passes that task only when

- the parent does not ship unchanged from any task (an unchanged copy belongs under
  ``vendored_circuit``),
- the clean-worktree rebuild produces the entry's named ``output``, that output is no byte copy of
  another declared input, and it matches the shipped file byte for byte (the rule every file is
  held to),
- the generator does not build the same output with the parent withheld from its inputs,
- the ``change_record`` is a non-empty file in the generator commit itself, and
- the licence-record ticket is set.

Every source check the vendored path has (https source URL, version, SHA-256 pin, licence
whitelist, the k256.dev ban, the licence record) is repeated here for the augmented kind and for
its optional ``change_sources``. The vendored path itself is unchanged:
``tests/test_vendored_circuit_gate.py`` still asserts that a plain vendored circuit whose bytes
change fails.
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
    _plain_relative,
    augmented_rebuild_problems,
    change_record_problem,
    declared_input_problems,
    declared_inputs_clashes,
    rebuild_in_clean_worktree,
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
PIN = hashlib.sha256(PARENT_BYTES).hexdigest()
OTHER_REL = "vendored/other.kmb"
OTHER_BYTES = b"another licensed circuit, shipped as is"
PACKAGE_REL = "vendored/other.bin"
PACKAGE_BYTES = b"a plain package input that is not a declared circuit"
CHANGE_RECORD = "CHANGES.md"
CHANGED = PARENT_BYTES + b" + our committed change"
# A toy generator for invsqrt and dqi; argv: task, out, mode. Modes of invsqrt:
#   patch          a deterministic change of the pinned parent (the honest case)
#   other          another change of the parent, one nobody committed as the generator's mode
#   copy           the parent, unchanged
#   ignore-parent  bytes made without opening the parent
#   copy-other     a byte copy of another declared input (a vendored circuit)
#   copy-bin       a byte copy of a plain package input
#   write-record   patch, and the generator itself writes a change record into the worktree
#   none           nothing
# Mode of dqi: copy-parent ships the invsqrt parent unchanged as dqi.kmb; anything else is toy bytes.
AUGMENT = '''\
import os, shutil, sys
from pathlib import Path
task, out, mode = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
data = Path(os.environ["VQCC_DATA"])
parent = data / "vendored" / "invsqrt.kmb"
out.mkdir(parents=True, exist_ok=True)
if task == "invsqrt":
    path = out / "invsqrt.kmb"
    if mode in ("patch", "write-record"):
        path.write_bytes(parent.read_bytes() + b" + our committed change")
    elif mode == "other":
        path.write_bytes(parent.read_bytes() + b" + a change nobody committed")
    elif mode == "copy":
        shutil.copyfile(parent, path)
    elif mode == "ignore-parent":
        path.write_bytes(b"bytes that never touched the declared parent")
    elif mode == "copy-other":
        shutil.copyfile(data / "vendored" / "other.kmb", path)
    elif mode == "copy-bin":
        shutil.copyfile(data / "vendored" / "other.bin", path)
    if mode == "write-record":
        Path("LATE-CHANGES.md").write_text("written by the generator, never committed")
elif task == "dqi":
    if mode == "copy-parent":
        shutil.copyfile(parent, out / "dqi.kmb")
    else:
        (out / "dqi.kmb").write_bytes(b"generated dqi.kmb" * 64)
'''


def _entry(**changes) -> dict:
    entry = {
        "kind": "augmented_circuit",
        "path": PARENT_REL,
        "sha256": PIN,
        "source_url": PARENT_URL,
        "version": "1.0.0",
        "licence": "Apache-2.0",
        "licence_record": "PRA-325",
        "output": "invsqrt.kmb",
        "change_record": CHANGE_RECORD,
    }
    entry.update(changes)
    return entry


def _vendored(rel: str = OTHER_REL, blob: bytes = OTHER_BYTES) -> dict:
    return {"kind": "vendored_circuit", "path": rel, "sha256": hashlib.sha256(blob).hexdigest(),
            "source_url": "https://example.invalid/other", "version": "1", "licence": "Apache-2.0",
            "licence_record": "PRA-1"}


def _source(**changes) -> dict:
    source = {"source_url": "https://example.invalid/notebook", "version": "50",
              "licence": "Apache-2.0", "sha256": "ab" * 32}
    source.update(changes)
    return source


def _prepare(workspace, *, record_text: str = "What we changed: appended our committed change.\n") -> None:
    for rel, blob in ((PARENT_REL, PARENT_BYTES), (OTHER_REL, OTHER_BYTES), (PACKAGE_REL, PACKAGE_BYTES)):
        source = workspace.package_root / rel
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(blob)
    script = workspace.repo / "augment.py"
    if not script.exists():
        script.write_text(AUGMENT)
        (workspace.repo / CHANGE_RECORD).write_text(record_text)
        git(workspace.repo, "add", "augment.py", CHANGE_RECORD)
        git(workspace.repo, "commit", "-q", "-m", "toy augmenter and its change record")


def _run(workspace, candidate_id: str, *, inputs: dict | None = None, shipped: str = "patch",
         committed: str = "patch", dqi: str | None = None, record_text: str | None = None):
    """Gate a zip whose invsqrt was built with `shipped` against a config whose committed
    generator builds it with `committed`. `dqi` switches the dqi task to the toy augmenter too."""
    _prepare(workspace, **({} if record_text is None else {"record_text": record_text}))
    raw = yaml.safe_load(workspace.config.path.read_text())
    raw["generators"]["invsqrt"] = ["{python}", "augment.py", "invsqrt", "{out}", committed]
    if dqi:
        raw["generators"]["dqi"] = ["{python}", "augment.py", "dqi", "{out}", dqi]
    raw["inputs"] = inputs if inputs is not None else {"invsqrt": [_entry()]}
    path = workspace.root / f"augmented-{candidate_id}.yaml"
    path.write_text(yaml.safe_dump(raw, sort_keys=False))
    config = load_config(path)
    built = workspace.root / f"built-{candidate_id}"
    scratch = workspace.root / f"cwd-{candidate_id}"   # a generator side file never lands in the repo
    scratch.mkdir()
    env = {**os.environ, "VQCC_DATA": str(workspace.package_root)}
    script = str(workspace.repo / "augment.py")
    subprocess.run([sys.executable, script, "invsqrt", str(built), shipped], cwd=scratch, check=True, env=env)
    if dqi:
        subprocess.run([sys.executable, script, "dqi", str(built), dqi], cwd=scratch, check=True, env=env)
    for task in ("dfthcsos",) if dqi else ("dqi", "dfthcsos"):
        subprocess.run([sys.executable, "gen.py", task, str(built)], cwd=workspace.repo, check=True)
    zip_path = build_zip(built, workspace.root / f"{candidate_id}.zip")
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


# --- the path ------------------------------------------------------------------------------------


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
    assert reason.count("ships unchanged") == 1
    assert "copied competition-package circuits" not in reason


def test_g5_fails_when_another_task_ships_the_parent_unchanged(workspace, fakes):
    """invsqrt declares the parent and ships a changed file; dqi ships the same parent bytes
    unchanged. A parent may not ship unchanged from any task."""
    _, records = _run(workspace, "augmented-cross-task", dqi="copy-parent")
    reason = _g5_failed(records, "augmented-cross-task", workspace)
    assert f"dqi: augmented circuit parent {PARENT_REL} ships unchanged as dqi.kmb" in reason


def test_g5_fails_when_the_output_is_built_without_the_parent(workspace, fakes):
    """The committed generator never opens the parent, so the output is the same with the
    parent withheld: it cannot be recorded as built from it."""
    manifest, records = _run(workspace, "augmented-ignored", shipped="ignore-parent",
                             committed="ignore-parent")
    reason = _g5_failed(records, "augmented-ignored", workspace)
    assert (f"augmented circuit invsqrt.kmb is built the same with its parent {PARENT_REL} "
            "withheld") in reason
    assert manifest.latest_gate("G5").details["rebuild"]["augmented_circuits"] == {}


def test_g5_fails_when_the_output_is_a_byte_copy_of_another_declared_input(workspace, fakes):
    """The task declares a vendored circuit and an augmented parent, and ships the vendored file
    as the augmented output. One file is not both an unchanged copy and a change of the parent."""
    inputs = {"invsqrt": [_vendored(), _entry()]}
    manifest, records = _run(workspace, "augmented-copy-other", inputs=inputs, shipped="copy-other",
                             committed="copy-other")
    reason = _g5_failed(records, "augmented-copy-other", workspace)
    assert f"augmented circuit invsqrt.kmb is a byte copy of declared input {OTHER_REL}" in reason
    assert manifest.latest_gate("G5").details["rebuild"]["augmented_circuits"] == {}


def test_the_same_changed_file_still_fails_when_declared_a_plain_vendored_circuit(workspace, fakes):
    """The augmented kind opens no door for the vendored kind: declared `vendored_circuit`,
    the very file that passes above fails on the byte comparison with its pin."""
    entry = _entry(kind="vendored_circuit")
    del entry["output"], entry["change_record"]
    _, records = _run(workspace, "vendored-but-changed", inputs={"invsqrt": [entry]})
    assert "not byte-identical to the pinned source" in _g5_failed(
        records, "vendored-but-changed", workspace)


def test_a_package_copy_shipped_as_a_circuit_still_fails_beside_an_augmented_entry(workspace, fakes):
    """An augmented entry on the task does not switch off the old rule: a circuit that is a byte
    copy of a plain package input is still a copied competition-package circuit."""
    package = {"path": PACKAGE_REL, "sha256": hashlib.sha256(PACKAGE_BYTES).hexdigest()}
    _, records = _run(workspace, "augmented-package-copy", inputs={"invsqrt": [_entry(), package]},
                      shipped="copy-bin", committed="copy-bin")
    assert "copied competition-package circuits" in _g5_failed(
        records, "augmented-package-copy", workspace)


def test_g5_fails_when_the_named_output_is_not_built(workspace, fakes):
    _, records = _run(workspace, "augmented-no-output",
                      inputs={"invsqrt": [_entry(output="invsqrt_other.kmb")]})
    assert (f"augmented circuit invsqrt_other.kmb was not built from {PARENT_REL}"
            in _g5_failed(records, "augmented-no-output", workspace))


# --- the change record: a non-empty file in the generator commit itself ------------------------


def test_the_rebuild_fails_when_the_change_record_is_in_the_checkout_but_not_in_the_commit(workspace):
    """An untracked file in the main checkout is not a committed record. (The whole pipeline
    refuses a dirty checkout earlier; the rebuild check must refuse it by itself too.)"""
    _prepare(workspace)
    commit = git(workspace.repo, "rev-parse", "HEAD")
    (workspace.repo / "ONLY-HERE.md").write_text("never committed")
    assert "ONLY-HERE.md" not in git(workspace.repo, "ls-files").split()
    result = rebuild_in_clean_worktree(
        commit, {"invsqrt": ["{python}", "augment.py", "invsqrt", "{out}", "patch"]},
        {"invsqrt": {"invsqrt.kmb": hashlib.sha256(CHANGED).hexdigest()}}, repo=workspace.repo,
        inputs={"invsqrt": [_entry(change_record="ONLY-HERE.md")]}, package_root=workspace.package_root)
    assert result["status"] == ("FAIL: invsqrt: change record ONLY-HERE.md of augmented circuit "
                                f"invsqrt.kmb is not a file in commit {commit[:12]}"), result["status"]
    ok = rebuild_in_clean_worktree(
        commit, {"invsqrt": ["{python}", "augment.py", "invsqrt", "{out}", "patch"]},
        {"invsqrt": {"invsqrt.kmb": hashlib.sha256(CHANGED).hexdigest()}}, repo=workspace.repo,
        inputs={"invsqrt": [_entry()]}, package_root=workspace.package_root)
    assert ok["status"] == "PASS" and ok["augmented_circuits"] == {"invsqrt.kmb": PARENT_REL}, ok


def test_g5_fails_when_the_generator_writes_the_change_record_itself(workspace, fakes):
    """The record is not in the commit; the generator creates it in the rebuild worktree before
    anything could look there. The commit is what is asked, so it does not count."""
    _, records = _run(workspace, "augmented-late-record",
                      inputs={"invsqrt": [_entry(change_record="LATE-CHANGES.md")]},
                      shipped="write-record", committed="write-record")
    reason = _g5_failed(records, "augmented-late-record", workspace)
    assert "change record LATE-CHANGES.md of augmented circuit invsqrt.kmb is not a file in commit" in reason


def test_g5_fails_when_the_change_record_is_empty(workspace, fakes):
    _, records = _run(workspace, "augmented-empty-record", record_text="")
    reason = _g5_failed(records, "augmented-empty-record", workspace)
    assert f"change record {CHANGE_RECORD} of augmented circuit invsqrt.kmb is empty in commit" in reason


def test_change_record_problem_asks_the_commit_and_not_the_file_system(workspace):
    _prepare(workspace)
    first = git(workspace.repo, "rev-parse", "HEAD")
    (workspace.repo / "docs").mkdir()
    (workspace.repo / "docs" / "LATER.md").write_text("committed one commit too late")
    git(workspace.repo, "add", "docs/LATER.md")
    git(workspace.repo, "commit", "-q", "-m", "late record")
    second = git(workspace.repo, "rev-parse", "HEAD")
    assert change_record_problem(workspace.repo, second, CHANGE_RECORD) is None
    assert change_record_problem(workspace.repo, second, "docs/LATER.md") is None
    assert "is not a file in commit" in change_record_problem(workspace.repo, first, "docs/LATER.md")
    assert "is not a file in commit" in change_record_problem(workspace.repo, second, "docs")    # a tree
    # git is case-exact even where the file system is not.
    assert "is not a file in commit" in change_record_problem(workspace.repo, second, "changes.MD")
    assert "is not a plain repository path" in change_record_problem(workspace.repo, second, "CHANGES.md.")


# --- licence record --------------------------------------------------------------------------------


def test_missing_licence_record_is_a_shipping_problem(workspace, fakes):
    manifest, records = _run(workspace, "augmented-nolicence",
                             inputs={"invsqrt": [_entry(licence_record="")]})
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


# --- the pin -----------------------------------------------------------------------------------------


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


# --- the schema: every source check of the vendored path, then the augmented fields ---------------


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
    (lambda e: e.update(change_record="CHANGES.md."), "needs a change_record"),
    (lambda e: e.update(change_sources="a notebook"), "change_sources must be a list"),
    (lambda e: e.update(change_sources=[_source(source_url="https://k256.dev/x")]), "k256.dev"),
    (lambda e: e.update(change_sources=[_source(source_url="ftp://example.invalid/x")]), "https source_url"),
    (lambda e: e.update(change_sources=[_source(version=" ")]), "change source 1 needs a version"),
    (lambda e: e.update(change_sources=[_source(licence="no-licence")]), "no-licence"),
    (lambda e: e.update(change_sources=[_source(), _source(sha256="abc")]),
     "change source 2 needs a 64-hex sha256"),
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
    assert declared_input_problems("invsqrt", _entry(change_sources=[_source()])) == []


@pytest.mark.parametrize("kind", ["patched_circuit", "Augmented_Circuit", "augmented_circuit ",
                                  "AUGMENTED_CIRCUIT", "augmented-circuit"])
def test_any_other_kind_spelling_is_still_rejected(kind):
    problems = declared_input_problems("invsqrt", _entry(kind=kind))
    assert any("input kind" in p for p in problems), problems


@pytest.mark.parametrize("value", [
    "/abs/CHANGES.md", "C:/x/CHANGES.md", "C:CHANGES.md", "..\\CHANGES.md", "a\\b.md", "../CHANGES.md",
    "a/../CHANGES.md", "./CHANGES.md", "a//b.md", "docs/", " CHANGES.md", "CHANGES.md ", "CHANGES.md\n",
    "CHANGES.md.", "docs /CHANGES.md", "CHANGES.md::$DATA", "", None, 7, ["CHANGES.md"],
    "//server/share/x.md", "\\\\server\\share\\x.md",
])
def test_odd_paths_are_refused(value):
    assert not _plain_relative(value)
    assert any("needs a change_record" in p
               for p in declared_input_problems("invsqrt", _entry(change_record=value)))


# --- declared inputs read together ----------------------------------------------------------------


def test_two_parents_may_not_name_one_output(tmp_path):
    second = _entry(path="vendored/invsqrt_b.kmb", sha256="cd" * 32)
    inputs = {"invsqrt": [_entry(), second]}
    assert declared_inputs_clashes(inputs) == [
        "invsqrt: 2 augmented_circuit inputs name the output invsqrt.kmb; one output has one "
        "declared parent"]
    raw = yaml.safe_load(DEFAULT_CONFIG.read_text())
    raw["inputs"] = inputs
    path = tmp_path / "gates.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="name the output invsqrt.kmb"):
        load_config(path)
    package = tmp_path / "package"
    (package / "vendored").mkdir(parents=True)
    with pytest.raises(InputError, match="name the output invsqrt.kmb"):
        stage_inputs(inputs, tmp_path / "staging", package)


def test_one_file_may_not_be_declared_under_two_kinds():
    vendored = {k: v for k, v in _entry(kind="vendored_circuit").items()
                if k not in ("output", "change_record")}
    clashes = declared_inputs_clashes({"invsqrt": [_entry()], "dqi": [vendored]})
    assert clashes == [f"declared input {PARENT_REL} has more than one kind "
                       "(augmented_circuit, vendored_circuit)"]
    assert declared_inputs_clashes({"invsqrt": [_entry()], "dqi": [_vendored()]}) == []
    assert declared_inputs_clashes(None) == []


# --- the rebuild reader, on its own ------------------------------------------------------------------


def test_augmented_rebuild_problems_reads_the_rebuild():
    entry = _entry()
    other = "ee" * 32
    staged = {PIN: PARENT_REL, other: OTHER_REL}
    built_digest = "b" * 64
    # Built, changed, and not rebuilt without the parent: tied to its parent.
    assert augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": built_digest}, staged,
                                      None) == ([], {"invsqrt.kmb": PARENT_REL})
    assert augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": built_digest}, staged,
                                      {"invsqrt.kmb": "c" * 64}) == ([], {"invsqrt.kmb": PARENT_REL})
    assert augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": built_digest}, staged,
                                      {}) == ([], {"invsqrt.kmb": PARENT_REL})
    # The same bytes with the parent withheld.
    problems, built = augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": built_digest},
                                                 staged, {"invsqrt.kmb": built_digest})
    assert built == {} and len(problems) == 1 and "withheld" in problems[0]
    # A byte copy of another declared input.
    problems, built = augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": other}, staged, None)
    assert built == {} and len(problems) == 1 and f"byte copy of declared input {OTHER_REL}" in problems[0]
    # The unchanged parent is the caller's finding (it may ship from any task): silent here.
    assert augmented_rebuild_problems("invsqrt", entry, {"invsqrt.kmb": PIN}, staged, None) == ([], {})
    # Nothing built.
    problems, built = augmented_rebuild_problems("invsqrt", entry, {}, staged, None)
    assert built == {} and len(problems) == 1 and "was not built from" in problems[0]


def test_the_parent_is_back_in_place_after_the_withheld_run(workspace):
    """The rebuild moves the parent aside for the second run and must put it back: a later task's
    generator and the hash record both read the staging folder."""
    _prepare(workspace)
    commit = git(workspace.repo, "rev-parse", "HEAD")
    argv = ["{python}", "augment.py", "invsqrt", "{out}", "patch"]
    expected = {"invsqrt": {"invsqrt.kmb": hashlib.sha256(CHANGED).hexdigest()},
                "dqi": {"dqi.kmb": hashlib.sha256(PARENT_BYTES).hexdigest()}}
    # dqi runs after invsqrt and copies the parent: it can only do so if the parent was restored.
    result = rebuild_in_clean_worktree(
        commit, {"invsqrt": argv, "dqi": ["{python}", "augment.py", "dqi", "{out}", "copy-parent"]},
        expected, repo=workspace.repo, inputs={"invsqrt": [_entry()]},
        package_root=workspace.package_root)
    assert result["tasks"]["dqi"]["identical"] is True, result
    assert result["status"].startswith("FAIL") and "ships unchanged as dqi.kmb" in result["status"]
