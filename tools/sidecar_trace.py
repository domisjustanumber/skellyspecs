#!/usr/bin/env python3
"""Trace the sections of the sidecar spec to models, code, tests and vectors.

The section files of ``model-sidecars/`` carry front matter. Its ``selectors`` say which sidecars a
section applies to. Its ``implemented_by``, ``tests`` and ``vectors`` say what implements and checks
the section. This tool joins that front matter with the sidecars that exist.

Commands (through the trace entry point of the host; see "Host" below)::

    matrix [--check]
    impact GIT_RANGE
    examples --exporters-root DIR

**Host.** This module imports no package of a host, for example skellytracker, onnx or
onnxruntime. Each command resolves sidecars, so it needs the sidecar resolver of a host. The host
gives it to ``main`` as ``resolve``, with its package sidecar root as ``package_root``. In
skellytracker, ``skellytracker/tests/repo_tools/sidecar_trace_package.py`` is that entry point. ``main`` without ``resolve``
stops with status 2. The functions that scan take the same two keyword arguments.

``matrix`` writes ``model-sidecars/TRACEABILITY.md``. With ``--check`` it writes nothing and exits
with status 1 when the file is not up to date. Its Implementation status table also gives the
coverage of each section (vector cases, examples by ``kind``, ``V-`` rules with a case, the reference
module, the ``no_model`` reason of ``inventory.yaml``) and the graduation gate (``gate_items``).

``impact`` reads the files that ``git diff --raw GIT_RANGE`` lists. GIT_RANGE is anything that
``git diff`` accepts. For example, ``main..HEAD`` gives the commits of a branch, and ``HEAD`` gives
the uncommitted changes to files that git tracks. A section is reached when its own file or its
vector file changed, or when a function that it names in ``implemented_by`` changed. A function
changed when its text differs between the two sides of the diff (the tool reads both sides with
``git cat-file`` and ``ast``), or when one side lacks it. A new, deleted or unreadable Python file
counts as changed in whole. The report names the models, exporters, skellytracker functions, tests
and vectors that the reached sections reach. A section that its own file or its vector file reaches
lists all its functions. A section that only a function reaches lists the functions that changed.
The tool reads the models from the working tree. It changes no file.

``examples`` compares each reference example with the exporter's copy
(``DIR/<exporter>/<exporter_path>``, from ``model-sidecars/inventory.yaml``). It resolves ``$ref``
on both sides with the resolver of the host and compares the parsed YAML, so comments
and ``$ref`` fragments do not count. When the exporter's copy does not resolve, the tool compares
it as written and says so. It prints to stdout only. CI does not run it: CI has no exporter
checkouts.

**Front matter.** ``FrontMatter`` gives the schema of the front matter. It checks each section file
when the tool loads the sections. ``implemented_by`` names one function for each step of the
section, as ``path::Symbol`` or ``missing``. A ``missing`` step is in the backlog of
``TRACEABILITY.md``. The section has an "Inverse" heading exactly when it has the ``inverse`` step.
Normalization and interpolation have no inverse, so they have no ``inverse`` step and no entry in
the backlog for it.

**Scan.** Two roots hold sidecars: the examples (``model-sidecars/examples/``, with that folder
as the cache dir) and, when the host gives ``package_root``, the package sidecars
(``<package_root>/detectors/``, with ``package_root`` as the cache dir). In skellytracker,
``package_root`` is ``skellytracker/core/model_zoo``. The tool does not scan the old package
sidecars. They are deleted and replaced, not migrated (ADR-AMJ8). It does not read
``<package_root>/landmark_schemas/``: a schema file is not a sidecar. A package
sidecar with the key of an example must have the bytes of that example. The two files are then one
model with the root ``example, package``, and its file is the example. Different bytes are an
error that names the two files. A package sidecar with no example has the root ``package`` and
must hold ``source.name``. A YAML file is a sidecar when its top level has ``schema_version`` and
a ``model_id`` equal to its file name without the extension. The tool skips every other YAML file.
It resolves each sidecar with the resolver of the host, which must check each ``$ref``
hash. In skellytracker, the resolver is ``resolve_sidecar_composition`` of
``skellytracker/core/model_spec/resolution.py``. The key
of a sidecar is ``<model_id>@<source>``: ``source.name`` when the sidecar has it, else the
``source`` of the example in ``inventory.yaml``. Every example holds
``source.name`` now, and no inventory entry has a ``source``, so the examples of this repo do not
use the last fallback. The tool keeps it for an example without ``source``. Then the tool
normalizes the resolved sidecar with ``sidecar_normalize`` and matches the section selectors
against it. ``sidecar_normalize`` is the lead copy
``model-sidecars/reference/sidecar_normalize.py``, which the tool loads by its path.

The tool resolves and matches. It does not validate sidecars.
"""

from __future__ import annotations

import argparse
import ast
import re
import shutil
import subprocess
import sys
from collections import Counter
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field, fields, replace
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, ClassVar

import yaml

import sidecar_refs

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_DIR_PARTS = ("model-sidecars",)
# `resolve(path, sidecar_root)` returns the resolved sidecar, or raises when the sidecar does not resolve.
Resolver = Callable[[Path, Path], Any]


def _load_normalizer() -> ModuleType:
    """Load the lead copy of the selector matching, `model-sidecars/reference/sidecar_normalize.py`.

    The reference folder is not a Python package and its path has a hyphen, so the file loads by
    its path. The path is fixed: it is a file of the checkout of this tool, never a file of a
    bundle or of a record (ADR-AD33).
    """
    path = REPO_ROOT.joinpath(*SPEC_DIR_PARTS, "reference", "sidecar_normalize.py")
    spec = spec_from_file_location("sidecar_normalize", path)
    if spec is None or spec.loader is None or not path.is_file():
        raise ImportError(f"no selector matching module at {path}")
    module = module_from_spec(spec)
    sys.modules[spec.name] = module  # a dataclass reads the module of its class
    spec.loader.exec_module(module)
    return module


sidecar_normalize = _load_normalizer()
SECTION_FOLDERS = ("format", "common", "pre", "post")
NOTE = "Generated by `tools/sidecar_trace.py matrix`; do not edit."

_FRONT = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.DOTALL)
_MAP_ROW = re.compile(
    r"^\|\s*`(?P<id>[^`]+)`\s*\|\s*\[(?P<text>[^\]]+)\]\((?P<file>[^)]+)\)\s*\|\s*(?P<title>.+?)\s*\|\s*$"
)
_SYMBOL_SEPARATOR = "::"
MISSING = "missing"


class TraceError(Exception):
    """A problem in the spec files, the sidecars or the command line."""


def spec_dir(repo_root: Path = REPO_ROOT) -> Path:
    """Return the folder of the split spec."""
    return Path(repo_root).joinpath(*SPEC_DIR_PARTS)


