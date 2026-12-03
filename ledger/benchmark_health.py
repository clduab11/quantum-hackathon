"""Reproducibility and ledger health checks.

Ported from qrc-thresher `src/qrc_thresher/proof/benchmark_health.py` (Apache-2.0,
https://github.com/clduab11/qrc-thresher). Kept: one function per check, each returning a dict
whose `status` is `"PASS"` or `"FAIL: <reason>"`, and an aggregate with an overall status.
Replaced: the reservoir-computing checks, with ledger checks and the R10 reproducibility check.

The reproducibility check (`rebuild_in_clean_worktree`) is the core of G5: it checks out
`generator_commit` into a fresh `git worktree`, runs each task's generator there, and compares
the SHA-256 of every output file with the hashes recorded in the manifest. The generators run
with `VQCC_DATA` pointing at a staging directory that holds only the config's declared,
SHA-256-pinned inputs (PRA-211), so a generator cannot read any other competition-package file.
An output byte-identical to a declared input is a copied package file, not a generated one, and
is recorded per task as `copied`. R10 is about circuits: a copied circuit (`.kmb`) fails the
check and a circuit can never be a declared input, except a `vendored_circuit` whose shipped
bytes match the pinned licensed source and whose licence-record ticket is set (D-PRA341-01), or
an `augmented_circuit`: a pinned, licensed parent that must not ship unchanged anywhere, whose
named output the rebuild regenerates byte for byte with committed code and cannot regenerate
with the parent withheld, and whose change record is a non-empty file in the generator commit
(D-HERMES-20261126-01).
A declared non-circuit input (the dfthcsos factorization `.npz`) may ship as a recorded copy
(Chris's ruling on PRA-211, 2026-10-25; D-PRA211-05).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from ledger.run_manifest import (
    AUGMENTED_CIRCUIT,
    BORROWED_CIRCUIT_KINDS,
    GATE_IDS,
    LICENCES,
    NEVER_SHIPPED_LICENCES,
    REPO_ROOT,
    TASKS,
    VENDORED_CIRCUIT,
    GateRecord,
    Provenance,
    RunManifest,
    TaskRecord,
    create_manifest,
    read_manifest,
    sha256_file,
    vendored_circuit_licence_problems,
    write_manifest,
)

EXAMPLES_DIR = Path(__file__).resolve().parent / "examples"

# The competition package the declared inputs are staged from (same default as harness/runtime.py
# and the generators). The generators never see this path during G5: they get the staging copy.
PACKAGE_ROOT = Path(os.environ.get(
    "VQCC_DATA", "/home/cld-main/work/vqcc-data/google-verifiable-quantum-circuit-compilation"))

# Submitted circuits are kickmix binaries. R10 requires every one of them to be generated, so a
# circuit can never be a declared input, and a generator output with this suffix whose bytes equal
# a declared input fails G5, unless that input is a vendored_circuit (D-PRA341-01). An
# augmented_circuit input is a parent our code changes; its unchanged bytes never ship
# (D-HERMES-20261126-01). A non-circuit declared input may be copied (D-PRA211-05).
CIRCUIT_SUFFIXES = (".kmb",)
# Licences a borrowed circuit (vendored or augmented) may name. reference-only and no-licence never qualify; "own" is
# Praxen code, not a borrowed source. Any other accepted label still needs the adjudicator's
# licence-record ticket before the zip may ship.
VENDORED_LICENCES = tuple(
    lic for lic in LICENCES if lic not in NEVER_SHIPPED_LICENCES and lic not in {"no-licence", "own"}
)
# Chris lifted the author-name exclusion for pinned Apache-2.0 sources
# (D-HERMES-20261112-02); k256.dev remains reference-only.
BANNED_SOURCE_MARKERS = ("k256.dev",)


def is_circuit(path: str | Path) -> bool:
    """True for a submitted circuit file (by suffix); these must always be generated (R10)."""
    return Path(path).suffix.lower() in CIRCUIT_SUFFIXES


def input_kind(entry: dict[str, Any]) -> str:
    """Declared-input kind. Absent means a competition-package input (PRA-211)."""
    return str(entry.get("kind") or "package")


def _plain_relative(text: Any) -> bool:
    """True for a non-empty POSIX-style relative path with no traversal, drive or backslash."""
    if not isinstance(text, str) or not text or text != text.strip():
        return False
    if "\\" in text or ":" in text or text.startswith("/"):
        return False
    # A segment ending in a dot or a space names another file on Windows than the one git holds.
    return all(part not in ("", ".", "..") and part[-1] not in ". " for part in text.split("/"))


def augmented_circuit_problems(task: str, entry: dict[str, Any]) -> list[str]:
    """Schema problems only an `augmented_circuit` can have (D-HERMES-20261126-01).

    `output` names the one shipped circuit our committed code builds from this parent, so G5 can
    tie the two together. `change_record` names the committed file that records what we changed;
    G5 checks that it is a non-empty file in the generator commit. `change_sources` is optional:
    when the changes themselves are borrowed (a published patch list, say), each source of them
    is listed here and held to the checks a borrowed circuit's source is held to. G5 cannot find
    borrowed change data that is not declared; this field is where an honest record puts it.
    """
    rel = str(entry.get("path", ""))
    problems: list[str] = []
    output = entry.get("output")
    if not _plain_relative(output) or not is_circuit(output):
        problems.append(
            f"{task}: {AUGMENTED_CIRCUIT} {rel} needs an output: the relative path of the "
            "circuit file our committed code builds from it"
        )
    if not _plain_relative(entry.get("change_record")):
        problems.append(
            f"{task}: {AUGMENTED_CIRCUIT} {rel} needs a change_record: the repository path of "
            "the committed record of what we changed (D-HERMES-20261126-01)"
        )
    sources = entry.get("change_sources", [])
    if not isinstance(sources, list) or not all(isinstance(s, dict) for s in sources):
        problems.append(f"{task}: {AUGMENTED_CIRCUIT} {rel} change_sources must be a list of objects")
        return problems
    for number, source in enumerate(sources, 1):
        label = f"{task}: {AUGMENTED_CIRCUIT} {rel} change source {number}"
        problems.extend(borrowed_source_problems(label, source))
        if not re.fullmatch(r"[0-9a-f]{64}", str(source.get("sha256", ""))):
            problems.append(f"{label} needs a 64-hex sha256 of the file the changes were read from")
    return problems


def borrowed_source_problems(label: str, source: dict[str, Any]) -> list[str]:
    """Problems with where a borrowed thing comes from: an https URL that is not a banned
    source, a version, and a licence the record can carry (D-PRA341-01). The same checks serve
    a borrowed circuit and the borrowed changes of an augmented one."""
    problems: list[str] = []
    url = source.get("source_url")
    url_text = "" if url is None else str(url).strip()
    if not url_text.startswith("https://"):
        problems.append(f"{label} needs an https source_url")
    else:
        lowered = url_text.lower()
        for marker in BANNED_SOURCE_MARKERS:
            if marker in lowered:
                problems.append(f"{label} source {url_text} is banned ({marker}) (D-PRA341-01)")
    if not str(source.get("version") or "").strip():
        problems.append(f"{label} needs a version")
    licence = str(source.get("licence") or "")
    if licence not in VENDORED_LICENCES:
        problems.append(f"{label} licence {licence!r} is not a licence the record can carry "
                        "(D-PRA341-01)")
    return problems


def declared_inputs_clashes(inputs: dict[str, list[dict[str, Any]]] | None) -> list[str]:
    """Problems that only show when the declared inputs are read together: two augmented
    parents naming one output of a task, and one file declared under two kinds."""
    problems: list[str] = []
    kinds: dict[str, set[str]] = {}
    for task, entries in (inputs or {}).items():
        outputs: dict[str, int] = {}
        for entry in entries or []:
            kinds.setdefault(str(entry.get("path", "")), set()).add(input_kind(entry))
            if input_kind(entry) == AUGMENTED_CIRCUIT:
                output = str(entry.get("output") or "")
                outputs[output] = outputs.get(output, 0) + 1
        problems.extend(f"{task}: {count} {AUGMENTED_CIRCUIT} inputs name the output {output}; "
                        "one output has one declared parent"
                        for output, count in sorted(outputs.items()) if count > 1)
    problems.extend(f"declared input {path} has more than one kind ({', '.join(sorted(found))})"
                    for path, found in sorted(kinds.items()) if len(found) > 1)
    return problems


def declared_input_problems(task: str, entry: dict[str, Any]) -> list[str]:
    """Schema problems for one declared input.

    A blank `licence_record` is not a schema problem: the manifest records it and
    `shipping_problems` reports it (D-PRA341-01).
    """
    rel = str(entry.get("path", ""))
    kind = input_kind(entry)
    problems: list[str] = []
    if kind not in ("package", *BORROWED_CIRCUIT_KINDS):
        problems.append(f"{task}: input kind {kind!r} is not 'package', {VENDORED_CIRCUIT!r} "
                        f"or {AUGMENTED_CIRCUIT!r}")
    if not rel or rel.startswith(("/", "\\")) or ".." in Path(rel).parts:
        problems.append(f"{task}: input path {rel!r} must be relative to the package root "
                        "and contain no '..'")
    if not re.fullmatch(r"[0-9a-f]{64}", str(entry.get("sha256", ""))):
        problems.append(f"{task}: input {rel} needs a 64-hex sha256 pin")
    if kind in BORROWED_CIRCUIT_KINDS:
        # One set of source checks for both kinds: an augmented parent is held to everything a
        # vendored circuit is (pin, https source, version, licence, the k256.dev ban).
        if rel and not is_circuit(rel):
            problems.append(f"{task}: {kind} {rel!r} must be a circuit file")
        problems.extend(borrowed_source_problems(f"{task}: {kind} {rel}", entry))
        if kind == AUGMENTED_CIRCUIT:
            problems.extend(augmented_circuit_problems(task, entry))
    elif is_circuit(rel):
        problems.append(
            f"{task}: input {rel} is a circuit file; R10 requires every submitted circuit to be "
            "generated, so a circuit cannot be a declared input unless its kind is "
            f"{VENDORED_CIRCUIT} or {AUGMENTED_CIRCUIT} (D-PRA211-05, D-PRA341-01, "
            "D-HERMES-20261126-01)"
        )
    return problems


class InputError(ValueError):
    """A declared input is missing from the package or its SHA-256 does not match the pin."""


def _hash_tree(root: Path) -> dict[str, str]:
    return {
        p.relative_to(root).as_posix(): sha256_file(p)
        for p in sorted(root.rglob("*"))
        if p.is_file()
    }


def _expand(argv: list[str], **values: str) -> list[str]:
    return [arg.format(**values) for arg in argv]


def diff_hashes(expected: dict[str, str], actual: dict[str, str]) -> dict[str, list[str]]:
    return {
        "missing": sorted(set(expected) - set(actual)),
        "extra": sorted(set(actual) - set(expected)),
        "changed": sorted(k for k in set(expected) & set(actual) if expected[k] != actual[k]),
    }


def stage_inputs(
    inputs: dict[str, list[dict[str, str]]],
    staging: Path,
    package_root: Path = PACKAGE_ROOT,
) -> dict[str, str]:
    """Copy every declared input from `package_root` into `staging` at the same relative path,
    refusing any file whose SHA-256 differs from its pin. Returns `{sha256: relative path}` so the
    rebuild can recognise an output that is a byte copy of an input. `staging` holds nothing else,
    so the generators can read only what the config declares."""
    staged: dict[str, str] = {}
    clashes = declared_inputs_clashes(inputs)
    if clashes:
        raise InputError("; ".join(clashes))
    for task, entries in (inputs or {}).items():
        for entry in entries:
            rel = str(entry.get("path", ""))
            schema = declared_input_problems(task, entry)
            if schema:
                raise InputError("; ".join(schema))
            src = Path(package_root) / rel
            if not src.is_file():
                raise InputError(f"{task}: declared input {src} is missing")
            actual = sha256_file(src)
            if actual != entry["sha256"]:
                raise InputError(f"{task}: {rel} has SHA-256 {actual}, pinned {entry['sha256']}")
            dest = Path(staging) / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            staged[actual] = rel
    return staged


def change_record_problem(repo: Path, commit: str, record: str) -> str | None:
    """Why `record` is not a non-empty file in `commit`, or None. The commit itself is asked,
    not a worktree: a file a generator writes during the rebuild, an untracked file and a name
    that only matches on a case-blind file system are all refused."""
    if not _plain_relative(record):
        return "is not a plain repository path"
    spec = f"{commit}:{record}"
    kind = subprocess.run(["git", "cat-file", "-t", spec], cwd=repo, capture_output=True,
                          text=True, check=False)
    if kind.returncode != 0 or kind.stdout.strip() != "blob":
        return f"is not a file in commit {commit[:12]}"
    size = subprocess.run(["git", "cat-file", "-s", spec], cwd=repo, capture_output=True,
                          text=True, check=False)
    if size.returncode != 0 or not size.stdout.strip().isdigit() or int(size.stdout) == 0:
        return f"is empty in commit {commit[:12]}"
    return None


def augmented_rebuild_problems(
    task: str,
    entry: dict[str, Any],
    actual: dict[str, str],
    staged: dict[str, str],
    without_parent: dict[str, str] | None,
) -> tuple[list[str], dict[str, str]]:
    """What the rebuild shows about one `augmented_circuit` input (D-HERMES-20261126-01).

    `actual` is `{relative output path: sha256}` of what the generator wrote in the clean
    worktree, `staged` is `{sha256: path}` of every declared input, and `without_parent` is what
    the same generator wrote when this parent was withheld (None if it wrote nothing or failed).
    Returns the problems and `{output: parent path}` for an output that was built, is no copy of
    any declared input, and was not rebuilt without its parent. Whether the output matches the
    manifest is the caller's byte-for-byte comparison, the same one every shipped file gets; an
    unchanged copy of the parent is the caller's finding too, since it may ship from any task.
    """
    parent = str(entry.get("path", "?"))
    output = str(entry.get("output") or "")
    problems: list[str] = []
    built: dict[str, str] = {}
    digest = actual.get(output)
    if digest is None:
        problems.append(f"{task}: augmented circuit {output or '?'} was not built from {parent}")
    elif digest == entry.get("sha256"):
        pass  # the unchanged parent: named once, by the caller
    elif digest in staged:
        problems.append(f"{task}: augmented circuit {output} is a byte copy of declared input "
                        f"{staged[digest]}, not a change of {parent}")
    elif without_parent is not None and without_parent.get(output) == digest:
        problems.append(f"{task}: augmented circuit {output} is built the same with its parent "
                        f"{parent} withheld, so it does not come from that parent")
    else:
        built[output] = parent
    return problems, built


def rebuild_in_clean_worktree(
    commit: str,
    generators: dict[str, list[str]],
    expected: dict[str, dict[str, str]],
    *,
    repo: Path = REPO_ROOT,
    timeout_seconds: float | None = None,
    inputs: dict[str, list[dict[str, str]]] | None = None,
    package_root: Path = PACKAGE_ROOT,
) -> dict[str, Any]:
    """Re-run each task's generator at `commit` in a fresh worktree and compare file hashes.

    `generators[task]` is an argv list run from the worktree root; `{out}` expands to an empty
    output directory for that task, `{python}` to this interpreter and `{worktree}` to the
    worktree root. Output paths are compared relative to `{out}`, so a generator must write the
    same relative paths that appear in the manifest's `files` (for example `dfthcsos/angle_k_0.kmb`).

    The generators run with `VQCC_DATA` set to a staging directory holding only the declared
    `inputs` (see `stage_inputs`). Each task's record lists `copied`: the outputs whose bytes
    equal a declared input. Every file must be identical to the manifest. A copied output that
    is a circuit (`is_circuit`) fails, unless that input is a `vendored_circuit`: then the
    shipped file must be byte-identical to the pinned source and the licence-record ticket must
    be set (D-PRA341-01). A copied non-circuit input is accepted and listed in `copied_inputs`
    (D-PRA211-05). `vendored_circuits` maps each matching shipped circuit to its source path.

    An `augmented_circuit` input is a parent, not a shipped file (D-HERMES-20261126-01). It fails
    if any output of any task equals the parent's pin (an unchanged copy belongs under
    `vendored_circuit`), if the rebuild does not produce the entry's named `output`, if that
    output is a byte copy of another declared input, if the generator builds the same output
    with the parent withheld from its inputs (each parent is withheld in turn and the generator
    run once more), or if its `change_record` is not a non-empty file in `commit`. The output
    itself is held to the rule every file is held to: the rebuild from committed code and the
    pinned inputs must match the manifest byte for byte. `augmented_circuits` maps each such
    output to its parent's path. None of this measures how much of the parent survives in the
    output or whether a change lowers cost; that is for the change record and its review.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", commit or ""):
        return {"status": f"FAIL: generator commit {commit!r} is not a clean 40-hex commit"}
    missing = sorted(set(expected) - set(generators))
    if missing:
        return {"status": f"FAIL: no generator configured for {', '.join(missing)}"}
    tmp = Path(tempfile.mkdtemp(prefix="ledger-rebuild-"))
    worktree = tmp / "worktree"
    staging = tmp / "package"
    tasks: dict[str, Any] = {}
    staged: dict[str, str] = {}
    byte_gaps: list[str] = []
    vendored_circuits: dict[str, str] = {}
    augment_gaps: list[str] = []
    augmented_circuits: dict[str, str] = {}
    try:
        staging.mkdir()
        staged = stage_inputs(inputs or {}, staging, package_root)
        subprocess.run(
            ["git", "worktree", "add", "--detach", str(worktree), commit],
            cwd=repo, capture_output=True, text=True, check=True,
        )
        for task in expected:
            out = tmp / "out" / task
            out.mkdir(parents=True)
            argv = _expand(generators[task], out=str(out), python=sys.executable,
                           worktree=str(worktree))
            proc = subprocess.run(
                argv, cwd=worktree, capture_output=True, text=True, timeout=timeout_seconds,
                env={**os.environ, "PYTHONHASHSEED": "0", "VQCC_DATA": str(staging)},
                check=False,
            )
            actual = _hash_tree(out)
            diffs = diff_hashes(expected[task], actual)
            copied = {rel: staged[digest] for rel, digest in sorted(actual.items())
                      if digest in staged}
            for entry in (inputs or {}).get(task, []):
                if input_kind(entry) != VENDORED_CIRCUIT:
                    continue
                matched = [rel for rel, digest in sorted(actual.items())
                           if digest == entry.get("sha256") and is_circuit(rel)]
                if not matched:
                    byte_gaps.append(
                        f"{task}: vendored circuit {entry.get('path', '?')} is not "
                        "byte-identical to the pinned source"
                    )
                for rel in matched:
                    vendored_circuits[rel] = str(entry.get("path", ""))
            for number, entry in enumerate((inputs or {}).get(task, [])):
                if input_kind(entry) != AUGMENTED_CIRCUIT:
                    continue
                record = str(entry.get("change_record") or "")
                missing_record = change_record_problem(repo, commit, record)
                if missing_record:
                    augment_gaps.append(
                        f"{task}: change record {record or '?'} of augmented circuit "
                        f"{entry.get('output') or '?'} {missing_record}")
                # Withhold this parent and run the generator once more: an output that comes
                # out the same was never built from it.
                held = staging / str(entry.get("path", ""))
                aside = tmp / "withheld" / task / str(number)
                probe_out = tmp / "probe" / task / str(number)
                aside.parent.mkdir(parents=True, exist_ok=True)
                probe_out.mkdir(parents=True)
                shutil.move(str(held), str(aside))
                try:
                    probe = subprocess.run(
                        _expand(generators[task], out=str(probe_out), python=sys.executable,
                                worktree=str(worktree)),
                        cwd=worktree, capture_output=True, text=True, timeout=timeout_seconds,
                        env={**os.environ, "PYTHONHASHSEED": "0", "VQCC_DATA": str(staging)},
                        check=False,
                    )
                finally:
                    shutil.move(str(aside), str(held))
                without_parent = _hash_tree(probe_out) if probe.returncode == 0 else None
                gaps, built = augmented_rebuild_problems(task, entry, actual, staged,
                                                         without_parent)
                augment_gaps.extend(gaps)
                augmented_circuits.update(built)
            identical = proc.returncode == 0 and not any(diffs.values())
            tasks[task] = {
                "identical": identical,
                "copied": copied,
                "returncode": proc.returncode,
                "argv": argv,
                "diffs": diffs,
                "stderr_tail": proc.stderr[-2000:],
            }
    except InputError as exc:
        return {"status": f"FAIL: declared input: {exc}", "commit": commit, "tasks": tasks}
    except (OSError, subprocess.SubprocessError) as exc:
        detail = getattr(exc, "stderr", "") or ""
        return {"status": f"FAIL: {exc} {detail}".strip(), "commit": commit, "tasks": tasks}
    finally:
        subprocess.run(["git", "worktree", "remove", "--force", str(worktree)],
                       cwd=repo, capture_output=True, text=True, check=False)
        shutil.rmtree(tmp, ignore_errors=True)
        # If the remove failed, drop the stale .git/worktrees entry too.
        subprocess.run(["git", "worktree", "prune"], cwd=repo, capture_output=True, text=True,
                       check=False)
    problems = []
    bad = [t for t, r in tasks.items() if not r["identical"]]
    if bad:
        problems.append(f"rebuild differs for {', '.join(bad)}")
    by_path = {str(entry.get("path")): entry
               for entries in (inputs or {}).values() for entry in entries}
    copied_circuits = []
    for task, record in tasks.items():
        for rel, src in record["copied"].items():
            entry = by_path.get(src)
            # An augmented parent may not ship unchanged from any task, under any name.
            if entry is not None and input_kind(entry) == AUGMENTED_CIRCUIT:
                augment_gaps.append(
                    f"{task}: augmented circuit parent {src} ships unchanged as {rel}; an "
                    f"unchanged copy must be declared {VENDORED_CIRCUIT}")
                continue
            if not is_circuit(rel):
                continue
            if entry is not None and input_kind(entry) == VENDORED_CIRCUIT:
                continue
            copied_circuits.append(f"{rel} ({task}, copy of package {src})")
    if copied_circuits:
        problems.append("copied competition-package circuits, not generated (R10): "
                        + "; ".join(copied_circuits))
    problems.extend(byte_gaps)
    problems.extend(augment_gaps)
    problems.extend(vendored_circuit_licence_problems(inputs))
    copied_inputs = {rel: src for r in tasks.values() for rel, src in r["copied"].items()
                     if not is_circuit(rel)
                     and input_kind(by_path.get(src) or {}) != AUGMENTED_CIRCUIT}
    status = "PASS" if not problems else "FAIL: " + "; ".join(problems)
    return {"status": status, "commit": commit, "inputs": staged, "copied_inputs": copied_inputs,
            "vendored_circuits": vendored_circuits, "augmented_circuits": augmented_circuits,
            "tasks": tasks}


