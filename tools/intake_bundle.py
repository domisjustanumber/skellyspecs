#!/usr/bin/env python3
"""Check the local draft of a contribution: a payload folder and its fields file.

The rules are in `model-sidecars/model-addition-workflow/hand-over.md` and
`model-sidecars/model-addition-workflow/batch-conversion-check.md`.

Usage, in the environment of this repository::

    uv run python -B tools/intake_bundle.py pack --dry-run --from DIR --fields FILE.json --root INTAKES

`--root` is the hand-over folder `intakes/` of skellytracker. The `external` paths are relative to the
folder above it. It has no default, because the tool has no path into another repository
(ADR-2DJ8, item 7). The tool reads the files in the payload folder, and it writes nothing. It gives the
format checks only. It reads each Python file of a payload as text and never runs it (ADR-AD33,
`tools/reference_check.py`). It runs no ONNX file (ADR-271H). It reads a proposal patch
`skellytracker.patch` as text and never applies it (ADR-6J8E). `tools/parity_check.py` checks the parity
files of a model, and it loads no array (ADR-T41E).

This file and each local module that it imports have no import of skellytracker, onnx or onnxruntime, at
any level. The checks that need them are in `skellytracker/tests/repo_tools/intake_gate.py` of skellytracker.
The commands for the bundles from before ADR-S0TT are in `tools/old_bundles.py`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import unquote

import check_links
import check_private_data
import make_pipeline_schema
import make_vectors
import yaml
from parity_check import SHA40, SHA64, parity_problems
from plain_data import read_yaml, unique_yaml
from reference_check import (
    PIPELINE_SPEC,
    PROFILE_MODULE,
    SECTION_FOLDERS,
    SPEC,
    module_names,
    reference_problems,
    section_id,
    static_module,
)
from vector_form import file_problems

REPO_ROOT = Path(__file__).resolve().parents[1]  # the checkout of the spec that holds this file
SPECS = (SPEC, PIPELINE_SPEC)

BUNDLE_FORMAT = 1
TEXT_SUFFIXES = {".md", ".yaml", ".yml", ".py", ".json", ".txt", ".csv", ".toml", ".patch"}
# shortcut: a suffix test only; an ONNX external-data file with another name passes; add a magic check if one appears.
FORBIDDEN_SUFFIXES = (".onnx", ".onnx.data", ".ort")
# Compiled Python cannot be reviewed as text (ADR-1GG7).
COMPILED_SUFFIXES = (".pyc", ".pyo")
VECTOR_LIMIT = 256 * 1024


def link_findings(folder: Path, rels: object, manifest: dict, repo: Path = REPO_ROOT) -> list[str]:
    """Return one text for each relative link of a proposal `.md` file that fails from its record path.

    The link test checks each record as `tools/tests/test_links.py` does: the file of a link is a
    file of the bundle or of `repo`, and its `#anchor` is a heading of that Markdown file. A record
    is a byte copy, so such a link is a finding (ADR-730P).
    """
    if manifest.get("kind") != "proposal":
        return []
    contribution = manifest.get("contributes_to")
    record = (
        f"{spec_folder(manifest)}/proposals/{contribution}/contributions/{manifest.get('contributor')}"
        if contribution
        else f"{spec_folder(manifest)}/proposals/{manifest.get('name')}"
    )
    listed = set(rels)
    found: list[str] = []
    for rel in sorted(r for r in listed if r.endswith(".md") and (folder / r).is_file()):
        for number, target in check_links.links(folder / rel):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.IGNORECASE):
                continue
            file_part, _, anchor = target.partition("#")
            parts: list[str] = []
            for part in ((Path(record) / rel).parent / unquote(file_part)).as_posix().split("/"):
                if part == "..":
                    if parts:
                        parts.pop()
                elif part not in ("", "."):
                    parts.append(part)
            resolved = "/".join(parts) if file_part else f"{record}/{rel}"
            inside = resolved.removeprefix(record + "/") if resolved.startswith(record + "/") else None
            dest = folder / inside if inside in listed else repo / resolved
            if not dest.exists():
                found.append(f"{rel}:{number}: the link {target} does not resolve from {record}/")
            elif anchor and dest.suffix.lower() == ".md" and unquote(anchor) not in check_links.anchors(dest):
                found.append(f"{rel}:{number}: the link {target} names a heading that does not exist")
    return found


def refused_file(rel: str) -> str | None:
    """Return why the check refuses the payload file `rel`, or None (ADR-AD33; ADR-1GG7)."""
    lower = rel.lower()
    if lower.endswith(FORBIDDEN_SUFFIXES):
        return f"{rel}: do not copy ONNX files into a bundle; name them in external"
    if lower.endswith(COMPILED_SUFFIXES) or "__pycache__" in lower.split("/"):
        return f"{rel}: do not put compiled files in a bundle; run Python with -B"
    return None


PATCH_FILE = "skellytracker.patch"
# The folder that a patch can change: the package folder that the name of PATCH_FILE gives
# ([Patches] of hand-over.md).
PATCH_SCOPE = "skellytracker/"
PATCH_PATH = re.compile(r"^(?:diff --git a/(\S+) b/(\S+)|--- a/(\S+)|\+\+\+ b/(\S+)|(?:rename|copy) (?:from|to) (\S+))$")
PATCH_BINARY = re.compile(r"^(?:GIT binary patch|Binary files .* differ)$")


def patch_problems(text: str, scope: str = PATCH_SCOPE) -> list[str]:
    """Return why a patch leaves its scope (ADR-6J8E, items 2 and 3). The patch is read as text, never applied.

    `scope` is the one folder, with a trailing `/`, that the paths of the patch can be in.
    """
    lines = text.split("\n")
    problems = [f"{PATCH_FILE}: a binary change; a patch holds only text changes" for line in lines if PATCH_BINARY.match(line)][:1]
    paths = sorted({path for line in lines if (match := PATCH_PATH.match(line)) for path in match.groups() if path})
    if not paths:
        problems.append(f"{PATCH_FILE}: not a unified diff with a/ and b/ paths")
    problems += [
        f"{PATCH_FILE}: {path}: a patch changes only {scope} and no conftest.py; this stops the review"
        for path in paths
        if not path.startswith(scope) or path.rsplit("/", 1)[-1] == "conftest.py"
    ]
    return problems


def patch_findings(manifest: dict, rels: object, read, scope: str = PATCH_SCOPE) -> list[str]:  # noqa: ANN001
    """Return the patch findings of a payload: its kind, `patch_release` and `patch_problems` (ADR-6J8E)."""
    release = manifest.get("patch_release")
    if PATCH_FILE not in rels:
        return [f"patch_release needs the file {PATCH_FILE}"] if release is not None else []
    if manifest.get("kind") != "proposal" or manifest.get("contributes_to"):
        return [f"{PATCH_FILE}: only a proposal that is not a contribution can hold a patch"]
    problems = [] if release is not None else [f"{PATCH_FILE}: set patch_release to the release tag of the patch"]
    return problems + patch_problems(read(PATCH_FILE), scope)

KINDS = ("model", "proposal", "pipeline")  # pipeline: ADR-271H
VERDICTS = ("describes", "does not describe", "pending")
BATCH_VERDICTS = ("converts", "does not convert", "not applicable", "to run")
BATCH_REASONS = ("host-runtime-cannot-load", "missing-verification-batch", "no-signal")

COMMON_KEYS = (
    "bundle_format",
    "kind",
    "name",
    "contributor",
    "version",
    "source_commit",
    "spec_commit",
    "spec_version",
    "created",
    "sections",
    "related",
    "files",
    "external",
)
KIND_KEYS = {
    "model": ("verdict", "batch_conversion", "batch_conversion_reason", "batch_forced", "batch_forced_reason",
              "no_static_reason"),
    "proposal": ("base", "depends_on", "contributes_to"),
    "pipeline": ("depends_on",),
}
OPTIONAL_KEYS = {"model": (), "proposal": ("patch_release",), "pipeline": ()}  # ADR-6J8E, item 2
COMPUTED =("files", "version", "created", "spec_version")
EXTERNAL_KEYS = ("path", "role", "size", "batch", "precision", "published")
# The provenance key sets. The header of model-sidecars/inventory.yaml gives their meaning;
# tools/tests/test_examples.py checks the inventory with them.
COPY_KEYS = {"exporter", "exporter_path", "kind", "exporter_layout_path", "tracked", "commit"}
# An example entry of example/provenance.yaml; notes optional. It has no source: the session takes
# source from the example sidecar (ADR-ZXD7, item 6).
PROVENANCE_KEYS = COPY_KEYS
# An example entry of inventory.yaml. Each entry has bundle (ADR-ZXD7, item 6; ADR-C0YD).
INVENTORY_KEYS = COPY_KEYS | {"edits", "notes", "bundle"}
FRAGMENT_KEYS = {"exporter", "exporter_path", "tracked", "commit", "notes"}

SOURCE_BATCH = 3
PROFILE = {"profile_id": "static-batch-v1"}  # the whole batching.batch_conversion of a b3 sidecar (ADR-JAA4)
VERIFICATION_BATCHES = (1, 2, 3, 6)
FORMS = (SOURCE_BATCH, 1, "dynamic")  # the values of batching.batch (ADR-JAA4)

NODE_SECTION = re.compile(r"^node\.[a-z][a-z0-9_]*$")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
CONTRIBUTOR = re.compile(r"^[a-z0-9][a-z0-9-]*$")
NO_GIT = "none (no git repo)"


class BundleError(Exception):
    """A bundle or a fields file that does not obey the hand-over rules."""


def bundle_id(manifest: dict) -> str:
    return f"{manifest['kind']}-{manifest['name']}@{manifest['contributor']}"


def spec_folder(manifest: dict) -> str:
    """Return the spec of a proposal: the pipeline spec when each section is node.<type>, else the sidecar spec."""
    sections = manifest.get("sections") or []
    nodes = [s for s in sections if isinstance(s, str) and NODE_SECTION.match(s)]
    return PIPELINE_SPEC if sections and len(nodes) == len(sections) else SPEC


def is_text(path: str) -> bool:
    return Path(path).suffix.lower() in TEXT_SUFFIXES


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# --------------------------------------------------------------------------------------------
# Manifest checks
# --------------------------------------------------------------------------------------------


def _is_str_list(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def manifest_problems(manifest: dict, computed: bool = True) -> list[str]:
    """Return one text for each manifest key that is missing, unknown or has a bad value.

    With `computed=False`, the manifest is a fields file: the keys of `COMPUTED` must be absent.
    """
    if not isinstance(manifest, dict):
        return ["the manifest is not a mapping"]
    problems: list[str] = []
    kind = manifest.get("kind")
    if kind not in KINDS:
        return [f"kind must be one of {list(KINDS)}, not {kind!r}"]
    allowed = set(COMMON_KEYS) | set(KIND_KEYS[kind]) | set(OPTIONAL_KEYS[kind])
    required = (allowed if computed else allowed - set(COMPUTED)) - set(OPTIONAL_KEYS[kind])
    # A manifest with no spec_version is from before ADR-ZXD7: pack writes each computed key.
    problems += [
        f"missing key {key}" + ("; pack a new version" if key in COMPUTED else "")
        for key in sorted(required - set(manifest))
    ]
    problems += [f"unknown key {key}" for key in sorted(set(manifest) - allowed)]
    if not computed:
        problems += [f"unknown key {key}" for key in sorted(set(manifest) & set(COMPUTED))]
    release = manifest.get("patch_release")
    if release is not None and not (isinstance(release, str) and release and not re.search(r"\s", release)):
        problems.append("patch_release must be null or the release tag of the patch")
    get = manifest.get
    if get("bundle_format", BUNDLE_FORMAT) != BUNDLE_FORMAT:
        problems.append(f"bundle_format must be {BUNDLE_FORMAT}")
    if "name" in manifest and not NAME.match(str(get("name"))):
        problems.append("name must be a slug or a model_id (letters, digits, '.', '_', '-')")
    if "contributor" in manifest and not CONTRIBUTOR.match(str(get("contributor"))):
        problems.append("contributor must be the lower-case repo name")
    if "source_commit" in manifest and not (
        get("source_commit") == NO_GIT or SHA40.match(str(get("source_commit")))
    ):
        problems.append(f"source_commit must be 40 hex digits or {NO_GIT!r}")
    if "spec_commit" in manifest and not SHA40.match(str(get("spec_commit"))):
        problems.append("spec_commit must be 40 hex digits")
    if computed and not DATE.match(str(get("created", ""))):
        problems.append("created must be YYYY-MM-DD")
    if computed and "spec_version" in manifest and not SEMVER.match(str(get("spec_version"))):
        problems.append("spec_version must be MAJOR.MINOR.PATCH, a version heading of the changelog")
    if computed and not (isinstance(get("version"), int) and get("version", 0) >= 1):
        problems.append("version must be an integer of 1 or more")
    if "sections" in manifest and not (_is_str_list(get("sections")) and get("sections")):
        problems.append("sections must be a list of one or more section IDs")
    if "related" in manifest and not _is_str_list(get("related")):
        problems.append("related must be a list of bundle IDs")
    if kind == "proposal":
        sections = get("sections") if _is_str_list(get("sections")) else []
        if any(NODE_SECTION.match(s) for s in sections) and not all(NODE_SECTION.match(s) for s in sections):
            problems.append("sections must be all node.<type> sections (pipeline spec) or none (sidecar spec)")
        problems += [
            f"{key} must be a string or null"
            for key in ("base", "contributes_to")
            if key in manifest and not (get(key) is None or isinstance(get(key), str))
        ]
        if "depends_on" in manifest and not _is_str_list(get("depends_on")):
            problems.append("depends_on must be a list of bundle IDs")
    elif kind == "pipeline":
        if "depends_on" in manifest and not _is_str_list(get("depends_on")):
            problems.append("depends_on must be a list of bundle IDs")
        if _is_str_list(get("sections")) and not all(NODE_SECTION.match(s) for s in get("sections")):
            problems.append("sections of a pipeline must be the node sections node.<type> that it uses")
    else:
        if "verdict" in manifest and get("verdict") not in VERDICTS:
            problems.append(f"verdict must be one of {list(VERDICTS)}")
        if "batch_conversion" in manifest and get("batch_conversion") not in BATCH_VERDICTS:
            problems.append(f"batch_conversion must be one of {list(BATCH_VERDICTS)}")
        reason = get("batch_conversion_reason")
        if get("batch_conversion") == "to run":
            if reason not in BATCH_REASONS:
                problems.append(f"batch_conversion_reason must be one of {list(BATCH_REASONS)}")
        elif reason is not None:
            problems.append("batch_conversion_reason must be null unless batch_conversion is 'to run'")
        forced, why = get("batch_forced"), get("batch_forced_reason")
        if "batch_forced" in manifest and (forced not in (None, 1, "dynamic") or isinstance(forced, bool)):
            problems.append("batch_forced must be null, 1 or 'dynamic'")
        if forced is None and why is not None:
            problems.append("batch_forced_reason must be null unless batch_forced is set")
        if forced is not None and not (isinstance(why, str) and why.strip()):
            problems.append("batch_forced_reason must give the reason for batch_forced")
        items = get("external")
        dynamic_only = isinstance(items, list) and bool(items) and all(
            isinstance(i, dict) and i.get("batch") == "dynamic" for i in items
        )
        # A dynamic-only family states why it has no static graph, or forces dynamic (ADR-JB5J, item 2).
        no_static = get("no_static_reason")
        if no_static is not None and not (isinstance(no_static, str) and no_static.strip()):
            problems.append("no_static_reason must be null or give the reason")
        if no_static is not None and not (dynamic_only and forced is None):
            problems.append("no_static_reason must be null unless each external file is dynamic and batch_forced is null")
        if "no_static_reason" in manifest and dynamic_only and forced is None and no_static is None:
            problems.append(
                "only dynamic external files need no_static_reason (why the model cannot export a static graph), "
                "or batch_forced: dynamic with batch_forced_reason"
            )
        if (
            "batch_forced" in manifest and forced is None and get("batch_conversion") == "not applicable"
            and not dynamic_only
        ):
            problems.append(
                "batch_conversion 'not applicable' needs batch_forced, or only dynamic external files "
                "with no_static_reason: the batch check runs by default"
            )
        if (forced is not None or (dynamic_only and no_static)) and reason == "missing-verification-batch":
            problems.append(
                "batch_conversion_reason 'missing-verification-batch' is not possible with batch_forced, "
                "or with only dynamic external files and no_static_reason: V0 then gives 'not applicable'"
            )
    external = get("external", [])
    if not isinstance(external, list):
        problems.append("external must be a list")
        external = []
    for number, item in enumerate(external, 1):
        keys = set(EXTERNAL_KEYS) | ({"sha256"} if computed else set())
        if not isinstance(item, dict) or set(item) != keys:
            problems.append(f"external[{number}] must have exactly the keys {sorted(keys)}")
            continue
        if not str(item["path"]).startswith("../") or "\\" in str(item["path"]):
            problems.append(f"external[{number}].path must start with ../ and use '/'")
        if not (isinstance(item["batch"], int) or item["batch"] == "dynamic"):
            problems.append(f"external[{number}].batch must be an integer or 'dynamic'")
        if not isinstance(item["published"], bool):
            problems.append(f"external[{number}].published must be true or false")
        if computed and not SHA64.match(str(item["sha256"])):
            problems.append(f"external[{number}].sha256 must be 64 hex digits")
    if computed:
        files = get("files", [])
        if not isinstance(files, list):
            problems.append("files must be a list")
            files = []
        for number, item in enumerate(files, 1):
            if not isinstance(item, dict) or set(item) != {"path", "sha256", "bytes"}:
                problems.append(f"files[{number}] must have exactly the keys path, sha256, bytes")
                continue
            path = str(item["path"])
            if path.startswith("/") or ".." in Path(path).parts or "\\" in path or re.match(r"^[A-Za-z]:", path):
                problems.append(f"files[{number}].path must be relative, with '/' and no '..'")
            if not SHA64.match(str(item["sha256"])) or not isinstance(item["bytes"], int):
                problems.append(f"files[{number}] needs a 64 hex sha256 and an integer bytes")
    return problems


# --------------------------------------------------------------------------------------------
# verify (reads YAML: run it in the environment of this repository)
# --------------------------------------------------------------------------------------------


def _git(repo: Path, *arguments: str) -> subprocess.CompletedProcess:
    git = shutil.which("git")
    if git is None:
        raise BundleError("git is not on the PATH")
    return subprocess.run(  # noqa: S603
        [git, "-C", str(repo), *arguments], capture_output=True, text=True, check=False
    )


def changed_sections(spec_commit: str, repo: Path = REPO_ROOT) -> list[str] | None:
    """Return the IDs of the sections that changed since `spec_commit`, or None when git has no such commit."""
    if _git(repo, "cat-file", "-e", f"{spec_commit}^{{commit}}").returncode != 0:
        return None
    result = _git(repo, "diff", "--name-only", spec_commit, "HEAD", "--", f"{SPEC}/", f"{PIPELINE_SPEC}/nodes/")
    ids = set()
    for rel in result.stdout.splitlines():
        parts = rel.split("/")
        folders = SECTION_FOLDERS if rel.startswith(f"{SPEC}/") else ("nodes",)
        if parts[1] not in folders or not rel.endswith(".md"):
            continue
        path = repo / rel
        if not path.is_file():
            ids.add(rel)
            continue
        ids.add(section_id(path) or rel)
    return sorted(ids)


def vector_problems(data: object, section: str, folders: list[Path]) -> list[str]:
    """Return the form problems of one bundle or record vector file (ADR-8DSW, item 2).

    `folders` are bundle or record folders, the own folder first. The functions of a case are the
    top-level `def` names of `reference/<section_module>.py` of the first folder that has it. The
    check reads that file as text and never runs it (ADR-AD33, item 2). Without such a file, the
    producer of this checkout gives them. The rule IDs are those of the section files and of part
    2.4 of each `proposal.md` in `folders`. A skellytracker entry of `verified_against` gets a
    check of its form only: the check imports no skellytracker function.
    """
    module = f"{section.replace('.', '_')}.py"
    own = next((f / "reference" / module for f in folders if (f / "reference" / module).is_file()), None)
    rules = set(make_vectors.rule_ids())
    for folder in folders:
        if (folder / "proposal.md").is_file():
            text = (folder / "proposal.md").read_text(encoding="utf-8", errors="replace")
            rules |= make_vectors.proposal_rules(text)
    loaded: list = []

    def reference():  # noqa: ANN202
        if not loaded:
            loaded.append(
                static_module(own.stem, reference_problems(own)[1]) if own else make_vectors.producer(section)
            )
        return loaded[0]

    try:
        return file_problems(data, rules, reference=reference)
    except Exception as exc:  # noqa: BLE001  # a producer that does not load, or data the check cannot read
        return [f"the form check stopped: {type(exc).__name__}: {exc}"]


def _payload_problems(folder: Path, rel: str, repo: Path) -> list[str]:
    data, problem = read_yaml(folder, rel)
    if problem:
        return [problem]
    problems = []
    if rel == "vector-runs.yaml":
        if not isinstance(data, dict) or set(data) != {"exporter", "commit", "runs"}:
            return ["vector-runs.yaml must have exactly the keys exporter, commit, runs"]
        if not SHA40.match(str(data["commit"])):
            problems.append("vector-runs.yaml commit must be 40 hex digits")
        if not isinstance(data["runs"], (list, type(None))):
            return [*problems, "vector-runs.yaml runs must be a list"]
        for number, run in enumerate(data["runs"] or [], 1):
            keys = {"section", "function", "vectors_sha256", "cases", "result"}
            if not isinstance(run, dict) or set(run) != keys:
                problems.append(f"vector-runs.yaml runs[{number}] must have exactly the keys {sorted(keys)}")
                continue
            if run["result"] not in ("pass", "fail", "no vectors"):
                problems.append(f"vector-runs.yaml runs[{number}].result must be pass, fail or no vectors")
            if run["result"] != "no vectors" and not SHA64.match(str(run["vectors_sha256"])):
                problems.append(f"vector-runs.yaml runs[{number}].vectors_sha256 must be 64 hex digits")
            if not isinstance(run["cases"], (dict, type(None))):
                problems.append(f"vector-runs.yaml runs[{number}].cases must be a mapping")
            elif any(v not in ("pass", "fail", "not used") for v in (run["cases"] or {}).values()):
                problems.append(f"vector-runs.yaml runs[{number}].cases values must be pass, fail or not used")
            if run["result"] != "no vectors" and SHA64.match(str(run["vectors_sha256"])):
                landed = repo / SPEC / "vectors" / f"{run['section']}.yaml"
                if not landed.is_file():
                    problems.append(f"vector-runs.yaml runs[{number}]: no landed vector file for {run['section']}")
                elif sha256(landed.read_bytes()) != run["vectors_sha256"]:
                    problems.append(
                        f"vector-runs.yaml runs[{number}]: vectors_sha256 is not the hash of the landed vector "
                        "file; run the cases again"
                    )
    elif rel == "example/provenance.yaml":
        if not isinstance(data, dict) or not set(data) <= {"examples", "fragments"}:
            return ["example/provenance.yaml must have only the keys examples and fragments"]
        for key in ("examples", "fragments"):
            if not isinstance(data.get(key), (dict, type(None))):
                return [f"example/provenance.yaml {key} must be a mapping"]
        for path, entry in (data.get("examples") or {}).items():
            if not isinstance(entry, dict) or not PROVENANCE_KEYS <= set(entry) <= PROVENANCE_KEYS | {"notes"}:
                problems.append(f"example/provenance.yaml examples[{path}] must have the keys {sorted(PROVENANCE_KEYS)} and may have notes")
            elif entry["kind"] != "export":
                problems.append(f"example/provenance.yaml examples[{path}].kind must be export")
        for path, entry in (data.get("fragments") or {}).items():
            if not isinstance(entry, dict) or set(entry) != FRAGMENT_KEYS:
                problems.append(f"example/provenance.yaml fragments[{path}] must have exactly the keys {sorted(FRAGMENT_KEYS)}")
    return problems


def _publish_problems(folder: Path, listed: list[str], manifest: dict) -> list[str]:
    """Return the findings of the publish rule (every verdict) and of the dynamic check (ADR-JB5J)."""
    findings: list[str] = []
    external = manifest["external"]
    verdict, forced = manifest["batch_conversion"], manifest["batch_forced"]

    def load(rel: str, report: bool = True) -> dict:
        if rel not in listed:
            return {}
        data, problem = read_yaml(folder, rel)
        if problem and report:
            findings.append(problem)
        return data if isinstance(data, dict) else {}

    published = {i["batch"] for i in external if i["published"]}
    pairs = sorted({(i["size"], i["precision"]) for i in external}, key=str)
    # A `describes` bundle lands an example, so each pair publishes one file (ADR-JB5J, item 4).
    if published or manifest.get("verdict") == "describes":
        for size, precision in pairs:
            count = sum(i["published"] for i in external if (i["size"], i["precision"]) == (size, precision))
            if count != 1:
                findings.append(f"publish rule: {size} {precision} must have exactly one published file, not {count}")
    if len(published) > 1 or not published <= set(FORMS):
        findings.append(
            f"publish rule: each published file must have one batch form ({SOURCE_BATCH}, 1 or dynamic), "
            f"not {sorted(map(str, published))}"
        )
    elif published:
        (form,) = published
        # A `to run` bundle plans its form; the session verdict decides it (hand-over.md, "The session run").
        # The session cannot add a missing verification batch, so that reason allows no form (ADR-JB5J, item 2).
        unverifiable = manifest.get("batch_conversion_reason") == "missing-verification-batch"
        allowed = {forced} if forced is not None else {
            "converts": {SOURCE_BATCH}, "does not convert": {1, "dynamic"}, "not applicable": {"dynamic"},
            "to run": set() if unverifiable else set(FORMS),
        }.get(verdict, set())
        if form not in allowed:
            findings.append(
                f"publish rule: the batch form {form} is not allowed with batch_conversion {verdict!r} "
                f"and batch_forced {forced!r}"
                + ("; export the verification batches 1, 2, 3 and 6, or set batch_forced" if unverifiable else "")
            )
        if form == SOURCE_BATCH:
            missing = [
                f"{s}/{p}/b{n}" for s, p in pairs for n in VERIFICATION_BATCHES
                if not any((i["size"], i["precision"], i["batch"]) == (s, p, n) for i in external)
            ]
            if missing:
                findings.append(f"publish rule: a b{SOURCE_BATCH} publish needs the verification batches: {missing}")
    source = published == {SOURCE_BATCH}
    examples = load("example/provenance.yaml", report=False).get("examples")
    examples = examples if isinstance(examples, dict) else {}
    published_files = {
        Path(i["path"]).name: (str(i["batch"]), i["precision"]) for i in external if i["published"]
    }
    # shortcut: reads the top-level `batching` and `sizes` of the sidecar only, not a `$ref`;
    # enough for the spec examples.
    for rel in (f"example/{path}" for path in examples):
        if rel not in listed:
            continue
        sidecar = load(rel)
        batching = sidecar.get("batching") or {}
        sidecar_batch = str(batching.get("batch"))  # one batch for each size and precision (ADR-JAA4)
        listed_files: dict[str, tuple[str, str]] = {}
        sizes = sidecar.get("sizes")
        for size in sizes.values() if isinstance(sizes, dict) else []:
            artifacts = ((size or {}).get("onnx") or {}).get("precision_artifacts") or {}
            for precision, entry in artifacts.items() if isinstance(artifacts, dict) else []:
                if isinstance(entry, dict) and entry.get("filename"):
                    listed_files[entry["filename"]] = (sidecar_batch, precision)
        if isinstance(sizes, dict):
            for name, (batch, precision) in sorted(published_files.items()):
                if listed_files.get(name) != (batch, precision):
                    findings.append(
                        f"precision mismatch: {name} is batch {batch} {precision} in the manifest "
                        f"but not in {rel}"
                    )
            findings += [
                f"{rel}: {name} has no published external entry"
                for name in sorted(set(listed_files) - set(published_files))
            ]
        if (batching.get("batch_conversion") is not None) != source:
            findings.append(
                f"publish rule: {rel} must have batching.batch_conversion "
                f"if and only if the published batch is {SOURCE_BATCH}"
            )
        elif source and batching["batch_conversion"] != PROFILE:
            findings.append(f"publish rule: {rel} must have batching.batch_conversion: {PROFILE}")
        if source and batching.get("batch") != SOURCE_BATCH:
            findings.append(f"publish rule: {rel} must have batching.batch: {SOURCE_BATCH}")
    if source and verdict == "converts":
        fragment = (
            (load("batch/conversion.yaml").get("batching") or {}).get("batch_conversion") or {}
            if "batch/conversion.yaml" in listed
            else {}
        )
        if fragment != PROFILE:
            findings.append(f"publish rule: batch/conversion.yaml must have batching.batch_conversion: {PROFILE}")
    dynamic = sorted(
        {(i["size"], i["precision"]) for i in external if i["published"] and i["batch"] == "dynamic"}, key=str
    )
    if dynamic:
        report = load("batch/report.json")
        checks = {
            (c.get("size"), c.get("precision")): c
            for c in report.get("dynamic_check") or []
            if isinstance(c, dict)
        }
        for size, precision in dynamic:
            check = checks.get((size, precision))
            if check is not None and check.get("result") == "pass":
                continue
            if "batch/report.json" not in listed:
                state = "has no batch/report.json"
            elif check is None:
                state = "has no entry in batch/report.json"
            else:
                state = f"is {check.get('result')}" + (f" ({check['reason']})" if check.get("reason") else "")
            findings.append(
                f"{size} {precision}: the dynamic check {state}; do not publish the dynamic export; "
                "publish another batch form or fix the export"
            )
    return findings


# The landed sidecars of the spec.
SIDECAR_ROOT = f"{SPEC}/examples/detectors"


def _sidecars(model_id: str, folders: list[Path]) -> dict[str, str]:
    """Return {source.name: sha256 of the bytes} of each sidecar `<model_id>.yaml` under the folders. The last folder wins."""
    found: dict[str, str] = {}
    for folder in folders:
        for path in sorted(folder.rglob(f"{model_id}.yaml")) if folder.is_dir() else []:
            data = path.read_bytes()
            try:
                source = (yaml.safe_load(data) or {}).get("source") or {}
            except (yaml.YAMLError, AttributeError):
                continue
            if isinstance(source, dict) and isinstance(source.get("name"), str):
                found[source["name"]] = sha256(data)
    return found


def _pipeline_problems(folder: Path, manifest: dict, sidecar_folders: list[Path], repo: Path) -> list[str]:
    """Return the findings of the pipeline file of a `pipeline` bundle (ADR-271H, item 3).

    The file is data. The check uses only the reference model of this repository and runs no bundle code.
    """
    rel = f"{manifest['name']}.pipeline.yaml"
    path = folder / rel
    if not path.is_file():
        return []
    try:
        data = unique_yaml(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        return [f"{rel}: not valid YAML: {exc}"]
    # The reference model of this checkout, not bundle code.
    model = make_pipeline_schema.load_model(repo / PIPELINE_SPEC / "reference" / "pipeline_config.py")
    try:
        model.PipelineConfig.model_validate(data)
    except ValueError as exc:
        return [f"{rel}: the pipeline spec refuses it: {' '.join(str(exc).split())[:400]}"]
    problems = []
    if data["pipeline_id"] != manifest["name"]:
        problems.append(f"{rel}: pipeline_id {data['pipeline_id']} is not the bundle name {manifest['name']}")
    if data["source"]["name"] != manifest["contributor"]:
        problems.append(f"{rel}: source.name must be the contributor {manifest['contributor']}")
    for node in data["nodes"]:
        if node.get("type") != "onnx_model":
            continue
        params = node.get("params") or {}
        model_id, _, source = str(params.get("key", "")).partition("@")
        digest = _sidecars(model_id, sidecar_folders).get(source)
        where = f"{rel}: node {node.get('id')}"
        if digest is None:
            problems.append(f"{where}: no landed sidecar and no depends_on model bundle has the key {params.get('key')}")
        elif params.get("sidecar_sha256") is None:
            problems.append(f"{where}: a shipped pipeline file needs sidecar_sha256 ({digest})")
        elif params["sidecar_sha256"] != digest:
            problems.append(f"{where}: sidecar_sha256 {params['sidecar_sha256']} is not the sidecar hash {digest}")
    return problems


def _reference_findings(folder: Path, manifest: dict, sections: set[str], prefix: str = "") -> list[str]:
    """Return the findings of each reference module of a payload: its place, and the static check of its text.

    `sections` are the module names that a module can import over the sections of the spec.
    """
    findings: list[str] = []
    own = module_names([manifest])
    for path in sorted((folder / "reference").rglob("*.py")):
        rel = path.relative_to(folder).as_posix()
        if path.parent != folder / "reference" or path.stem not in own | {PROFILE_MODULE}:
            findings.append(f"{prefix}{rel}: not reference/<section_module>.py of a section of the manifest")
        findings += [f"{prefix}{rel}: {p}" for p in reference_problems(path, sections)[0]]
    return findings


def payload_findings(
    folder: Path,
    manifest: dict,
    root: Path,
    repo: Path = REPO_ROOT,
    *,
    terms_of: Iterable[Path] = (),
    owners: Iterable[Path] = (),
    sections: Iterable[str] = (),
    sidecar_folders: Iterable[Path] | None = None,
    patch_scope: str = PATCH_SCOPE,
) -> list[str]:
    """Return the findings of the files in the payload folder `folder`. `manifest` is a fields file or a manifest.

    The `external` paths are relative to the parent of `root`. The check reads the private terms of
    `repo`, of the parent of `root` and of each folder of `terms_of`. It runs no file of the payload.
    `tools/old_bundles.py` gives the last four arguments: the folders of the owner of a contribution, the
    other sections that a module can import, the folders of the landed sidecars, and the folder that a
    patch can change.
    """
    rels = sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())
    rels = [rel for rel in rels if rel != "manifest.yaml"]
    kind = manifest["kind"]
    contribution = kind == "proposal" and manifest["contributes_to"]
    findings: list[str] = []

    # The text form, private data and plans/ paths.
    terms = list(dict.fromkeys(
        term for place in (repo, root.parent, *terms_of) for term in check_private_data.private_terms(place)
    ))
    for rel in rels:
        if reason := refused_file(rel):
            findings.append(reason)
        if not is_text(rel):
            continue
        data = (folder / rel).read_bytes()
        if data.startswith(b"\xef\xbb\xbf") or b"\r" in data:
            findings.append(f"{rel}: a text file must be UTF-8 with no BOM and LF line ends")
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            return [*findings, f"{rel}: a text file must be UTF-8"]  # the checks below read the text
        findings += [f"private data: {f}" for f in check_private_data.scan_text(rel, text, terms)]
        findings += [f"{rel}:{n}: cites a plans/ path" for n, line in enumerate(text.splitlines(), 1) if "plans/" in line]
    findings += link_findings(folder, rels, manifest, repo)

    # The files that the payload must have.
    required = {
        "model": ["intake.md"],
        "proposal": ["evidence.md"] if contribution else ["proposal.md"],
        "pipeline": ["pipeline.md", f"{manifest['name']}.pipeline.yaml"],
    }[kind]
    findings += [
        f"{rel}: a {'contribution' if contribution else kind} bundle needs this file" for rel in required if rel not in rels
    ]
    findings += patch_findings(
        manifest, rels, lambda rel: (folder / rel).read_text(encoding="utf-8"), patch_scope
    )
    if "proposal.md" in rels:
        # Parts 3 and 4 name the reference and vector files by their bundle path.
        text = (folder / "proposal.md").read_text(encoding="utf-8")
        named = set(re.findall(r"`((?:reference|vectors)/[^`<>\s]+)`", text))
        findings += [f"{rel}: proposal.md names this file, but the bundle does not have it" for rel in sorted(named - set(rels))]

    # The reference modules and the vector files.
    findings += _reference_findings(folder, manifest, {*module_names([manifest]), *sections})
    for rel in (r for r in rels if r.startswith("vectors/") and r.endswith(".yaml")):
        section = rel.removeprefix("vectors/").removesuffix(".yaml")
        if section not in manifest["sections"]:
            findings.append(f"{rel}: the section {section} is not in the manifest sections")
        if (folder / rel).stat().st_size > VECTOR_LIMIT:
            findings.append(f"{rel}: a vector file must be 256 KiB or smaller")
        data, problem = read_yaml(folder, rel)
        findings += [problem] if problem else [f"{rel}: {p}" for p in vector_problems(data, section, [folder, *owners])]

    # The external files, and the files of a model or a pipeline.
    for item in manifest["external"]:
        target = (root.parent / item["path"]).resolve()
        if not target.is_file():
            findings.append(f"external file not found: {item['path']}")
        elif target.is_relative_to(root.parent.resolve()):
            findings.append(f"external file must be outside the checkout of the hand-over folder: {item['path']}")
    if kind == "model":
        for rel in ("vector-runs.yaml", "example/provenance.yaml"):
            if rel in rels:
                findings += _payload_problems(folder, rel, repo)
        if any(rel.startswith("parity/") for rel in rels):
            findings += [f"parity/{p}" for p in parity_problems(folder / "parity")]
        findings += _publish_problems(folder, rels, manifest)
    if kind == "pipeline":
        folders = [repo / SIDECAR_ROOT] if sidecar_folders is None else list(sidecar_folders)
        findings += _pipeline_problems(folder, manifest, folders, repo)
    return findings


def drift_findings(manifest: dict, repo: Path = REPO_ROOT) -> list[str]:
    """Return a finding for each section of `manifest` that changed since its `spec_commit`."""
    changed = changed_sections(manifest["spec_commit"], repo)
    if changed is None:
        return ["spec_commit not found in this checkout; pack again on the current checkout"]
    return [
        f"the section {section} changed since spec_commit; rebase on the current text"
        for section in manifest["sections"]
        if section in changed
    ]


# --------------------------------------------------------------------------------------------
# pack --dry-run
# --------------------------------------------------------------------------------------------


def dry_pack(source: Path, fields: dict, root: Path, cwd: Path | None = None, repo: Path = REPO_ROOT) -> list[str]:
    """Return the findings of the draft in the payload folder `source`. It reads the files in place and writes nothing."""
    problems = manifest_problems(fields, computed=False)
    if problems:
        raise BundleError("bad fields file:\n  " + "\n  ".join(problems))
    if not source.is_dir():
        raise BundleError(f"{source} is not a folder")
    findings = [
        f"{key} must be empty: no new bundle goes to intakes/; name each issue and each PR in the PR text"
        for key in ("base", "depends_on", "contributes_to", "related")
        if fields.get(key)
    ]
    if (source / "manifest.yaml").exists():
        findings.append("manifest.yaml: a payload holds no manifest; the fields file is outside the payload folder")
    if fields["kind"] == "proposal" and any((repo / spec / "proposals" / fields["name"]).is_dir() for spec in SPECS):
        findings.append(f"the slug {fields['name']} is the slug of an old record; use a new slug")
    return findings + payload_findings(source, fields, root, repo, terms_of=[cwd or Path.cwd()]) + drift_findings(fields, repo)


def print_findings(findings: list[str]) -> int:
    """Print the findings and return the exit status."""
    print("findings:")
    for finding in findings:
        print(f"  - {json.dumps(finding, ensure_ascii=False)}")
    return 1 if findings else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    pack_parser = commands.add_parser("pack", help="check a draft")
    pack_parser.add_argument("--dry-run", action="store_true", required=True, help="check the draft and write nothing")
    pack_parser.add_argument("--from", dest="source", type=Path, required=True, help="the payload folder")
    pack_parser.add_argument("--fields", type=Path, required=True, help="the fields file, JSON")
    pack_parser.add_argument("--root", type=Path, required=True, help="the hand-over folder intakes/")
    args = parser.parse_args(argv)
    try:
        findings = dry_pack(args.source, json.loads(args.fields.read_text(encoding="utf-8")), args.root)
    except BundleError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print("dry run: nothing written")
    return print_findings(findings)


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main(sys.argv[1:]))