# --------------------------------------------------------------------------------------------
# Section files
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True)
class FrontMatter:
    """The front matter of one section file. This class is the one owner of its schema.

    The fields are the keys, in this order. The front matter has no other key, so it has no
    `since` and no `changed_in`. `parse` checks these rules:

    - `id` and `title` are non-empty strings. The first part of `id` is the section folder.
    - `kind` is one of `KINDS_BY_FOLDER` for the section folder.
    - `selectors` is a list of unique selectors that `sidecar_normalize.parse_selector` accepts.
      A kind of `sidecar_normalize.UNIVERSAL_KINDS` has at most one selector, without `=`. Any
      other kind has at least one selector.
    - `implemented_by` maps each step to a string: `path::Symbol` or `missing`. It has each step
      of `REQUIRED_STEPS` for the kind, and it can have the steps of `OPTIONAL_STEPS`.
    - `external_impl` is a list. `tests` is a list of strings. `vectors` is a string or null.
    - `status` has the key `spec` and one key for each step of `implemented_by`. `spec` is one of
      `SPEC_STATES`. Each step is one of `STEP_STATES`. A step is `missing` in `status` exactly
      when its `implemented_by` value is `missing`.
    """

    id: str
    title: str
    kind: str
    selectors: tuple[str, ...]
    implemented_by: Mapping[str, str]
    external_impl: tuple[Any, ...]
    tests: tuple[str, ...]
    vectors: str | None
    status: Mapping[str, str]

    KINDS_BY_FOLDER: ClassVar[Mapping[str, frozenset[str]]] = MappingProxyType(
        {
            "format": frozenset({"format"}),
            "common": frozenset({"common"}),
            "pre": frozenset({"preprocessor"}),
            "post": frozenset({"postprocessor", "schema"}),
        }
    )
    REQUIRED_STEPS: ClassVar[Mapping[str, frozenset[str]]] = MappingProxyType(
        {
            "format": frozenset({"validate", "load"}),
            "common": frozenset({"validate", "load"}),
            "preprocessor": frozenset({"validate", "forward"}),
            "postprocessor": frozenset({"validate", "decode"}),
            "schema": frozenset({"validate", "load"}),
        }
    )
    OPTIONAL_STEPS: ClassVar[Mapping[str, frozenset[str]]] = MappingProxyType(
        {"preprocessor": frozenset({"inverse"})}
    )
    STEP_STATES: ClassVar[frozenset[str]] = frozenset({"implemented", "partial", MISSING})
    SPEC_STATES: ClassVar[frozenset[str]] = frozenset({"stable", "draft"})

    @classmethod
    def parse(cls, data: Mapping[Any, Any], folder: str, where: str) -> FrontMatter:
        """Check the front matter of a section file in `folder` and return it.

        Raise one `TraceError` that names `where` and each problem.
        """
        problems: list[str] = []
        if missing := [name for name in FRONT_MATTER_KEYS if name not in data]:
            problems.append(f"missing keys: {', '.join(missing)}")
        if unknown := sorted(str(key) for key in data if key not in FRONT_MATTER_KEYS):
            problems.append(f"unknown keys: {', '.join(unknown)}")

        def text(key: str) -> str:
            value = data.get(key)
            if isinstance(value, str) and value:
                return value
            problems.append(f"`{key}` must be a non-empty string")
            return ""

        section_id, title, kind = text("id"), text("title"), text("kind")
        if section_id and section_id.split(".")[0] != folder:
            problems.append(f"`id` {section_id!r} must start with the folder name {folder!r}")
        allowed = cls.KINDS_BY_FOLDER.get(folder, frozenset())
        if kind and kind not in allowed:
            problems.append(f"`kind` {kind!r} is not allowed in {folder!r}: use {sorted(allowed)}")
            kind = ""

        selectors = data.get("selectors")
        if not isinstance(selectors, list) or not all(isinstance(s, str) for s in selectors):
            problems.append("`selectors` must be a list of strings")
            selectors = []
        if len(set(selectors)) != len(selectors):
            problems.append("`selectors` must not repeat a selector")
        for selector in selectors:
            try:
                sidecar_normalize.parse_selector(selector)
            except ValueError as exc:
                problems.append(str(exc))
        if kind in sidecar_normalize.UNIVERSAL_KINDS:
            if len(selectors) > 1 or any("=" in s for s in selectors):
                problems.append(f"a {kind} section has at most one selector, without '='")
        elif kind and not selectors:
            problems.append(f"a {kind} section needs at least one selector")

        implemented_by = data.get("implemented_by")
        steps_ok = isinstance(implemented_by, dict) and all(
            isinstance(v, str) for v in implemented_by.values()
        )
        if not steps_ok:
            problems.append("`implemented_by` must map each step to a string")
            implemented_by = {}
        elif kind:
            required = cls.REQUIRED_STEPS[kind]
            optional = cls.OPTIONAL_STEPS.get(kind, frozenset())
            if not required <= set(implemented_by) <= required | optional:
                problems.append(
                    f"`implemented_by` of a {kind} must have the steps {sorted(required)}"
                    + (f" and can have {sorted(optional)}" if optional else "")
                )

        if not isinstance(data.get("external_impl"), list):
            problems.append("`external_impl` must be a list")
        tests = data.get("tests")
        if not isinstance(tests, list) or not all(isinstance(t, str) for t in tests):
            problems.append("`tests` must be a list of strings")
        if not isinstance(data.get("vectors"), (str, type(None))):
            problems.append("`vectors` must be a string or null")

        status = data.get("status")
        if not steps_ok:
            status = {}  # the status keys come from `implemented_by`, so no check is possible
        elif not isinstance(status, dict) or set(status) != {"spec", *implemented_by}:
            problems.append(f"`status` must have the keys {['spec', *implemented_by]}")
            status = {}
        else:
            spec = status["spec"]
            if not isinstance(spec, str) or spec not in cls.SPEC_STATES:
                problems.append(f"`status.spec` must be one of {sorted(cls.SPEC_STATES)}")
            for step, reference in implemented_by.items():
                state = status[step]
                if not isinstance(state, str) or state not in cls.STEP_STATES:
                    problems.append(f"`status.{step}` must be one of {sorted(cls.STEP_STATES)}")
                if (reference == MISSING) != (state == MISSING):
                    problems.append(
                        f"`status.{step}` must be 'missing' exactly when `implemented_by.{step}` is"
                    )

        if problems:
            raise TraceError(f"{where}: bad front matter: " + "; ".join(problems))
        return cls(
            id=section_id,
            title=title,
            kind=kind,
            selectors=tuple(selectors),
            implemented_by=MappingProxyType(dict(implemented_by)),
            external_impl=tuple(data["external_impl"]),
            tests=tuple(data["tests"]),
            vectors=data["vectors"],
            status=MappingProxyType(dict(status)),
        )


FRONT_MATTER_KEYS = tuple(f.name for f in fields(FrontMatter))


@dataclass(frozen=True)
class Section:
    """One section file of the spec."""

    id: str
    title: str
    kind: str
    path: str  # relative to the spec folder, with forward slashes
    front: FrontMatter
    body: str

    @property
    def implemented_by(self) -> Mapping[str, str]:
        return self.front.implemented_by

    @property
    def status(self) -> Mapping[str, str]:
        return self.front.status

    @property
    def tests(self) -> tuple[str, ...]:
        return self.front.tests

    @property
    def vectors(self) -> str | None:
        return self.front.vectors

    @property
    def external_impl(self) -> tuple[Any, ...]:
        return self.front.external_impl


def parse_front_matter(text: str, where: str = "<text>") -> tuple[dict[str, Any], str]:
    """Split a section file into its parsed front matter and its body.

    The front matter is the text between the first two `---` lines. Raise `TraceError` when it is
    absent or is not a mapping.
    """
    match = _FRONT.match(text)
    if match is None:
        raise TraceError(
            f"{where}: the file has no front matter between two '---' lines"
        )
    try:
        data = yaml.safe_load(match.group(1))
    except yaml.YAMLError as exc:
        raise TraceError(f"{where}: the front matter is not valid YAML: {exc}") from exc
    if not isinstance(data, dict):
        raise TraceError(f"{where}: the front matter is not a mapping")
    return data, text[match.end() :]