# --- Ledger self-checks -----------------------------------------------------------------------


def _sample_tasks() -> dict[str, TaskRecord]:
    return {
        t: TaskRecord(task=t, provenance=Provenance(licence="own"), files={f"{t}.kmb": "0" * 64},
                      cost=2.0, baseline_cost=4.0, measured=True)
        for t in TASKS
    }


def check_manifest_roundtrip() -> dict[str, Any]:
    try:
        with tempfile.TemporaryDirectory() as tmp:
            manifest = create_manifest(candidate_id="health-check", tasks=_sample_tasks())
            path = write_manifest(manifest, Path(tmp) / "m.json")
            ok = read_manifest(path) == manifest and manifest.geometric_mean == 2.0
            return {"status": "PASS" if ok else "FAIL: round trip changed the manifest"}
    except Exception as exc:
        return {"status": f"FAIL: {exc}"}


def check_scorecard_cap() -> dict[str, Any]:
    from ledger.scorecard import DAILY_CAP, SubmissionCapExceeded, record_submission

    try:
        with tempfile.TemporaryDirectory() as tmp:
            candidate = create_manifest(candidate_id="health-check", tasks=_sample_tasks(),
                                        zip_sha256="0" * 64)
            candidate.gates += [GateRecord(gate=g, status="PASS", timestamp_utc="",
                                           zip_sha256=candidate.zip_sha256) for g in GATE_IDS]
            now = datetime(2026, 10, 24, 12, tzinfo=timezone.utc)
            for i in range(DAILY_CAP):
                record_submission(candidate, f"k{i}", root=Path(tmp), now=now)
            try:
                record_submission(candidate, "k-over", root=Path(tmp), now=now)
                return {"status": "FAIL: a fourth submission was recorded"}
            except SubmissionCapExceeded:
                pass
            record_submission(candidate, "k-next-day", root=Path(tmp), now=now + timedelta(days=1))
            return {"status": "PASS"}
    except Exception as exc:
        return {"status": f"FAIL: {exc}"}


