"""The section files of the sidecar spec: their front matter, their order, their rules and the inventory.

`FrontMatter` gives the schema of the front matter. The module docstring of `sidecar_trace.py` gives
its use.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping
from dataclasses import dataclass, fields
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import MappingProxyType, ModuleType
from typing import Any, ClassVar

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_DIR_PARTS = ("model-sidecars",)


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


def normalized_heading(text: str) -> str:
    """Return a heading as the citations compare it: lowercase and without backticks."""
    return text.replace("`", "").strip().lower()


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


RULE_LINE = re.compile(r"^- \[[ xX]\] `(V-[a-z][a-z0-9_.]*[a-z0-9]-\d+)`", re.MULTILINE)
DRAFT_BANNER = "> This section is a draft."


def section_rules(section: Section) -> list[str]:
    """Return the `V-` rule IDs that the section defines, in text order."""
    return RULE_LINE.findall(section.body)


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