@dataclass(frozen=True)
class SectionMapRow:
    """One row of the section map in `model-sidecars/README.md`."""

    id: str
    file: str
    title: str


def readme_section_map(repo_root: Path = REPO_ROOT) -> list[SectionMapRow]:
    """Return the rows of the section map in README.md, in reading order."""
    readme = spec_dir(repo_root) / "README.md"
    rows: list[SectionMapRow] = []
    for line in readme.read_text(encoding="utf-8").splitlines():
        match = _MAP_ROW.match(line)
        if match and match["text"] == match["file"]:
            rows.append(SectionMapRow(match["id"], match["file"], match["title"]))
    return rows


def section_files(repo_root: Path = REPO_ROOT) -> list[Path]:
    """Return every section file, sorted by folder and name."""
    base = spec_dir(repo_root)
    return [
        path
        for folder in SECTION_FOLDERS
        for path in sorted((base / folder).rglob("*.md"))
    ]


def load_sections(repo_root: Path = REPO_ROOT) -> list[Section]:
    """Load every section file. The order is the order of the section map in README.md.

    A section that the map does not list comes last, sorted by ID. Raise `TraceError` on a file
    with bad front matter or on a repeated section ID.
    """
    base = spec_dir(repo_root)
    found: dict[str, Section] = {}
    for path in section_files(repo_root):
        relative = path.relative_to(base).as_posix()
        data, body = parse_front_matter(path.read_text(encoding="utf-8"), relative)
        front = FrontMatter.parse(data, relative.split("/")[0], relative)
        section_id = front.id
        if section_id in found:
            raise TraceError(
                f"{relative}: section ID {section_id} is also used by {found[section_id].path}"
            )
        found[section_id] = Section(
            id=section_id,
            title=front.title,
            kind=front.kind,
            path=relative,
            front=front,
            body=body,
        )
    order = [row.id for row in readme_section_map(repo_root)]
    listed = [found[i] for i in order if i in found]
    unlisted = sorted(
        (s for s in found.values() if s.id not in order), key=lambda s: s.id
    )
    return listed + unlisted


# --------------------------------------------------------------------------------------------
# References to code
# --------------------------------------------------------------------------------------------


def split_reference(value: str) -> tuple[str, str] | None:
    """Split `path::Symbol` into its two parts. Return None for the value `missing`.

    Raise `TraceError` when the value has any other form.
    """
    if value == MISSING:
        return None
    path, separator, symbol = value.partition(_SYMBOL_SEPARATOR)
    if not separator or not path or not symbol or _SYMBOL_SEPARATOR in symbol:
        raise TraceError(f"{value!r} is neither 'missing' nor 'path::Symbol'")
    return path, symbol


def _symbol_node(
    tree: ast.Module, symbol: str
) -> ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef | None:
    """Return the node of `Class`, `Class.method` or `function` at the top level of a module."""
    parts = symbol.split(".")
    if not 1 <= len(parts) <= 2:
        return None
    functions = (ast.FunctionDef, ast.AsyncFunctionDef)
    for node in tree.body:
        if len(parts) == 1 and isinstance(node, (*functions, ast.ClassDef)):
            if node.name == parts[0]:
                return node
        elif (
            len(parts) == 2 and isinstance(node, ast.ClassDef) and node.name == parts[0]
        ):
            return next(
                (
                    member
                    for member in node.body
                    if isinstance(member, functions) and member.name == parts[1]
                ),
                None,
            )
    return None


def find_symbol(source: str, symbol: str) -> bool:
    """Return True when a module defines `Class`, `Class.method` or `function` at its top level.

    This reads the source with `ast`. It imports nothing.
    """
    return _symbol_node(ast.parse(source), symbol) is not None


_LINE_BREAK = re.compile(r"\r\n|\r|\n")


def symbol_text(source: str, symbol: str) -> str | None:
    """Return the lines of a symbol, with its decorators, or None when the module lacks it.

    The text has no trailing white space and no line-ending difference, so two revisions of a
    file give equal text for a symbol that did not change. Line numbers that other symbols move
    do not matter.
    """
    node = _symbol_node(ast.parse(source), symbol)
    if node is None:
        return None
    first = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
    lines = _LINE_BREAK.split(source)[first - 1 : node.end_lineno]
    return "\n".join(line.rstrip() for line in lines)


# --------------------------------------------------------------------------------------------
# The inventory and the scan
# --------------------------------------------------------------------------------------------


def load_inventory(repo_root: Path = REPO_ROOT) -> dict[str, Any]:
    """Load `model-sidecars/inventory.yaml`.

    It always has an `examples` and a `no_model` entry.
    """
    data = yaml.safe_load(
        (spec_dir(repo_root) / "inventory.yaml").read_text(encoding="utf-8")
    )
    data = data or {}
    data.setdefault("examples", {})
    data["no_model"] = data.get("no_model") or {}
    return data


@dataclass(frozen=True)
class Sidecar:
    """A sidecar that the scan found, resolved and normalized."""

    key: str
    model_id: str
    source: str
    origin: str  # "example", "package", or "example, package" for a package copy of an example
    path: str  # relative to the repository root, with forward slashes
    schema_version: str
    resolved: dict[str, Any] = field(repr=False)
    normalized: dict[str, Any] = field(repr=False)
    derived: tuple[str, ...]


@dataclass(frozen=True)
class Scan:
    """The result of the scan."""

    sidecars: tuple[Sidecar, ...]
    skipped: tuple[
        str, ...
    ]  # YAML files that are not sidecars, relative to the repository root


def _scan_roots(repo_root: Path, package_root: Path | str | None) -> list[tuple[str, Path, Path]]:
    """Return `(origin, folder to scan, cache dir)` for each root.

    `package_root` is the package sidecar root of the host, relative to `repo_root` or absolute.
    With None, the scan has only the examples.
    """
    examples = spec_dir(Path(repo_root)) / "examples"
    roots = [("example", examples, examples)]
    if package_root is not None:
        package = Path(repo_root) / package_root  # an absolute `package_root` replaces `repo_root`
        roots.append(("package", package / "detectors", package))
    return roots


def _shown(path: Path, repo_root: Path) -> str:
    """Return `path` relative to `repo_root` with forward slashes, else the full path."""
    return (path.relative_to(repo_root) if path.is_relative_to(repo_root) else path).as_posix()


def _same_model(example: Sidecar, package: Path, shown: str, repo_root: Path) -> Sidecar:
    """Return the example as the one model of an example and its package copy."""
    if (repo_root / example.path).read_bytes() != package.read_bytes():
        raise TraceError(
            f"the package sidecar {shown} has the key {example.key} of the example "
            f"{example.path}, but not its bytes"
        )
    return replace(example, origin="example, package")


def _is_sidecar(data: Any, path: Path) -> bool:
    return (
        isinstance(data, dict)
        and "schema_version" in data
        and data.get("model_id") == path.stem
    )


def _resolve(path: Path, cache_dir: Path, shown: str, resolve: Resolver) -> dict[str, Any]:
    try:
        return resolve(path, cache_dir)
    except Exception as exc:  # the resolver raises its own error types
        raise TraceError(
            f"{shown}: cannot resolve the sidecar: {type(exc).__name__}: {exc}"
        ) from exc


def _sort_key(sidecar: Sidecar) -> tuple[str, str]:
    return (sidecar.source, sidecar.model_id)