def check_gate_config() -> dict[str, Any]:
    try:
        from ledger.gates.runner import DEFAULT_CONFIG, load_config

        config = load_config(DEFAULT_CONFIG)
        return {"status": "PASS", "gates": [g.id for g in config.gates]}
    except Exception as exc:
        return {"status": f"FAIL: {exc}"}


def check_examples() -> dict[str, Any]:
    try:
        paths = sorted(EXAMPLES_DIR.glob("*.json"))
        if not paths:
            return {"status": "FAIL: no example manifests"}
        for path in paths:
            read_manifest(path)
        return {"status": "PASS", "examples": [p.name for p in paths]}
    except Exception as exc:
        return {"status": f"FAIL: {exc}"}


def run_benchmark_health(
    manifest: RunManifest | None = None,
    generators: dict[str, list[str]] | None = None,
) -> dict[str, Any]:
    """Run every check; with a manifest and generator commands, also the rebuild check."""
    checks: dict[str, Any] = {
        "manifest_roundtrip": check_manifest_roundtrip(),
        "scorecard_cap": check_scorecard_cap(),
        "gate_config": check_gate_config(),
        "examples": check_examples(),
    }
    if manifest is not None and generators is not None:
        checks["reproducibility"] = rebuild_in_clean_worktree(
            manifest.generator_commit, generators, {t: r.files for t, r in manifest.tasks.items()}
        )
    overall = all(v.get("status") == "PASS" for v in checks.values())
    return {
        "checks": {k: v.get("status", "FAIL") for k, v in checks.items()},
        "details": checks,
        "overall": "PASS" if overall else "FAIL",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ledger health and reproducibility checks")
    parser.add_argument("--manifest", type=Path, help="candidate manifest to rebuild")
    parser.add_argument("--config", type=Path, help="gate config with the generator commands")
    args = parser.parse_args(argv)
    manifest = generators = None
    if args.manifest:
        from ledger.gates.runner import DEFAULT_CONFIG, load_config

        manifest = read_manifest(args.manifest)
        generators = load_config(args.config or DEFAULT_CONFIG).generators
    report = run_benchmark_health(manifest, generators)
    print(json.dumps(report, indent=2, default=str))
    return 0 if report["overall"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