def scan_sidecars(
    repo_root: Path = REPO_ROOT, *, resolve: Resolver, package_root: Path | str | None = None
) -> Scan:
    """Find, resolve and normalize every sidecar of the scan roots. See the module docstring.

    `resolve` is the sidecar resolver of the host. `package_root` is the package sidecar root of
    the host (see `_scan_roots`).
    """
    repo_root = Path(repo_root)
    inventory = load_inventory(repo_root)
    examples_root = spec_dir(repo_root) / "examples"
    sidecars: list[Sidecar] = []
    skipped: list[str] = []
    for origin, folder, cache_dir in _scan_roots(repo_root, package_root):
        for path in sorted(folder.rglob("*.yaml")):
            shown = _shown(path, repo_root)
            try:
                raw = yaml.safe_load(path.read_text(encoding="utf-8"))
            except yaml.YAMLError as exc:
                raise TraceError(f"{shown}: not valid YAML: {exc}") from exc
            if not _is_sidecar(raw, path):
                skipped.append(shown)
                continue
            resolved = _resolve(path, cache_dir, shown, resolve)
            source = _source_of(resolved, path, examples_root, inventory, shown)
            copied = [
                index
                for index, sidecar in enumerate(sidecars)
                if origin == "package"
                and sidecar.origin == "example"
                and sidecar.key == f"{resolved['model_id']}@{source}"
            ]
            if copied:
                sidecars[copied[0]] = _same_model(sidecars[copied[0]], path, shown, repo_root)
                continue
            normalized = sidecar_normalize.normalize(resolved)
            sidecars.append(
                Sidecar(
                    key=f"{resolved['model_id']}@{source}",
                    model_id=str(resolved["model_id"]),
                    source=source,
                    origin=origin,
                    path=shown,
                    schema_version=str(resolved["schema_version"]),
                    resolved=resolved,
                    normalized=normalized,
                    derived=sidecar_normalize.derived_by(resolved),
                )
            )
    seen: dict[str, str] = {}
    for sidecar in sidecars:
        if sidecar.key in seen:
            raise TraceError(
                f"the key {sidecar.key} is used by {seen[sidecar.key]} and {sidecar.path}"
            )
        seen[sidecar.key] = sidecar.path
    return Scan(tuple(sorted(sidecars, key=_sort_key)), tuple(skipped))


def _source_of(
    resolved: Mapping[str, Any],
    path: Path,
    examples_root: Path,
    inventory: Mapping[str, Any],
    shown: str,
) -> str:
    declared = resolved.get("source")
    if isinstance(declared, Mapping) and declared.get("name"):
        return str(declared["name"])
    entry = None
    if path.is_relative_to(examples_root):
        entry = inventory["examples"].get(path.relative_to(examples_root).as_posix())
    if not isinstance(entry, Mapping) or not entry.get("source"):
        raise TraceError(
            f"{shown}: the sidecar has no `source.name` and inventory.yaml has no source for it"
        )
    return str(entry["source"])


def applicable_models(
    sections: Iterable[Section], sidecars: Iterable[Sidecar]
) -> dict[str, list[Sidecar]]:
    """Return, for each section ID, the sidecars that the section applies to."""
    sidecars = list(sidecars)
    return {
        section.id: [
            sidecar
            for sidecar in sidecars
            if sidecar_normalize.applies(
                section.kind, section.front.selectors, sidecar.normalized
            )
        ]
        for section in sections
    }


# --------------------------------------------------------------------------------------------
# TRACEABILITY.md
# --------------------------------------------------------------------------------------------

_DERIVED_NOTES = {
    ("pre.resize.none", "resize"): "derived",
}


def _escape(text: Any) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def _code(text: Any) -> str:
    return f"`{text}`"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = [
        "| " + " | ".join(header) + " |",
        "|" + "|".join("---" for _ in header) + "|",
    ]
    lines.extend("| " + " | ".join(row) + " |" for row in rows)
    return lines


def _normalization_label(sidecar: Sidecar) -> str:
    value = sidecar.normalized["input"]["normalization"]
    return str(value.get("mode", "custom")) if isinstance(value, dict) else str(value)


def _selection_label(sidecar: Sidecar) -> str:
    return str(sidecar.normalized["object"]["decode"]["selection"])


def _bottom_up_label(sidecar: Sidecar) -> str:
    kinds = [
        label
        for label, selector in (
            ("packed", "outputs[].packed_keypoints"),
            ("instance_keypoints", "outputs[].semantic=instance_keypoints"),
        )
        if sidecar_normalize.matches(selector, sidecar.normalized)
    ]
    return f"x ({', '.join(kinds)})" if kinds else "x"


def _cell(section: Section, sidecar: Sidecar) -> str:
    if section.id == "pre.normalize":
        return _normalization_label(sidecar)
    if section.id == "post.keypoint.bottom_up":
        return _bottom_up_label(sidecar)
    if section.id.startswith("post.object.selection."):
        return _selection_label(sidecar)
    for (section_id, rule), note in _DERIVED_NOTES.items():
        if section.id == section_id and rule in sidecar.derived:
            return f"x ({note})"
    return "x"


def _section_link(section: Section) -> str:
    return f"[{_code(section.id)}]({section.path})"


def _matrix_lines(
    sections: list[Section],
    sidecars: list[Sidecar],
    applicable: dict[str, list[Sidecar]],
) -> list[str]:
    header = ["Section", *(f"{s.model_id}<br>@{s.source}" for s in sidecars)]
    rows = []
    for section in sections:
        hit = {s.key for s in applicable[section.id]}
        rows.append(
            [
                _section_link(section),
                *(_cell(section, s) if s.key in hit else "" for s in sidecars),
            ]
        )
    return _table(header, rows)


def _model_lines(sidecars: list[Sidecar]) -> list[str]:
    rows = [
        [
            _code(s.key),
            s.origin,
            _code(s.path),
            _code(s.schema_version),
            ", ".join(_code(r) for r in s.resolved.get("role", [])),
        ]
        for s in sidecars
    ]
    return _table(["Key", "Root", "File", "`schema_version`", "`role`"], rows)


def _step_lines(section: Section) -> str:
    status = section.status
    lines = []
    for step, reference in section.implemented_by.items():
        state = status.get(step, "?")
        target = _code(reference) if reference != MISSING else ""
        lines.append(f"`{step}` {state}" + (f": {target}" if target else ""))
    return "<br>".join(lines)


RULE_LINE = re.compile(r"^- \[[ xX]\] `(V-[a-z][a-z0-9_.]*[a-z0-9]-\d+)`", re.MULTILINE)
DRAFT_BANNER = "> This section is a draft."


def section_rules(section: Section) -> list[str]:
    """Return the `V-` rule IDs that the section defines, in text order."""
    return RULE_LINE.findall(section.body)


@dataclass(frozen=True)
class VectorCounts:
    """The cases of the vector file of a section."""

    cases: int
    verified: int  # the file or the case lists `verified_against`
    rules: frozenset[str]  # the rule IDs that a `failed` or an `error` case names
    numeric: int = 0  # the cases whose `expect` has no `error` and no `failed` key
    numeric_verified: int = 0


def vector_counts(section: Section, repo_root: Path = REPO_ROOT) -> VectorCounts:
    """Count the cases of the vector file of a section. A section with no file has no cases."""
    path = spec_dir(repo_root) / section.vectors if section.vectors else None
    if path is None or not path.is_file():
        return VectorCounts(0, 0, frozenset())
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    cases = [case for case in data.get("cases") or [] if isinstance(case, Mapping)]
    every = bool(data.get("verified_against"))
    rules: set[str] = set()
    numeric = []
    for case in cases:
        expect = case.get("expect")
        if isinstance(expect, Mapping):
            rules.update(str(rule) for rule in expect.get("failed") or [])
            rules.add(str(expect.get("error", "")))
        if not (isinstance(expect, Mapping) and ("error" in expect or "failed" in expect)):
            numeric.append(case)
    return VectorCounts(
        cases=len(cases),
        verified=sum(1 for case in cases if every or case.get("verified_against")),
        rules=frozenset(rule for rule in rules if rule.startswith("V-")),
        numeric=len(numeric),
        numeric_verified=sum(1 for case in numeric if every or case.get("verified_against")),
    )


def reference_module(section: Section, repo_root: Path = REPO_ROOT) -> str | None:
    """Return the path of the reference module of a section, relative to the spec folder."""
    relative = f"reference/{section.id.replace('.', '_')}.py"
    return relative if (spec_dir(repo_root) / relative).is_file() else None


ALGORITHM_STEPS = {"forward", "inverse", "decode"}
ALGORITHM_SECTIONS = {"common.batch_conversion"}  # an algorithm with no step key of its own


def gate_items(
    section: Section,
    counts: VectorCounts,
    kinds: Counter[str],
    no_model: str | None,
) -> list[str]:
    """Return the open items of the graduation gate of a section. No item means `pass`.

    `example`: no `kind: export` example uses the section, and `no_model` gives no reason.
    `vectors`: a numeric case is not verified, or the section has an algorithm and no numeric case.
    An `error` case and a `failed` case do not count. `rules`: a `V-` rule of the section has no case.
    """
    items = []
    if not kinds["export"] and not no_model:
        items.append("example")
    # shortcut: a `forward`, `inverse` or `decode` step marks an algorithm, so `pre.resize.none` counts as one;
    # give a section its own flag if that matters.
    algorithm = bool(ALGORITHM_STEPS & set(section.implemented_by)) or section.id in ALGORITHM_SECTIONS
    if counts.numeric_verified < counts.numeric or (algorithm and counts.numeric == 0):
        items.append("vectors")
    if set(section_rules(section)) - counts.rules:
        items.append("rules")
    return items


def _example_kinds(
    models: Iterable[Sidecar], inventory: Mapping[str, Any]
) -> Counter[str]:
    prefix = "model-sidecars/examples/"
    entries = [
        inventory["examples"].get(s.path.removeprefix(prefix)) or {}
        for s in models
        if s.path.startswith(prefix)
    ]
    return Counter(str(entry.get("kind", "unknown")) for entry in entries)


def _status_lines(
    sections: list[Section],
    applicable: dict[str, list[Sidecar]],
    repo_root: Path,
) -> list[str]:
    inventory = load_inventory(repo_root)
    rows = []
    for section in sections:
        counts = vector_counts(section, repo_root)
        kinds = _example_kinds(applicable[section.id], inventory)
        no_model = inventory["no_model"].get(section.id)
        rules = section_rules(section)
        reference = reference_module(section, repo_root)
        gate = gate_items(section, counts, kinds, no_model)
        rows.append(
            [
                _section_link(section),
                _escape(section.status.get("spec", "?")),
                _step_lines(section),
                "<br>".join(_code(t) for t in section.tests) or "none",
                (
                    f"[{_code(section.vectors)}]({section.vectors})<br>"
                    f"{counts.cases} cases, {counts.verified} verified"
                    if section.vectors
                    else "none"
                ),
                ", ".join(f"{n} {kind}" for kind, n in sorted(kinds.items())) or "none",
                f"{len(set(rules) & counts.rules)} of {len(rules)}",
                f"[{_code(reference)}]({reference})" if reference else "none",
                _escape(no_model) if no_model else "",
                f"open: {', '.join(gate)}" if gate else "pass",
            ]
        )
    return _table(
        [
            "Section",
            "Spec",
            "Steps",
            "Tests",
            "Vectors",
            "Examples",
            "Rules with a case",
            "Reference",
            "No model",
            "Gate",
        ],
        rows,
    )


def _external_lines(sections: list[Section]) -> list[str]:
    rows = []
    for section in sections:
        for entry in section.external_impl:
            if isinstance(entry, Mapping):
                rows.extend(
                    [_section_link(section), _escape(repo), _code(ref)]
                    for repo, ref in entry.items()
                )
            else:
                rows.append([_section_link(section), "", _code(entry)])
    if not rows:
        return [
            "No section lists an external implementation. A section lists one in the "
            "`external_impl` key of its front matter."
        ]
    return _table(["Section", "Repository", "Implementation"], rows)


def missing_entries(sections: Iterable[Section]) -> list[tuple[Section, str]]:
    """Return each `(section, step)` whose `implemented_by` value is `missing`."""
    return [
        (section, step)
        for section in sections
        for step, reference in section.implemented_by.items()
        if reference == MISSING
    ]


def _backlog_lines(
    sections: list[Section], applicable: dict[str, list[Sidecar]], total: int
) -> list[str]:
    entries = missing_entries(sections)
    rows = [
        [
            _section_link(section),
            _code(step),
            f"{len(applicable[section.id])} of {total}",
        ]
        for section, step in entries
    ]
    return [
        f"{len(entries)} entries are `missing`.",
        "",
        *_table(["Section", "Step", "Models"], rows),
    ]


def render_traceability(
    repo_root: Path = REPO_ROOT, *, resolve: Resolver, package_root: Path | str | None = None
) -> str:
    """Return the text of `TRACEABILITY.md`. The text depends only on the files that the scan reads.

    `resolve` and `package_root` are those of `scan_sidecars`.
    """
    sections = load_sections(repo_root)
    scan = scan_sidecars(repo_root, resolve=resolve, package_root=package_root)
    sidecars = list(scan.sidecars)
    applicable = applicable_models(sections, sidecars)
    out: list[str] = [
        "# Sidecar traceability",
        "",
        f"> {NOTE}",
        "",
        "This file links each section of the spec to the sidecars that the section applies to. "
        "It also links each section to the code, tests and vectors that check it.",
        "",
        "## Models and sections",
        "",
        "Each column is a sidecar. `x` means that the section applies to the sidecar. A section "
        "applies when one of its `selectors` matches the normalized sidecar. A section of kind "
        "`format` or `common` with no `selectors` applies to every sidecar.",
        "",
        "The `pre.normalize` row shows the normalization mode. The selection rows show the "
        "selection. In the `pre.resize.none` row, `derived` means that the "
        "sidecar does not give the value. The tool uses the default of the section.",
        "",
        "The `post.keypoint.bottom_up` row shows `packed` when an output packs the keypoints into the "
        "detection rows. It shows `instance_keypoints` when an output has the semantic `instance_keypoints`.",
        "",
        *_matrix_lines(sections, sidecars, applicable),
        "",
        "### Models",
        "",
        *_model_lines(sidecars),
        "",
        "## Implementation status",
        "",
        "The Steps column gives the status of each step and the function that implements it. "
        "A step is `implemented`, `partial` or `missing`.",
        "",
        "The Vectors column counts the cases of the vector file and the verified cases. A case is "
        "verified when the file or the case lists `verified_against`. The Examples column counts "
        "the reference examples that the section applies to, by their `kind` in `inventory.yaml`. "
        "The Rules with a case column counts the `V-` rules of the section that a `failed` case or "
        "an `error` case in the vector file of the section names. The Reference column links the "
        "reference module of the section. "
        "The No model column gives the reason of the user when no model uses the section "
        "(`no_model` in `inventory.yaml`).",
        "",
        "The Gate column is the coverage backlog. It shows the graduation conditions of a `draft` "
        "section that the section status rules of the [spec README](README.md) give. The column "
        "does not show the accepted decision entry or a named test in place of vectors. `pass` "
        "means that each other condition is true. Else the column lists the open items: `example` "
        "(no `kind: export` example and no reason in No model), `vectors` (a numeric case that is "
        "not verified, or an algorithm step with no numeric case; an `error` case and a `failed` "
        "case do not count) and `rules` (a `V-` rule with no case).",
        "",
        *_status_lines(sections, applicable, repo_root),
        "",
        "## External implementations",
        "",
        *_external_lines(sections),
        "",
        "## Backlog",
        "",
        "These steps have no implementation in skellytracker. The last column counts the sidecars "
        "that the section applies to.",
        "",
        *_backlog_lines(sections, applicable, len(sidecars)),
        "",
    ]
    return "\n".join(out)


def write_traceability(
    repo_root: Path = REPO_ROOT, *, resolve: Resolver, package_root: Path | str | None = None
) -> Path:
    """Write `TRACEABILITY.md` with LF line endings and return its path."""
    path = spec_dir(repo_root) / "TRACEABILITY.md"
    text = render_traceability(repo_root, resolve=resolve, package_root=package_root)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
    return path


def traceability_is_current(
    repo_root: Path = REPO_ROOT, *, resolve: Resolver, package_root: Path | str | None = None
) -> bool:
    """Return True when `TRACEABILITY.md` equals a fresh generation (line endings aside)."""
    path = spec_dir(repo_root) / "TRACEABILITY.md"
    if not path.is_file():
        return False
    current = path.read_bytes().decode("utf-8").replace("\r\n", "\n")
    return current == render_traceability(repo_root, resolve=resolve, package_root=package_root)


# --------------------------------------------------------------------------------------------
# impact
# --------------------------------------------------------------------------------------------


def _git(repo_root: Path, *arguments: str) -> bytes:
    """Run a read-only git command and return its standard output."""
    git = shutil.which("git")
    if git is None:
        raise TraceError("git is not on the PATH")
    result = subprocess.run(  # noqa: S603
        [git, "-C", str(repo_root), *arguments], capture_output=True, check=False
    )
    if result.returncode != 0:
        raise TraceError(
            f"git {arguments[0]} failed: {result.stderr.decode('utf-8', 'replace').strip()}"
        )
    return result.stdout


@dataclass(frozen=True)
class DiffEntry:
    """One file of a git diff. A blob ID of None means that the side has no committed blob."""

    path: str  # relative to the repository root, with forward slashes
    status: str  # A (added), M (modified), D (deleted) or T (type changed)
    old_blob: str | None
    new_blob: (
        str | None
    )  # None for a deleted file, or for a file read from the working tree


def _blob_id(text: str) -> str | None:
    return None if set(text) == {"0"} else text


def diff_entries(git_range: str, repo_root: Path = REPO_ROOT) -> list[DiffEntry]:
    """Return the files that `git diff --raw GIT_RANGE` lists, sorted by path.

    GIT_RANGE is anything that `git diff` accepts: `main..HEAD`, `A...B`, or one revision such as
    `HEAD`, which compares that revision with the working tree. `git diff` does not list a file
    that git does not track yet.
    """
    if not git_range or git_range.startswith("-"):
        raise TraceError(f"bad git range {git_range!r}")
    output = _git(
        repo_root, "diff", "--raw", "--no-abbrev", "--no-renames", "-z", git_range, "--"
    ).decode("utf-8")
    fields = output.split("\0")
    entries = []
    for header, path in zip(fields[0::2], fields[1::2], strict=False):
        parts = header.removeprefix(":").split()
        if not header.startswith(":") or len(parts) != 5:
            raise TraceError(f"unexpected line in the output of git diff: {header!r}")
        entries.append(
            DiffEntry(path, parts[4][0], _blob_id(parts[2]), _blob_id(parts[3]))
        )
    return sorted(entries, key=lambda entry: entry.path)


def changed_files(git_range: str, repo_root: Path = REPO_ROOT) -> list[str]:
    """Return the files that `git diff GIT_RANGE` lists, with forward slashes."""
    return sorted({entry.path for entry in diff_entries(git_range, repo_root)})


def _source_text(data: bytes) -> str:
    return data.decode("utf-8-sig", errors="replace")


def _changed_symbols(
    entry: DiffEntry, symbols: Iterable[str], repo_root: Path
) -> frozenset[str] | None:
    """Return the symbols whose text differs between the two sides of a diff entry.

    Return None when the whole file counts as changed: the file is new or deleted, its type
    changed, or a side is not a Python module that `ast` can read.
    """
    if entry.status != "M" or entry.old_blob is None:
        return None
    try:
        old = _source_text(_git(repo_root, "cat-file", "blob", entry.old_blob))
        if entry.new_blob is not None:
            new = _source_text(_git(repo_root, "cat-file", "blob", entry.new_blob))
        else:  # the right side of the diff is the working tree
            new = _source_text((Path(repo_root) / entry.path).read_bytes())
        return frozenset(
            symbol
            for symbol in symbols
            if symbol_text(old, symbol) != symbol_text(new, symbol)
        )
    except (OSError, SyntaxError, ValueError, TraceError):
        return None


def changed_code(
    entries: Iterable[DiffEntry],
    sections: Iterable[Section],
    repo_root: Path = REPO_ROOT,
) -> dict[str, frozenset[str] | None]:
    """Return, for each changed file that a section names, the named symbols that changed.

    `implemented_by` names `path::Symbol`. A symbol changed when its text, with its decorators,
    differs between the two sides of the diff, or when a side lacks it. The value is None when
    the whole file counts as changed (see `_changed_symbols`). The value is an empty set when
    the file changed but none of the symbols that sections name did. A file that no section
    names is not in the result.
    """
    named: dict[str, set[str]] = {}
    for section in sections:
        for reference in section.implemented_by.values():
            parts = split_reference(reference)
            if parts is not None:
                named.setdefault(parts[0], set()).add(parts[1])
    return {
        entry.path: _changed_symbols(entry, named[entry.path], repo_root)
        for entry in entries
        if entry.path in named
    }


@dataclass(frozen=True)
class AffectedSection:
    """A section that a change reaches, and everything that the section reaches."""

    section: Section
    reasons: tuple[str, ...]
    models: tuple[str, ...]
    exporters: tuple[str, ...]
    functions: tuple[str, ...]
    tests: tuple[str, ...]
    vectors: tuple[str, ...]


def _exporters_of(
    sidecars: Iterable[Sidecar], inventory: Mapping[str, Any]
) -> list[str]:
    prefix = "model-sidecars/examples/"
    found = set()
    for sidecar in sidecars:
        if not sidecar.path.startswith(prefix):
            continue
        entry = inventory["examples"].get(sidecar.path.removeprefix(prefix))
        if entry:
            found.add(f"{entry['exporter']}: {entry['exporter_path']}")
    return sorted(found)


def affected_sections(
    changed: Iterable[str],
    repo_root: Path = REPO_ROOT,
    code: Mapping[str, frozenset[str] | None] | None = None,
    *,
    resolve: Resolver,
    package_root: Path | str | None = None,
) -> list[AffectedSection]:
    """Return the sections that the changed files reach, in section-map order.

    `resolve` and `package_root` are those of `scan_sidecars`.

    A section is reached when its own file changed, when its vector file changed, or when a
    function that it names in `implemented_by` changed. `code` says which functions changed in
    each changed Python file (see `changed_code`). A changed file that `code` does not list, or
    lists as None, counts as changed in whole: it reaches every section that names a function in
    it.

    A section that its own file or its vector file reaches lists all its functions: they
    implement the text that changed. A section that only a function reaches lists the functions
    that changed.
    """
    changed = set(changed)
    code = code or {}
    sections = load_sections(repo_root)
    sidecars = list(scan_sidecars(repo_root, resolve=resolve, package_root=package_root).sidecars)
    applicable = applicable_models(sections, sidecars)
    inventory = load_inventory(repo_root)
    base = "/".join(SPEC_DIR_PARTS)
    result = []
    for section in sections:
        reasons = []
        if f"{base}/{section.path}" in changed:
            reasons.append(f"section file changed: {base}/{section.path}")
        if section.vectors and f"{base}/{section.vectors}" in changed:
            reasons.append(f"vector file changed: {base}/{section.vectors}")
        text_changed = bool(reasons)
        functions, changed_functions = [], []
        for reference in section.implemented_by.values():
            parts = split_reference(reference)
            if parts is None:
                continue
            functions.append(reference)
            path, symbol = parts
            if path not in changed:
                continue
            symbols = code.get(path)
            if symbols is None:
                reasons.append(f"implementing file changed: {path}")
            elif symbol in symbols:
                reasons.append(f"implementing function changed: {reference}")
            else:
                continue
            changed_functions.append(reference)
        if not reasons:
            continue
        models = applicable[section.id]
        result.append(
            AffectedSection(
                section=section,
                reasons=tuple(dict.fromkeys(reasons)),
                models=tuple(s.key for s in models),
                exporters=tuple(_exporters_of(models, inventory)),
                functions=tuple(
                    dict.fromkeys(functions if text_changed else changed_functions)
                ),
                tests=tuple(section.tests),
                vectors=(f"{base}/{section.vectors}",) if section.vectors else (),
            )
        )
    return result


def impact(
    git_range: str,
    repo_root: Path = REPO_ROOT,
    *,
    resolve: Resolver,
    package_root: Path | str | None = None,
) -> tuple[list[str], list[AffectedSection]]:
    """Return the changed files of a git range and the sections that the change reaches."""
    entries = diff_entries(git_range, repo_root)
    changed = sorted({entry.path for entry in entries})
    code = changed_code(entries, load_sections(repo_root), repo_root)
    return changed, affected_sections(
        changed, repo_root, code, resolve=resolve, package_root=package_root
    )


def format_impact(
    git_range: str, changed: list[str], affected: list[AffectedSection]
) -> str:
    """Return the text that the `impact` command prints."""
    lines = [f"Range: {git_range}", f"Changed files: {len(changed)}"]
    if not affected:
        lines.append("No section is affected.")
        return "\n".join(lines) + "\n"
    lines.append(f"Affected sections: {len(affected)}")
    for item in affected:
        lines.extend(["", item.section.id])
        lines.extend(f"  reason: {reason}" for reason in item.reasons)
        for label, values in (
            ("models", item.models),
            ("exporters", item.exporters),
            ("functions", item.functions),
            ("tests", item.tests),
            ("vectors", item.vectors),
        ):
            lines.append(f"  {label}: " + (", ".join(values) if values else "none"))
    lines.extend(["", "Summary"])
    for label, getter in (
        ("sections", lambda a: (a.section.id,)),
        ("models", lambda a: a.models),
        ("exporters", lambda a: a.exporters),
        ("functions", lambda a: a.functions),
        ("tests", lambda a: a.tests),
        ("vectors", lambda a: a.vectors),
    ):
        values = sorted({value for item in affected for value in getter(item)})
        lines.append(f"  {label} ({len(values)}):")
        lines.extend(f"    {value}" for value in values)
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# examples
# --------------------------------------------------------------------------------------------

_SHOWN = 48


def _short_text(text: str) -> str:
    return text if len(text) <= _SHOWN else text[: _SHOWN - 3] + "..."


def _short(value: Any) -> str:
    return _short_text(repr(value))


def _is_container(value: Any) -> bool:
    return isinstance(value, (dict, list))


def _is_flat(items: list[Any]) -> bool:
    """Return True for a list of scalars, or a list of lists of scalars."""
    return not any(
        isinstance(item, dict)
        or (isinstance(item, list) and any(_is_container(sub) for sub in item))
        for item in items
    )


def _by_name(items: list[Any]) -> dict[str, Any] | None:
    """Return the mappings of a list by their `name`, or None when they cannot be told apart."""
    names = [item.get("name") if isinstance(item, dict) else None for item in items]
    if not names or not all(isinstance(name, str) for name in names):
        return None
    if len(set(names)) != len(names):
        return None
    return dict(zip(names, items, strict=True))


def _differ_by_name(
    example: list[Any], exporter: list[Any], path: str
) -> list[str] | None:
    """Compare two lists of named mappings by name when their names differ; else return None.

    This keeps one skeleton that exists on one side only from moving every later item.
    """
    ours, theirs = _by_name(example), _by_name(exporter)
    if ours is None or theirs is None or list(ours) == list(theirs):
        return None
    lines = []
    for name in sorted(ours.keys() | theirs.keys()):
        child = f"{path}[{name}]"
        if name not in theirs:
            lines.append(f"{child}: only in the example")
        elif name not in ours:
            lines.append(f"{child}: only in the exporter copy")
        else:
            lines.extend(diff_yaml(ours[name], theirs[name], child))
    if ours.keys() == theirs.keys():
        lines.append(f"{path or '<top level>'}: the same names in a different order")
    return lines


def _unmatched(items: list[str], others: list[str]) -> list[str]:
    """Return the items that `others` does not match one for one, in their order."""
    remaining = Counter(others)
    result = []
    for item in items:
        if remaining[item] > 0:
            remaining[item] -= 1
        else:
            result.append(item)
    return result


def _diff_flat_lists(example: list[Any], exporter: list[Any], where: str) -> list[str]:
    """Compare two lists of scalars, or of lists of scalars, as sets of items.

    A short pair of lists is shown as it is. For a longer pair, the line counts the items that
    only one side has and shows the first three of them. The same items in a different order
    are a difference too: the order of `point_names` is the order of the model output.
    """
    ours, theirs = [repr(item) for item in example], [repr(item) for item in exporter]
    if ours == theirs:  # `repr` tells apart 1, 1.0 and True
        return []
    if len(repr(example)) <= _SHOWN and len(repr(exporter)) <= _SHOWN:
        return [
            f"{where}: {repr(example)} in the example, {repr(exporter)} in the exporter copy"
        ]
    only = {
        "the example": _unmatched(ours, theirs),
        "the exporter copy": _unmatched(theirs, ours),
    }
    if not any(only.values()):
        return [f"{where}: the same {len(ours)} items in a different order"]
    parts = [
        f"{len(items)} only in {side}: "
        + ", ".join(_short_text(item) for item in items[:3])
        + (", ..." if len(items) > 3 else "")
        for side, items in only.items()
        if items
    ]
    return [f"{where}: " + "; ".join(parts)]


def diff_yaml(example: Any, exporter: Any, path: str = "") -> list[str]:
    """Return one line for each difference between two parsed YAML values.

    Each line starts with the dotted path of the key. A list item is `[i]`, or `[name]` when
    the two lists hold mappings with different `name` values. `example` is the value in the
    spec's example. `exporter` is the value in the exporter's copy. For a long list of scalars,
    or of lists of scalars, the line counts the items that only one side has.
    """
    where = path or "<top level>"
    if isinstance(example, dict) and isinstance(exporter, dict):
        lines: list[str] = []
        for key in example.keys() | exporter.keys():
            child = f"{path}.{key}" if path else str(key)
            if key not in exporter:
                lines.append(f"{child}: only in the example")
            elif key not in example:
                lines.append(f"{child}: only in the exporter copy")
            else:
                lines.extend(diff_yaml(example[key], exporter[key], child))
        return sorted(lines)
    if isinstance(example, list) and isinstance(exporter, list):
        by_name = _differ_by_name(example, exporter, path)
        if by_name is not None:
            return by_name
        if _is_flat(example) and _is_flat(exporter):
            return _diff_flat_lists(example, exporter, where)
        lines = []
        for index, (left, right) in enumerate(zip(example, exporter, strict=False)):
            lines.extend(diff_yaml(left, right, f"{path}[{index}]"))
        common = min(len(example), len(exporter))
        if len(example) > common:
            lines.append(
                f"{path}[{common}:]: extra items in the example: {len(example) - common}"
            )
        if len(exporter) > common:
            lines.append(
                f"{path}[{common}:]: extra items in the exporter copy: {len(exporter) - common}"
            )
        return lines
    # A scalar, or a list of scalars. `repr` tells apart 1, 1.0 and True.
    if repr(example) == repr(exporter):
        return []
    return [
        f"{where}: {_short(example)} in the example, {_short(exporter)} in the exporter copy"
    ]


@dataclass(frozen=True)
class ExampleReport:
    """The comparison of one example with the exporter's copy."""

    example: str  # key in inventory.yaml
    exporter_file: str
    status: str  # "same", "different" or "unavailable"
    lines: tuple[str, ...]
    notes: tuple[str, ...] = ()  # how the comparison was made; not differences


def _problem(exc: Exception) -> str:
    """Return the error of the resolver in one line."""
    return f"{type(exc).__name__}: {exc}"


def _resolved_or_plain(path: Path, resolve: Resolver) -> tuple[Any, str | None]:
    """Resolve each `$ref` of an exporter's copy; else read it as it is.

    Return the data and, when the copy did not resolve, the reason. Raise `yaml.YAMLError` when
    the copy is not YAML. The root of the copy is the parent of its nearest `detectors` folder,
    else its own folder.
    """
    try:
        return resolve(path, sidecar_refs.default_root(path)), None
    except Exception as exc:  # the resolver raises its own error types
        reason = _problem(exc)
    return yaml.safe_load(path.read_text(encoding="utf-8")), reason


def compare_examples(
    repo_root: Path, exporters_root: Path, *, resolve: Resolver
) -> list[ExampleReport]:
    """Compare each example of the inventory with the exporter's copy.

    Both sides are resolved first with `resolve`, the sidecar resolver of the host. So a fragment
    that the example refers to with `$ref` equals the same values written in the exporter's copy.
    """
    repo_root, exporters_root = Path(repo_root), Path(exporters_root)
    examples_root = spec_dir(repo_root) / "examples"
    reports = []
    for relative, entry in sorted(load_inventory(repo_root)["examples"].items()):
        theirs = exporters_root / entry["exporter"] / entry["exporter_path"]
        shown = f"{entry['exporter']}/{entry['exporter_path']}"
        if not theirs.is_file():
            reports.append(
                ExampleReport(
                    relative, shown, "unavailable", ("the exporter copy is missing",)
                )
            )
            continue
        try:
            ours_data = resolve(examples_root / relative, examples_root)
        except Exception as exc:  # the resolver raises its own error types
            reports.append(
                ExampleReport(
                    relative,
                    shown,
                    "unavailable",
                    (f"the example does not resolve: {_problem(exc)}",),
                )
            )
            continue
        try:
            theirs_data, reason = _resolved_or_plain(theirs, resolve)
        except yaml.YAMLError as exc:
            reports.append(
                ExampleReport(
                    relative, shown, "unavailable", (f"not valid YAML: {exc}",)
                )
            )
            continue
        notes = (
            (f"the exporter copy was compared as written, not resolved: {reason}",)
            if reason
            else ()
        )
        lines = diff_yaml(ours_data, theirs_data)
        reports.append(
            ExampleReport(
                relative,
                shown,
                "different" if lines else "same",
                tuple(lines),
                notes,
            )
        )
    return reports


def format_examples(reports: list[ExampleReport]) -> str:
    """Return the text that the `examples` command prints."""
    lines = []
    for report in reports:
        lines.append(f"{report.example}: {report.status}")
        lines.append(f"  exporter copy: {report.exporter_file}")
        lines.extend(f"  note: {note}" for note in report.notes)
        lines.extend(f"  {line}" for line in report.lines)
    counts = {
        s: sum(r.status == s for r in reports)
        for s in ("same", "different", "unavailable")
    }
    lines.append("")
    lines.append(
        f"{len(reports)} examples: {counts['same']} same, {counts['different']} different, "
        f"{counts['unavailable']} unavailable"
    )
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------------------------


def main(
    argv: list[str] | None = None,
    *,
    resolve: Resolver | None = None,
    package_root: Path | str | None = None,
    prog: str = "sidecar_trace.py",
) -> int:
    """Run one command. Each command needs `resolve`, the sidecar resolver of the host.

    This module imports no host package, so it has no resolver of its own. The entry point of the
    host passes `resolve`, `package_root` (see `_scan_roots`) and its own `prog`. Without
    `resolve`, each command stops with status 2.
    """
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Trace the sections of the sidecar spec to models, code, tests and vectors.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    matrix = commands.add_parser("matrix", help="write model-sidecars/TRACEABILITY.md")
    matrix.add_argument(
        "--check",
        action="store_true",
        help="write nothing; exit 1 when the file is not current",
    )
    impact_command = commands.add_parser("impact", help="list what a git range reaches")
    impact_command.add_argument("git_range", metavar="GIT_RANGE")
    examples = commands.add_parser(
        "examples", help="compare the examples with the exporter copies"
    )
    examples.add_argument("--exporters-root", type=Path, required=True, metavar="DIR")
    args = parser.parse_args(argv)
    if resolve is None:
        print(
            f"error: {args.command} needs the sidecar resolver of a host; "
            "run it through the trace entry point of the host repository",
            file=sys.stderr,
        )
        return 2
    host = {"resolve": resolve, "package_root": package_root}

    try:
        if args.command == "matrix":
            if args.check:
                if traceability_is_current(**host):
                    print("TRACEABILITY.md is current")
                    return 0
                print(
                    f"TRACEABILITY.md is not current; run: python tools/{prog} matrix",
                    file=sys.stderr,
                )
                return 1
            print(f"wrote {write_traceability(**host).relative_to(REPO_ROOT).as_posix()}")
            return 0
        if args.command == "impact":
            changed, affected = impact(args.git_range, **host)
            print(format_impact(args.git_range, changed, affected), end="")
            return 0
        if not args.exporters_root.is_dir():
            print(f"not a folder: {args.exporters_root}", file=sys.stderr)
            return 2
        print(format_examples(compare_examples(REPO_ROOT, args.exporters_root, resolve=resolve)), end="")
        return 0
    except TraceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
