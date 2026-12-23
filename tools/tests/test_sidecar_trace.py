"""The trace tool (`tools/sidecar_trace.py` and its modules), on small repositories made for each test."""

from __future__ import annotations

import ast
import hashlib
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import pytest
import yaml

import sidecar_compare as sc
import sidecar_impact as si
import sidecar_matrix as sm
import sidecar_sections as ss
import sidecar_trace as st
from sidecar_examples import example_paths
from sidecar_resolve import resolve_sidecar

TRACE_MODULES = ("sidecar_trace", "sidecar_sections", "sidecar_matrix", "sidecar_impact", "sidecar_compare", "sidecar_resolve")

# --------------------------------------------------------------------------------------------
# A small repository
# --------------------------------------------------------------------------------------------

README = """\
# Spec

| Section ID | File | Title |
|------------|------|-------|
| `common.a` | [common/a.md](common/a.md) | Common A |
| `pre.resize.letterbox` | [pre/letterbox.md](pre/letterbox.md) | Letterbox |
| `post.object.selection.nms` | [post/nms.md](post/nms.md) | Selection: NMS |
"""

FOO = """\
schema_version: "1"
model_id: foo
source: {name: a-lib, version: "1.0"}
role: [object_detector]
input:
  resize: {method: stretch}
object: {classes: [person], decode: {selection: nms}}
"""

BAR = """\
schema_version: "1"
model_id: bar
role: [object_detector]
input:
  normalization: unit_float
  resize: {method: letterbox, pad_position: center, rounding: half_even}
object: {classes: [person], decode: {selection: nms}}
"""

BAZ = """\
schema_version: "1"
model_id: baz
source: {name: declared-lib, version: "1.0"}
role: [keypoint_detector]
input: {resize: {method: fit}}
"""


def front_matter(
    section_id: str,
    kind: str,
    selectors: list[str],
    implemented_by: dict[str, str] | None = None,
    tests: list[str] | None = None,
    vectors: str | None = None,
) -> str:
    steps = implemented_by or {"validate": "missing", "load": "missing"}
    front: dict[str, Any] = {
        "id": section_id,
        "title": section_id,
        "kind": kind,
        "selectors": selectors,
        "implemented_by": steps,
        "external_impl": [],
        "tests": tests or [],
        "vectors": vectors,
        "status": {
            "spec": "stable",
            **{step: "missing" if ref == "missing" else "implemented" for step, ref in steps.items()},
        },
    }
    return "---\n" + yaml.safe_dump(front, sort_keys=False) + "---\n\n# Title\n"


def write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    return make_repo(tmp_path)


def make_repo(tmp_path: Path) -> Path:
    """Write the small repository in `tmp_path` and return it."""
    spec = "model-sidecars/"
    write(tmp_path, spec + "README.md", README)
    write(tmp_path, spec + "common/a.md", front_matter("common.a", "common", []))
    write(
        tmp_path,
        spec + "pre/letterbox.md",
        front_matter(
            "pre.resize.letterbox",
            "preprocessor",
            ["input.resize.method=letterbox"],
            {
                "validate": "pkg/model.py::Resize",
                "forward": "pkg/pre.py::letterbox",
                "inverse": "missing",
            },
            tests=["pkg/test_pre.py"],
            vectors="vectors/pre.resize.letterbox.yaml",
        ),
    )
    write(
        tmp_path,
        spec + "post/nms.md",
        front_matter(
            "post.object.selection.nms",
            "postprocessor",
            ["object.decode.selection=nms"],
            {"validate": "missing", "decode": "pkg/post.py::decode"},
        ),
    )
    write(
        tmp_path,
        spec + "inventory.yaml",
        yaml.safe_dump(
            {
                "examples": {
                    "detectors/object_detectors/bar/bar.yaml": {
                        "source": "other-exporter",
                        "exporter": "Other-Exporter",
                        "exporter_path": "exports/bar.yaml",
                    },
                    "detectors/keypoint_detectors/baz/body/baz.yaml": {
                        "source": "ignored-exporter",
                        "exporter": "Ignored-Exporter",
                        "exporter_path": "exports/baz.yaml",
                    },
                },
            },
            sort_keys=False,
        ),
    )
    examples = spec + "examples/detectors/"
    write(tmp_path, examples + "object_detectors/foo/foo.yaml", FOO)
    write(tmp_path, examples + "object_detectors/foo/other.yaml", FOO)
    write(tmp_path, examples + "shared/skeletons/frag.yaml", "- a\n- b\n")
    write(tmp_path, examples + "shared/empty.yaml", "")
    write(tmp_path, spec + "examples/detectors/object_detectors/bar/bar.yaml", BAR)
    write(
        tmp_path, spec + "examples/detectors/keypoint_detectors/baz/body/baz.yaml", BAZ
    )
    return tmp_path


# --------------------------------------------------------------------------------------------
# Front matter and references
# --------------------------------------------------------------------------------------------


def test_front_matter_is_the_text_between_the_first_two_rules() -> None:
    front, body = ss.parse_front_matter(
        "---\nid: a\nlist: [1, 2]\n---\n\n# Title\n\n---\nx: 1\n"
    )
    assert front == {"id": "a", "list": [1, 2]}
    assert body == "\n# Title\n\n---\nx: 1\n"


def test_front_matter_reads_a_file_with_crlf_line_endings() -> None:
    front, body = ss.parse_front_matter("---\r\nid: a\r\n---\r\n# Title\r\n")
    assert front == {"id": "a"}
    assert body == "# Title\r\n"


@pytest.mark.parametrize(
    "text",
    [
        "# Title\n",
        "---\nid: a\n",
        "---\n- a\n- b\n---\n",
        "---\nid: [a\n---\n",
        "---\n---\n",
    ],
)
def test_bad_front_matter_raises(text: str) -> None:
    with pytest.raises(ss.TraceError):
        ss.parse_front_matter(text, "file.md")


VALID = {
    "id": "pre.a",
    "title": "A",
    "kind": "preprocessor",
    "selectors": ["input.resize.method=a"],
    "implemented_by": {"validate": "missing", "forward": "pkg/a.py::f", "inverse": "missing"},
    "external_impl": [],
    "tests": [],
    "vectors": None,
    "status": {"spec": "draft", "validate": "missing", "forward": "partial", "inverse": "missing"},
}

DROP = object()  # a key that the test removes


def synthetic_section(section_id: str, kind: str, implemented_by: dict[str, str]) -> ss.Section:
    front = ss.FrontMatter(section_id, section_id, kind, (), implemented_by, (), (), None, {})
    return ss.Section(section_id, section_id, kind, f"{section_id}.md", front, "")


def test_front_matter_parse_gives_an_immutable_front_matter() -> None:
    front = ss.FrontMatter.parse(VALID, "pre", "a.md")
    assert front.selectors == ("input.resize.method=a",)
    assert front.implemented_by["forward"] == "pkg/a.py::f"
    assert ss.FRONT_MATTER_KEYS == tuple(VALID)
    with pytest.raises(TypeError):
        front.status["spec"] = "stable"  # type: ignore[index]


@pytest.mark.parametrize(
    ("change", "folder", "problem"),
    [
        ({"since": "1.0"}, "pre", "unknown keys: since"),
        ({"vectors": DROP}, "pre", "missing keys: vectors"),
        ({"tests": None}, "pre", "`tests` must be"),
        ({"id": "post.a"}, "pre", "must start with the folder"),
        ({"title": ""}, "pre", "`title` must be"),
        ({}, "post", "not allowed in 'post'"),
        ({"selectors": []}, "pre", "needs at least one selector"),
        ({"selectors": ["a", "a"]}, "pre", "must not repeat"),
        ({"selectors": ["a b"]}, "pre", "bad path segment"),
        ({"id": "", "kind": "common"}, "common", "`id` must be"),
        ({"selectors": "a"}, "pre", "list of strings"),
        ({"selectors": ["a", 3]}, "pre", "list of strings"),
        ({"id": "common.a", "kind": "common", "selectors": ["a=b"]}, "common", "at most one"),
        ({"id": "common.a", "kind": "common", "selectors": ["a", "b"]}, "common", "at most one"),
        (
            {"implemented_by": {"validate": "missing"}, "status": {"spec": "draft", "validate": "missing"}},
            "pre",
            "must have the steps",
        ),
        (
            {
                "implemented_by": {**VALID["implemented_by"], "decode": "missing"},
                "status": {**VALID["status"], "decode": "missing"},
            },
            "pre",
            "must have the steps",
        ),
        ({"implemented_by": []}, "pre", "map each step to a string"),
        ({"implemented_by": {**VALID["implemented_by"], "forward": 3}}, "pre", "map each step"),
        ({"external_impl": {}}, "pre", "`external_impl` must be"),
        ({"vectors": 3}, "pre", "`vectors` must be"),
        ({"status": None}, "pre", "`status` must have the keys"),
        ({"status": {"spec": "draft"}}, "pre", "`status` must have the keys"),
        ({"status": {**VALID["status"], "spec": "final"}}, "pre", "`status.spec` must be"),
        ({"status": {**VALID["status"], "forward": "done"}}, "pre", "`status.forward` must be one"),
        ({"status": {**VALID["status"], "forward": "missing"}}, "pre", "exactly when"),
    ],
)
def test_front_matter_parse_refuses_a_broken_rule(
    change: dict[str, Any], folder: str, problem: str
) -> None:
    data = {key: value for key, value in {**VALID, **change}.items() if value is not DROP}
    with pytest.raises(ss.TraceError, match=f"^a.md: .*{re.escape(problem)}"):
        ss.FrontMatter.parse(data, folder, "a.md")


def test_front_matter_parse_skips_the_status_check_when_implemented_by_is_bad() -> None:
    data = {**VALID, "implemented_by": {**VALID["implemented_by"], "forward": 3}}
    with pytest.raises(ss.TraceError) as info:
        ss.FrontMatter.parse(data, "pre", "a.md")
    assert "`status" not in str(info.value)


def test_split_reference() -> None:
    assert ss.split_reference("missing") is None
    assert ss.split_reference("a/b.py::Class.method") == ("a/b.py", "Class.method")


@pytest.mark.parametrize(
    "value", ["a/b.py", "a/b.py::", "::name", "a.py::b::c", "Missing", ""]
)
def test_a_bad_reference_raises(value: str) -> None:
    with pytest.raises(ss.TraceError):
        ss.split_reference(value)


SOURCE = """
import os

CONSTANT = 1

def function(): ...

async def coroutine(): ...

class Thing:
    def method(self): ...

    @property
    def prop(self): ...

    class Inner:
        def deep(self): ...

    attribute = 1

if os.name:
    def conditional(): ...
"""


@pytest.mark.parametrize(
    "symbol",
    ["function", "coroutine", "Thing", "Thing.method", "Thing.prop"],
)
def test_find_symbol_finds_functions_classes_and_methods(symbol: str) -> None:
    assert si.find_symbol(SOURCE, symbol)


@pytest.mark.parametrize(
    "symbol",
    [
        "CONSTANT",
        "os",
        "Thing.attribute",
        "Thing.Inner",
        "Thing.Inner.deep",
        "Thing.missing",
        "method",
        "function.inner",
        "missing",
        "conditional",
        "",
    ],
)
def test_find_symbol_rejects_anything_else(symbol: str) -> None:
    assert not si.find_symbol(SOURCE, symbol)


def test_symbol_text_gives_the_lines_of_a_symbol_and_its_decorators() -> None:
    assert si.symbol_text(SOURCE, "function") == "def function(): ..."
    assert (
        si.symbol_text(SOURCE, "Thing.prop") == "    @property\n    def prop(self): ..."
    )
    thing = si.symbol_text(SOURCE, "Thing")
    assert thing is not None
    assert thing.startswith("class Thing:\n    def method(self): ...")
    assert thing.endswith("    attribute = 1")


@pytest.mark.parametrize("symbol", ["CONSTANT", "Thing.missing", "missing", ""])
def test_symbol_text_is_none_for_a_symbol_that_the_module_lacks(symbol: str) -> None:
    assert si.symbol_text(SOURCE, symbol) is None


def test_symbol_text_ignores_line_endings_trailing_blanks_and_the_place() -> None:
    moved = "import sys\n\n\n" + SOURCE.replace(
        "def function(): ...", "def function(): ...  "
    )
    for variant in (moved, moved.replace("\n", "\r\n"), moved.replace("\n", "\r")):
        for symbol in ("function", "Thing", "Thing.prop"):
            assert si.symbol_text(variant, symbol) == si.symbol_text(SOURCE, symbol)


def test_symbol_text_sees_a_change_of_a_body_or_a_decorator() -> None:
    changed = SOURCE.replace("def method(self): ...", "def method(self): return 1")
    assert si.symbol_text(changed, "Thing.method") != si.symbol_text(
        SOURCE, "Thing.method"
    )
    assert si.symbol_text(changed, "Thing") != si.symbol_text(SOURCE, "Thing")
    assert si.symbol_text(changed, "function") == si.symbol_text(SOURCE, "function")
    undecorated = SOURCE.replace("    @property\n", "")
    assert si.symbol_text(undecorated, "Thing.prop") != si.symbol_text(
        SOURCE, "Thing.prop"
    )


# --------------------------------------------------------------------------------------------
# The resolver (`tools/sidecar_resolve.py`)
# --------------------------------------------------------------------------------------------


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def ref(target: str, content: str) -> str:
    return f'{{$ref: {target}, sha256: "{sha256(content)}"}}'


def test_the_resolver_replaces_each_directive_relative_to_its_file(tmp_path: Path) -> None:
    inner = "[a, b]\n"
    fragment = f"- names: {ref('../inner.yaml', inner)}\n"
    write(tmp_path, "shared/inner.yaml", inner)
    write(tmp_path, "shared/deep/fragment.yaml", fragment)
    write(tmp_path, "m/m.yaml", f"model_id: m\nx: {ref('../shared/deep/fragment.yaml', fragment)}\n")
    assert resolve_sidecar(tmp_path / "m/m.yaml", tmp_path) == {"model_id": "m", "x": [{"names": ["a", "b"]}]}


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("x: {$ref: f.yaml}\n", "composition-1"),
        (f"x: {{$ref: f.yaml, sha256: '{sha256('1')}', other: 1}}\n", "composition-1"),
        (f"x: {ref('missing.yaml', '1')}\n", "composition-1: the target does not exist"),
        (f"x: {ref('m.yaml', '1')}\n", "composition-1: cycle"),
        ("x: {$ref: f.yaml, sha256: 12}\n", "composition-2"),
        (f"x: {ref('f.yaml', '2')}\n", "composition-2: `sha256` does not match"),
        (f"x: {ref('crlf.yaml', 'a: 1\r\n')}\n", "crlf.yaml: V-format.composition-3"),
        ("\ufeffx: 1\n", "composition-3"),
        (f"x: {ref('../out.yaml', '1')}\n", "composition-4"),
        ("x: 1\nx: 2\n", "duplicate key"),
    ],
)
def test_the_resolver_refuses_a_broken_rule(tmp_path: Path, text: str, problem: str) -> None:
    write(tmp_path, "root/m.yaml", text)
    write(tmp_path, "root/f.yaml", "1")
    write(tmp_path, "root/crlf.yaml", "a: 1\r\n")
    write(tmp_path, "out.yaml", "1")
    with pytest.raises(ValueError, match=re.escape(problem)) as error:
        resolve_sidecar(tmp_path / "root/m.yaml", tmp_path / "root")
    assert "root" in str(error.value)


def test_the_examples_pass_the_conformance_suite_with_the_resolver() -> None:
    """Only the check of the loader of an implementation skips, one time for each example."""
    env = {**os.environ, "SKELLYSPECS_ADAPTER": "sidecar_resolve"}
    suite = "model-sidecars/tests/conformance/test_sidecar_examples.py"
    command = [sys.executable, "-m", "pytest", suite, "-q", "-rs", "-p", "no:cacheprovider"]
    done = subprocess.run(command, cwd=ss.REPO_ROOT, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"{len(example_paths())} skipped" in done.stdout
    assert done.stdout.count("sidecar_resolve has no ") == done.stdout.count("sidecar_resolve has no load_sidecar") == 1


# --------------------------------------------------------------------------------------------
# Sections
# --------------------------------------------------------------------------------------------


def test_the_section_map_lists_the_rows_in_order(repo: Path) -> None:
    rows = ss.readme_section_map(repo)
    assert [(r.id, r.file, r.title) for r in rows] == [
        ("common.a", "common/a.md", "Common A"),
        ("pre.resize.letterbox", "pre/letterbox.md", "Letterbox"),
        ("post.object.selection.nms", "post/nms.md", "Selection: NMS"),
    ]


def test_sections_come_in_the_order_of_the_map(repo: Path) -> None:
    assert [s.id for s in ss.load_sections(repo)] == [
        "common.a",
        "pre.resize.letterbox",
        "post.object.selection.nms",
    ]


def test_a_section_that_the_map_omits_comes_last(repo: Path) -> None:
    write(
        repo,
        "model-sidecars/pre/another.md",
        front_matter("pre.another", "preprocessor", ["x"], {"validate": "missing", "forward": "missing"}),
    )
    assert [s.id for s in ss.load_sections(repo)][-1] == "pre.another"


def test_a_repeated_section_id_raises(repo: Path) -> None:
    write(repo, "model-sidecars/common/copy.md", front_matter("common.a", "common", []))
    with pytest.raises(ss.TraceError, match="common.a"):
        ss.load_sections(repo)


def test_section_properties(repo: Path) -> None:
    section = {s.id: s for s in ss.load_sections(repo)}["pre.resize.letterbox"]
    assert section.path == "pre/letterbox.md"
    assert section.kind == "preprocessor"
    assert section.tests == ("pkg/test_pre.py",)
    assert section.vectors == "vectors/pre.resize.letterbox.yaml"
    assert section.implemented_by["inverse"] == "missing"
    assert section.status["spec"] == "stable"
    assert section.body.strip() == "# Title"


def test_missing_entries_list_the_missing_steps(repo: Path) -> None:
    entries = sm.missing_entries(ss.load_sections(repo))
    assert [(s.id, step) for s, step in entries] == [
        ("common.a", "validate"),
        ("common.a", "load"),
        ("pre.resize.letterbox", "inverse"),
        ("post.object.selection.nms", "validate"),
    ]


# --------------------------------------------------------------------------------------------
# TRACEABILITY.md
# --------------------------------------------------------------------------------------------


def test_the_normalization_row_shows_the_mode() -> None:
    current = _fake_sidecar("imagenet_bgr", "1", derived=())
    custom = _fake_sidecar({"mode": "custom"}, "1", derived=())
    # A dated version adds no label: the package sidecars are not in the matrix (ADR-C0YD item 1).
    dated = _fake_sidecar("imagenet_bgr", "v2024.09.1019", derived=())
    assert sm._normalization_label(current) == "imagenet_bgr"
    assert sm._normalization_label(custom) == "custom"
    assert sm._normalization_label(dated) == "imagenet_bgr"
    assert sm._normalization_label(_fake_sidecar("none", "1", ())) == "none"


def _fake_sidecar(
    normalization: Any, version: str, derived: tuple[str, ...]
) -> sm.Sidecar:
    return sm.Sidecar(
        key="m@s",
        model_id="m",
        source="s",
        path="p.yaml",
        schema_version=version,
        resolved={},
        normalized={
            "input": {"normalization": normalization},
            "object": {"decode": {"selection": "none"}},
        },
        derived=derived,
    )


def test_the_bottom_up_row_shows_packed_keypoints_and_instance_keypoints_outputs() -> None:
    def sidecar(outputs: list[dict[str, Any]]) -> sm.Sidecar:
        fake = _fake_sidecar("none", "1", ())
        return sm.Sidecar(**{**fake.__dict__, "normalized": {"outputs": outputs}})

    packed = sidecar([{"semantic": "packed_detections", "packed_keypoints": {"offset": 6}}])
    poses = sidecar([{"semantic": "packed_detections"}, {"semantic": "instance_keypoints"}])
    both = sidecar([{"semantic": "instance_keypoints", "packed_keypoints": {"offset": 6}}])
    neither = sidecar([{"semantic": "packed_detections", "packed_keypoints": None}])
    assert sm._bottom_up_label(packed) == "x (packed)"
    assert sm._bottom_up_label(poses) == "x (instance_keypoints)"
    assert sm._bottom_up_label(both) == "x (packed, instance_keypoints)"
    assert sm._bottom_up_label(neither) == "x"


def test_the_selection_row_shows_the_selection_only() -> None:
    assert sm._selection_label(_fake_sidecar("none", "1", ())) == "none"
    dated = _fake_sidecar("none", "v2024.09.1019", ("normalization",))
    assert sm._selection_label(dated) == "none"


def test_a_kind_export_example_meets_the_example_item_of_the_gate() -> None:
    section = synthetic_section("s", "common", {})
    counts = sm.VectorCounts(cases=1, verified=1, rules=frozenset())
    assert sm.gate_items(section, counts, Counter(forecast=2), None) == ["example"]
    assert sm.gate_items(section, counts, Counter(export=1), None) == []
    assert sm.gate_items(section, counts, Counter(), "reason") == []


def test_the_vectors_item_counts_only_numeric_cases_of_an_algorithm() -> None:
    plain = synthetic_section("s", "common", {})
    algorithm = synthetic_section("p", "preprocessor", {"forward": "x"})
    none = sm.VectorCounts(cases=0, verified=0, rules=frozenset())
    refusal_only = sm.VectorCounts(cases=1, verified=0, rules=frozenset(), numeric=0, numeric_verified=0)
    open_case = sm.VectorCounts(cases=2, verified=1, rules=frozenset(), numeric=2, numeric_verified=1)
    assert sm.gate_items(plain, none, Counter(export=1), None) == []
    assert sm.gate_items(algorithm, none, Counter(export=1), None) == ["vectors"]
    assert sm.gate_items(algorithm, refusal_only, Counter(export=1), None) == ["vectors"]
    assert sm.gate_items(plain, open_case, Counter(export=1), None) == ["vectors"]


def test_the_scan_finds_the_sidecars_and_skips_the_other_yaml(repo: Path) -> None:
    scan = sm.scan_sidecars(repo)
    assert [s.key for s in scan.sidecars] == [
        "foo@a-lib",
        "baz@declared-lib",
        "bar@other-exporter",
    ]
    assert scan.skipped == (
        "model-sidecars/examples/detectors/object_detectors/foo/other.yaml",
        "model-sidecars/examples/detectors/shared/empty.yaml",
        "model-sidecars/examples/detectors/shared/skeletons/frag.yaml",
    )


def test_a_declared_source_wins_over_the_inventory(repo: Path) -> None:
    keys = {s.key: s for s in sm.scan_sidecars(repo).sidecars}
    assert keys["baz@declared-lib"].source == "declared-lib"
    assert keys["bar@other-exporter"].source == "other-exporter"


def test_an_example_without_any_source_raises(repo: Path) -> None:
    write(repo, "model-sidecars/inventory.yaml", "examples: {}\n")
    with pytest.raises(ss.TraceError, match="source"):
        sm.scan_sidecars(repo)


def test_a_repeated_key_raises(repo: Path) -> None:
    write(
        repo,
        "model-sidecars/examples/detectors/object_detectors/copy/foo.yaml",
        FOO,
    )
    with pytest.raises(ss.TraceError, match="foo@a-lib"):
        sm.scan_sidecars(repo)


def test_a_yaml_error_raises(repo: Path) -> None:
    write(repo, "model-sidecars/examples/detectors/shared/bad.yaml", "a: [1\n")
    with pytest.raises(ss.TraceError, match="bad.yaml"):
        sm.scan_sidecars(repo)


def test_a_sidecar_that_cannot_resolve_raises(repo: Path) -> None:
    broken = (
        FOO.replace("model_id: foo", "model_id: broken")
        + "extra: {$ref: missing.yaml}\n"
    )
    write(
        repo,
        "model-sidecars/examples/detectors/object_detectors/broken/broken.yaml",
        broken,
    )
    with pytest.raises(ss.TraceError, match="broken.yaml"):
        sm.scan_sidecars(repo)


def test_the_scan_derives_no_normalization(repo: Path) -> None:
    # `input.normalization` has no default (ADR-0QKK).
    foo = next(s for s in sm.scan_sidecars(repo).sidecars if s.model_id == "foo")
    assert "normalization" not in foo.normalized["input"]
    assert foo.normalized["object"] == foo.resolved["object"]
    assert foo.derived == ()


def test_the_sections_apply_to_the_right_sidecars(repo: Path) -> None:
    sections = ss.load_sections(repo)
    sidecars = sm.scan_sidecars(repo).sidecars
    applicable = sm.applicable_models(sections, sidecars)
    assert [s.key for s in applicable["common.a"]] == [s.key for s in sidecars]
    assert [s.key for s in applicable["pre.resize.letterbox"]] == ["bar@other-exporter"]
    assert [s.key for s in applicable["post.object.selection.nms"]] == [
        "foo@a-lib",
        "bar@other-exporter",
    ]


def test_the_text_has_the_note_and_the_four_parts(repo: Path) -> None:
    text = sm.render_traceability(repo)
    assert sm.NOTE in text
    assert "tools/sidecar_trace.py matrix" in text
    for heading in (
        "## Models and sections",
        "## Implementation status",
        "## External implementations",
        "## Backlog",
    ):
        assert heading in text


def test_the_text_is_deterministic_and_has_lf_endings(repo: Path) -> None:
    text = sm.render_traceability(repo)
    assert text == sm.render_traceability(repo)
    assert "\r" not in text
    assert text.endswith("\n") and not text.endswith("\n\n")


def test_the_matrix_rows_and_cells(repo: Path) -> None:
    lines = sm.render_traceability(repo).splitlines()
    header = next(line for line in lines if line.startswith("| Section | foo<br>"))
    assert header == (
        "| Section | foo<br>@a-lib | baz<br>@declared-lib | bar<br>@other-exporter |"
    )
    row = next(line for line in lines if line.startswith("| [`common.a`]"))
    assert row == "| [`common.a`](common/a.md) | x | x | x |"
    row = next(line for line in lines if line.startswith("| [`pre.resize.letterbox`]"))
    assert row == "| [`pre.resize.letterbox`](pre/letterbox.md) |  |  | x |"
    row = next(
        line for line in lines if line.startswith("| [`post.object.selection.nms`]")
    )
    assert row == (
        "| [`post.object.selection.nms`](post/nms.md) | nms |  | nms |"
    )


def test_the_statuses_functions_tests_and_vectors_are_listed(repo: Path) -> None:
    text = sm.render_traceability(repo)
    assert (
        "| [`pre.resize.letterbox`](pre/letterbox.md) | stable | "
        "`validate` implemented: `pkg/model.py::Resize`<br>"
        "`forward` implemented: `pkg/pre.py::letterbox`<br>"
        "`inverse` missing | `pkg/test_pre.py` | "
        "[`vectors/pre.resize.letterbox.yaml`](vectors/pre.resize.letterbox.yaml)<br>"
        "0 cases, 0 verified | 1 unknown | 0 of 0 | none |  | open: example, vectors |"
    ) in text


def test_the_coverage_columns_and_the_gate(repo: Path) -> None:
    spec = repo / "model-sidecars"
    path = spec / "pre/letterbox.md"
    path.write_text(
        path.read_text(encoding="utf-8")
        + "\n- [ ] `V-pre.resize.letterbox-1`: one.\n- [ ] `V-pre.resize.letterbox-2`: two.\n",
        encoding="utf-8",
        newline="\n",
    )
    cases = [
        {"id": "a", "verified_against": ["x"], "expect": {"n_w": 1}},
        {"id": "b", "expect": {"failed": ["V-pre.resize.letterbox-1"]}},
    ]
    write(repo, "model-sidecars/vectors/pre.resize.letterbox.yaml", yaml.safe_dump({"cases": cases}))
    row = next(
        line
        for line in sm.render_traceability(repo).splitlines()
        if line.startswith("| [`pre.resize.letterbox`]") and "cases" in line
    )
    # The unverified `failed` case does not open `vectors`: only the numeric cases count.
    assert row.endswith(
        "2 cases, 1 verified | 1 unknown | 1 of 2 | none |  | open: example, rules |"
    )

    cases[1]["verified_against"] = ["x"]
    cases.append({"id": "c", "verified_against": ["x"], "expect": {"error": "V-pre.resize.letterbox-2"}})
    write(repo, "model-sidecars/vectors/pre.resize.letterbox.yaml", yaml.safe_dump({"cases": cases}))
    write(repo, "model-sidecars/reference/pre_resize_letterbox.py", "")
    inventory = yaml.safe_load((spec / "inventory.yaml").read_text(encoding="utf-8"))
    inventory["no_model"] = {"pre.resize.letterbox": "No | model yet."}
    write(repo, "model-sidecars/inventory.yaml", yaml.safe_dump(inventory))
    row = next(
        line
        for line in sm.render_traceability(repo).splitlines()
        if line.startswith("| [`pre.resize.letterbox`]") and "cases" in line
    )
    assert row.endswith(
        "3 cases, 3 verified | 1 unknown | 2 of 2 | "
        "[`reference/pre_resize_letterbox.py`](reference/pre_resize_letterbox.py) | "
        "No \\| model yet. | pass |"
    )


def test_the_backlog_counts_the_models_of_each_missing_step(repo: Path) -> None:
    text = sm.render_traceability(repo)
    assert "4 entries are `missing`." in text
    assert "| [`pre.resize.letterbox`](pre/letterbox.md) | `inverse` | 1 of 3 |" in text
    assert "| [`common.a`](common/a.md) | `validate` | 3 of 3 |" in text


def test_external_implementations_are_listed_when_a_section_has_them(
    repo: Path,
) -> None:
    assert "No section lists an external implementation" in sm.render_traceability(repo)
    path = repo / "model-sidecars/pre/letterbox.md"
    text = path.read_text(encoding="utf-8").replace(
        "external_impl: []", "external_impl:\n- Some-Exporter: host/pre.py::letterbox"
    )
    path.write_text(text, encoding="utf-8", newline="\n")
    rendered = sm.render_traceability(repo)
    assert "No section lists an external implementation" not in rendered
    assert (
        "| [`pre.resize.letterbox`](pre/letterbox.md) | Some-Exporter | `host/pre.py::letterbox` |"
        in rendered
    )


def test_write_traceability_writes_lf_and_the_check_sees_it(repo: Path) -> None:
    assert not sm.traceability_is_current(repo)
    path = sm.write_traceability(repo)
    assert path == repo / "model-sidecars/TRACEABILITY.md"
    assert b"\r" not in path.read_bytes()
    assert sm.traceability_is_current(repo)


def test_the_check_ignores_line_endings_and_sees_a_change(repo: Path) -> None:
    path = sm.write_traceability(repo)
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    assert sm.traceability_is_current(repo)
    path.write_text(path.read_text(encoding="utf-8") + "extra\n", encoding="utf-8")
    assert not sm.traceability_is_current(repo)


# --------------------------------------------------------------------------------------------
# impact
# --------------------------------------------------------------------------------------------


def test_the_impact_text_says_so_when_nothing_is_affected() -> None:
    text = si.format_impact("a..b", ["x.py"], [])
    assert text == "Range: a..b\nChanged files: 1\nNo section is affected.\n"


needs_git = pytest.mark.skipif(
    shutil.which("git") is None or not (ss.REPO_ROOT / ".git").exists(),
    reason="git is not installed, or the repository has no .git",
)


@needs_git
def test_an_empty_git_range_lists_no_file() -> None:
    assert si.changed_files("HEAD..HEAD") == []


@needs_git
@pytest.mark.parametrize("git_range", ["", "--stat", "no-such-revision-0123456789"])
def test_a_bad_git_range_raises(git_range: str) -> None:
    with pytest.raises(ss.TraceError):
        si.changed_files(git_range)


# The functions of a git repository that the test makes. The repository uses the files of
# the `repo` fixture, and the sections of that fixture name the functions of three modules.

needs_git_program = pytest.mark.skipif(
    shutil.which("git") is None, reason="git is not installed"
)

MODEL_V1 = "class Resize:\n    value = 1\n\n\nclass Other:\n    value = 1\n"
PRE_V1 = (
    "def letterbox(image):\n    return image\n\n\ndef other(image):\n    return image\n"
)
POST_V1 = "def decode(rows):\n    return rows\n\n\ndef helper(rows):\n    return rows\n"


def git(root: Path, *arguments: str) -> None:
    """Run git in `root`. A git hook sets GIT_DIR, and `git -C` then uses the repository of the hook."""
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    program = shutil.which("git")
    assert program is not None
    subprocess.run(  # noqa: S603
        [
            program,
            "-C",
            str(root),
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "-c",
            "core.autocrlf=false",
            *arguments,
        ],
        check=True,
        capture_output=True,
        env=env,
    )


@pytest.fixture
def git_repo(repo: Path) -> Path:
    return make_git_repo(repo)


def make_git_repo(repo: Path) -> Path:
    """Add the three modules to `repo`, make it a git repository with one commit and return it."""
    write(repo, "pkg/model.py", MODEL_V1)
    write(repo, "pkg/pre.py", PRE_V1)
    write(repo, "pkg/post.py", POST_V1)
    git(repo, "init", "--quiet")
    git(repo, "add", "--all")
    git(repo, "commit", "--quiet", "--message", "first")
    return repo


@needs_git_program
def test_the_git_helper_ignores_the_variables_of_a_git_hook(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_DIR", str(repo / "hook.git"))
    make_git_repo(repo)
    assert (repo / ".git").is_dir()
    assert not (repo / "hook.git").exists()


@needs_git_program
def test_diff_entries_give_the_status_and_the_blobs(git_repo: Path) -> None:
    write(git_repo, "pkg/pre.py", PRE_V1 + "\n# more\n")
    write(git_repo, "pkg/new.py", "x = 1\n")
    git(git_repo, "add", "pkg/new.py")
    (git_repo / "pkg" / "post.py").unlink()
    entries = {entry.path: entry for entry in si.diff_entries("HEAD", git_repo)}
    assert sorted(entries) == ["pkg/new.py", "pkg/post.py", "pkg/pre.py"]
    assert [entries[name].status for name in sorted(entries)] == ["A", "D", "M"]
    assert entries["pkg/pre.py"].old_blob
    assert entries["pkg/new.py"].old_blob is None
    assert entries["pkg/post.py"].old_blob and entries["pkg/post.py"].new_blob is None
    assert si.changed_files("HEAD", git_repo) == sorted(entries)


def test_a_changed_section_file_reaches_the_models_and_exporters(repo: Path) -> None:
    affected = si.affected_sections({"model-sidecars/pre/letterbox.md"}, repo)
    assert [a.section.id for a in affected] == ["pre.resize.letterbox"]
    item = affected[0]
    assert item.reasons == ("section file changed: model-sidecars/pre/letterbox.md",)
    assert item.models == ("bar@other-exporter",)
    assert item.exporters == ("Other-Exporter: exports/bar.yaml",)
    assert item.functions == ("pkg/model.py::Resize", "pkg/pre.py::letterbox")
    assert item.tests == ("pkg/test_pre.py",)
    assert item.vectors == ("model-sidecars/vectors/pre.resize.letterbox.yaml",)


def test_a_changed_implementing_file_reaches_the_sections_that_name_it(
    repo: Path,
) -> None:
    affected = si.affected_sections({"pkg/post.py"}, repo)
    assert [a.section.id for a in affected] == ["post.object.selection.nms"]
    assert affected[0].reasons == ("implementing file changed: pkg/post.py",)
    assert affected[0].models == ("foo@a-lib", "bar@other-exporter")
    assert affected[0].exporters == ("Other-Exporter: exports/bar.yaml",)


def test_a_changed_vector_file_reaches_its_section(repo: Path) -> None:
    changed = {"model-sidecars/vectors/pre.resize.letterbox.yaml"}
    affected = si.affected_sections(changed, repo)
    assert [a.reasons for a in affected] == [
        ("vector file changed: model-sidecars/vectors/pre.resize.letterbox.yaml",)
    ]


def test_reasons_add_up_for_one_section(repo: Path) -> None:
    changed = {"model-sidecars/pre/letterbox.md", "pkg/pre.py", "pkg/model.py"}
    (item,) = si.affected_sections(changed, repo)
    assert item.reasons == (
        "section file changed: model-sidecars/pre/letterbox.md",
        "implementing file changed: pkg/model.py",
        "implementing file changed: pkg/pre.py",
    )


def test_an_unrelated_change_reaches_no_section(repo: Path) -> None:
    assert si.affected_sections({"README.md", "pkg/test_pre.py"}, repo) == []


def test_the_impact_text_lists_each_section_and_a_summary(repo: Path) -> None:
    changed = ["pkg/post.py", "model-sidecars/pre/letterbox.md"]
    text = si.format_impact("main..HEAD", changed, si.affected_sections(changed, repo))
    assert text.startswith(
        "Range: main..HEAD\nChanged files: 2\nAffected sections: 2\n"
    )
    assert "\npre.resize.letterbox\n  reason: section file changed" in text
    assert "  exporters: Other-Exporter: exports/bar.yaml\n" in text
    assert (
        "\nSummary\n  sections (2):\n    post.object.selection.nms\n    pre.resize.letterbox\n"
        in text
    )


def reached(git_repo: Path, git_range: str = "HEAD") -> dict[str, si.AffectedSection]:
    _changed, affected = si.impact(git_range, git_repo)
    return {item.section.id: item for item in affected}


@needs_git_program
def test_an_unchanged_repository_reaches_no_section(git_repo: Path) -> None:
    assert si.impact("HEAD", git_repo) == ([], [])


@needs_git_program
def test_a_change_of_another_function_of_the_file_reaches_no_section(
    git_repo: Path,
) -> None:
    write(
        git_repo,
        "pkg/pre.py",
        PRE_V1.replace(
            "def other(image):\n    return image", "def other(image):\n    return None"
        ),
    )
    write(
        git_repo,
        "pkg/model.py",
        MODEL_V1.replace("class Other:\n    value = 1", "class Other:\n    value = 2"),
    )
    changed, affected = si.impact("HEAD", git_repo)
    assert changed == ["pkg/model.py", "pkg/pre.py"]
    assert affected == []


@needs_git_program
def test_a_changed_function_reaches_only_the_sections_that_name_it(
    git_repo: Path,
) -> None:
    write(
        git_repo,
        "pkg/pre.py",
        PRE_V1.replace(
            "def letterbox(image):\n    return image",
            "def letterbox(image):\n    return image.copy()",
        ),
    )
    reach = reached(git_repo)
    assert list(reach) == ["pre.resize.letterbox"]
    item = reach["pre.resize.letterbox"]
    assert item.reasons == ("implementing function changed: pkg/pre.py::letterbox",)
    assert item.functions == ("pkg/pre.py::letterbox",)
    assert item.models == ("bar@other-exporter",)
    assert item.tests == ("pkg/test_pre.py",)


@needs_git_program
def test_a_class_changes_when_one_of_its_lines_changes(git_repo: Path) -> None:
    write(
        git_repo,
        "pkg/model.py",
        MODEL_V1.replace(
            "class Resize:\n    value = 1", "class Resize:\n    value = 2"
        ),
    )
    reach = reached(git_repo)
    assert list(reach) == ["pre.resize.letterbox"]
    assert reach["pre.resize.letterbox"].functions == ("pkg/model.py::Resize",)


@needs_git_program
def test_two_changed_functions_of_one_section_are_both_named(git_repo: Path) -> None:
    write(
        git_repo,
        "pkg/pre.py",
        PRE_V1.replace(
            "return image\n\n\ndef other", "return image.copy()\n\n\ndef other"
        ),
    )
    write(
        git_repo,
        "pkg/model.py",
        MODEL_V1.replace(
            "class Resize:\n    value = 1", "class Resize:\n    value = 2"
        ),
    )
    item = reached(git_repo)["pre.resize.letterbox"]
    assert item.reasons == (
        "implementing function changed: pkg/model.py::Resize",
        "implementing function changed: pkg/pre.py::letterbox",
    )
    assert item.functions == ("pkg/model.py::Resize", "pkg/pre.py::letterbox")


@needs_git_program
def test_a_function_that_only_moves_has_not_changed(git_repo: Path) -> None:
    write(
        git_repo,
        "pkg/pre.py",
        "import os\n\n\ndef added():\n    return os\n\n\n" + PRE_V1,
    )
    changed, affected = si.impact("HEAD", git_repo)
    assert changed == ["pkg/pre.py"]
    assert affected == []


@needs_git_program
def test_a_change_of_line_endings_alone_reaches_no_section(git_repo: Path) -> None:
    (git_repo / "pkg" / "pre.py").write_bytes(PRE_V1.replace("\n", "\r\n").encode())
    assert si.impact("HEAD", git_repo)[1] == []


@needs_git_program
def test_a_symbol_that_one_side_lacks_has_changed(git_repo: Path) -> None:
    write(
        git_repo, "pkg/post.py", POST_V1.replace("def decode(", "def decode_renamed(")
    )
    item = reached(git_repo)["post.object.selection.nms"]
    assert item.reasons == ("implementing function changed: pkg/post.py::decode",)


@needs_git_program
@pytest.mark.parametrize("how", ["deleted", "broken"])
def test_a_deleted_or_unreadable_file_changes_in_whole(
    git_repo: Path, how: str
) -> None:
    if how == "deleted":
        (git_repo / "pkg" / "post.py").unlink()
    else:
        write(git_repo, "pkg/post.py", "def decode(:\n")
    item = reached(git_repo)["post.object.selection.nms"]
    assert item.reasons == ("implementing file changed: pkg/post.py",)
    assert item.functions == ("pkg/post.py::decode",)


@needs_git_program
def test_a_section_file_change_lists_every_function_of_the_section(
    git_repo: Path,
) -> None:
    text = (git_repo / "model-sidecars/pre/letterbox.md").read_text(encoding="utf-8")
    write(git_repo, "model-sidecars/pre/letterbox.md", text + "\nMore.\n")
    write(
        git_repo,
        "pkg/pre.py",
        PRE_V1.replace(
            "def letterbox(image):\n    return image",
            "def letterbox(image):\n    return image.copy()",
        ),
    )
    item = reached(git_repo)["pre.resize.letterbox"]
    assert item.reasons == (
        "section file changed: model-sidecars/pre/letterbox.md",
        "implementing function changed: pkg/pre.py::letterbox",
    )
    assert item.functions == ("pkg/model.py::Resize", "pkg/pre.py::letterbox")


@needs_git_program
def test_a_committed_range_reads_both_sides_from_the_commits(git_repo: Path) -> None:
    changed = PRE_V1.replace(
        "def letterbox(image):\n    return image",
        "def letterbox(image):\n    return image.copy()",
    )
    write(git_repo, "pkg/pre.py", changed)
    git(git_repo, "commit", "--quiet", "--all", "--message", "second")
    write(
        git_repo, "pkg/pre.py", changed + "\n\ndef newest():\n    return 1\n"
    )  # not in the range
    assert list(reached(git_repo, "HEAD~1..HEAD")) == ["pre.resize.letterbox"]
    assert reached(git_repo, "HEAD..HEAD") == {}
    write(git_repo, "pkg/pre.py", PRE_V1)  # the working tree equals the first commit
    assert list(reached(git_repo, "HEAD~1..HEAD")) == ["pre.resize.letterbox"]


# --------------------------------------------------------------------------------------------
# examples
# --------------------------------------------------------------------------------------------


def test_diff_yaml_of_equal_values_is_empty() -> None:
    value = {"a": [1, 2, {"b": None}], "c": {"d": "x"}, "e": 1.5}
    assert (
        sc.diff_yaml(value, {"c": {"d": "x"}, "e": 1.5, "a": [1, 2, {"b": None}]}) == []
    )


def test_diff_yaml_names_the_keys_that_differ() -> None:
    ours = {"a": 1, "b": {"c": [1, 2, 3], "d": "x"}, "only_ours": True}
    theirs = {"a": 2, "b": {"c": [1, 2, 4], "d": "x"}, "only_theirs": True}
    assert sc.diff_yaml(ours, theirs) == [
        "a: 1 in the example, 2 in the exporter copy",
        "b.c: [1, 2, 3] in the example, [1, 2, 4] in the exporter copy",
        "only_ours: only in the example",
        "only_theirs: only in the exporter copy",
    ]


def test_diff_yaml_walks_lists_of_mappings() -> None:
    ours = {"outputs": [{"name": "a", "rank": 3}, {"name": "b"}]}
    theirs = {"outputs": [{"name": "a", "rank": 4}, {"name": "b"}]}
    assert sc.diff_yaml(ours, theirs) == [
        "outputs[0].rank: 3 in the example, 4 in the exporter copy"
    ]


def test_diff_yaml_walks_lists_of_mappings_that_have_no_names_by_index() -> None:
    ours = {"x": [{"id": 1}, {"id": 2}]}
    assert sc.diff_yaml(ours, {"x": [{"id": 1}, {"id": 3}]}) == [
        "x[1].id: 2 in the example, 3 in the exporter copy"
    ]
    assert sc.diff_yaml({"x": [{"id": 1}]}, {"x": [{"id": 1}, {"id": 2}]}) == [
        "x[1:]: extra items in the exporter copy: 1"
    ]
    twins = {"x": [{"name": "a", "v": 1}, {"name": "a", "v": 2}]}
    assert sc.diff_yaml(
        twins, {"x": [{"name": "a", "v": 1}, {"name": "a", "v": 3}]}
    ) == ["x[1].v: 2 in the example, 3 in the exporter copy"]


def test_diff_yaml_matches_mappings_by_name_when_the_names_differ() -> None:
    ours = {"c": [{"name": "a", "x": 1}, {"name": "b"}]}
    theirs = {"c": [{"name": "b"}, {"name": "z"}, {"name": "a", "x": 2}]}
    assert sc.diff_yaml(ours, theirs) == [
        "c[a].x: 1 in the example, 2 in the exporter copy",
        "c[z]: only in the exporter copy",
    ]
    only_ours = {"c": [{"name": "k"}, {"name": "a", "x": 1}]}
    assert sc.diff_yaml(only_ours, {"c": [{"name": "a", "x": 1}]}) == [
        "c[k]: only in the example"
    ]


def test_diff_yaml_reports_names_in_a_different_order() -> None:
    ours = {"c": [{"name": "a"}, {"name": "b"}]}
    theirs = {"c": [{"name": "b"}, {"name": "a"}]}
    assert sc.diff_yaml(ours, theirs) == ["c: the same names in a different order"]


def test_diff_yaml_counts_the_items_that_a_long_list_has_on_one_side() -> None:
    ours = {"p": [f"n{i}" for i in range(10)]}
    theirs = {"p": [f"n{i}" for i in range(2, 12)]}
    assert sc.diff_yaml(ours, theirs) == [
        "p: 2 only in the example: 'n0', 'n1'; 2 only in the exporter copy: 'n10', 'n11'"
    ]
    many = {"p": [f"m{i}" for i in range(10)]}
    (line,) = sc.diff_yaml(ours, many)
    assert line.startswith("p: 10 only in the example: 'n0', 'n1', 'n2', ...; 10 only")


def test_diff_yaml_reports_a_long_list_in_a_different_order() -> None:
    names = [f"n{i}" for i in range(10)]
    assert sc.diff_yaml({"p": names}, {"p": names[::-1]}) == [
        "p: the same 10 items in a different order"
    ]
    assert sc.diff_yaml({"p": names}, {"p": list(names)}) == []


def test_diff_yaml_compares_long_lists_of_pairs() -> None:
    ours = {"edges": [[f"p{i}", f"p{i + 1}"] for i in range(10)]}
    theirs = {"edges": [*ours["edges"][:-1], ["p9", "q"]]}
    assert sc.diff_yaml(ours, theirs) == [
        "edges: 1 only in the example: ['p9', 'p10']; 1 only in the exporter copy: ['p9', 'q']"
    ]


def test_diff_yaml_tells_apart_a_bool_an_int_and_a_float() -> None:
    assert sc.diff_yaml({"a": True}, {"a": 1})
    assert sc.diff_yaml({"a": 1}, {"a": 1.0})
    assert sc.diff_yaml({"a": [1, True]}, {"a": [1, 1]})
    assert not sc.diff_yaml({"a": [1, True]}, {"a": [1, True]})


def test_diff_yaml_shortens_long_values() -> None:
    (line,) = sc.diff_yaml({"a": "x" * 200}, {"a": "y"})
    assert len(line) < 100 and "..." in line


def test_the_top_level_can_differ() -> None:
    assert sc.diff_yaml([1], {"a": 1}) == [
        "<top level>: [1] in the example, {'a': 1} in the exporter copy"
    ]


def test_compare_examples_reports_same_different_and_unavailable(
    repo: Path, tmp_path_factory: Any
) -> None:
    exporters = tmp_path_factory.mktemp("exporters")
    copy = "# a comment\n" + BAR.replace(
        "decode: {selection: nms}", "decode: {selection: nms}  # more\n"
    )
    write(exporters, "Other-Exporter/exports/bar.yaml", copy)
    reports = sc.compare_examples(repo, exporters)
    assert [(r.example, r.status) for r in reports] == [
        ("detectors/keypoint_detectors/baz/body/baz.yaml", "unavailable"),
        ("detectors/object_detectors/bar/bar.yaml", "same"),
    ]
    changed = copy.replace("pad_position: center", "pad_position: top_left")
    write(exporters, "Other-Exporter/exports/bar.yaml", changed)
    _, bar = sc.compare_examples(repo, exporters)
    assert bar.status == "different"
    assert bar.lines == (
        "input.resize.pad_position: 'center' in the example, 'top_left' in the exporter copy",
    )
    assert bar.exporter_file == "Other-Exporter/exports/bar.yaml"


def test_compare_examples_reports_an_exporter_copy_that_is_not_yaml(
    repo: Path, tmp_path_factory: Any
) -> None:
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/bar.yaml", "a: [1\n")
    _, bar = sc.compare_examples(repo, exporters)
    assert bar.status == "unavailable"
EXAMPLE_BAR = "model-sidecars/examples/detectors/object_detectors/bar/bar.yaml"
EXAMPLE_POINTS = "model-sidecars/examples/detectors/shared/points.yaml"
POINTS = "- a\n- b\n"
POINTS_SHA256 = sha256(POINTS)
POINTS_REF = f'keypoint:\n  point_names: {{$ref: ../../shared/points.yaml, sha256: "{POINTS_SHA256}"}}\n'
POINTS_INLINE = "keypoint:\n  point_names: [a, b]\n"


def test_compare_examples_resolves_a_fragment_of_the_example(
    repo: Path, tmp_path_factory: Any
) -> None:
    """The example refers to a fragment; the exporter copy lists the same values inline."""
    write(repo, EXAMPLE_POINTS, POINTS)
    write(repo, EXAMPLE_BAR, BAR + POINTS_REF)
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/bar.yaml", BAR + POINTS_INLINE)
    _, bar = sc.compare_examples(repo, exporters)
    assert (bar.status, bar.lines, bar.notes) == ("same", (), ())
    write(
        exporters,
        "Other-Exporter/exports/bar.yaml",
        BAR + POINTS_INLINE.replace("b]", "c]"),
    )
    _, bar = sc.compare_examples(repo, exporters)
    assert bar.lines == (
        "keypoint.point_names: ['a', 'b'] in the example, ['a', 'c'] in the exporter copy",
    )


def test_compare_examples_resolves_a_fragment_of_the_exporter_copy(
    repo: Path, tmp_path_factory: Any
) -> None:
    write(repo, EXAMPLE_BAR, BAR + POINTS_INLINE)
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/points.yaml", POINTS)
    write(
        exporters,
        "Other-Exporter/exports/bar.yaml",
        BAR + f'keypoint:\n  point_names: {{$ref: points.yaml, sha256: "{POINTS_SHA256}"}}\n',
    )
    _, bar = sc.compare_examples(repo, exporters)
    assert (bar.status, bar.lines, bar.notes) == ("same", (), ())


def test_compare_examples_says_when_the_exporter_copy_does_not_resolve(
    repo: Path, tmp_path_factory: Any
) -> None:
    write(repo, EXAMPLE_BAR, BAR + POINTS_INLINE)
    exporters = tmp_path_factory.mktemp("exporters")
    write(
        exporters,
        "Other-Exporter/exports/bar.yaml",
        BAR + "keypoint:\n  point_names: {$ref: missing.yaml}\n",
    )
    _, bar = sc.compare_examples(repo, exporters)
    assert bar.status == "different"
    assert len(bar.notes) == 1
    assert bar.notes[0].startswith(
        "the exporter copy was compared as written, not resolved: "
    )
    assert "missing.yaml" in bar.notes[0]
    text = sc.format_examples([bar])
    assert f"  note: {bar.notes[0]}\n" in text


def test_compare_examples_reports_an_example_that_does_not_resolve(
    repo: Path, tmp_path_factory: Any
) -> None:
    wrong = "0" * 64
    write(repo, EXAMPLE_POINTS, "- a\n- b\n")
    write(
        repo,
        EXAMPLE_BAR,
        BAR
        + f'keypoint:\n  point_names: {{$ref: ../../shared/points.yaml, sha256: "{wrong}"}}\n',
    )
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/bar.yaml", BAR + POINTS_INLINE)
    _, bar = sc.compare_examples(repo, exporters)
    assert bar.status == "unavailable"
    assert bar.lines[0].startswith("the example does not resolve: ")
    assert "does not match" in bar.lines[0]


def test_compare_examples_changes_no_file(repo: Path, tmp_path_factory: Any) -> None:
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/bar.yaml", BAR)

    def snapshot() -> dict[str, bytes]:
        return {
            p.relative_to(root).as_posix(): p.read_bytes()
            for root in (repo, exporters)
            for p in sorted(root.rglob("*"))
            if p.is_file()
        }

    before = snapshot()
    sc.compare_examples(repo, exporters)
    assert snapshot() == before


def test_the_examples_text_has_a_summary_line(
    repo: Path, tmp_path_factory: Any
) -> None:
    exporters = tmp_path_factory.mktemp("exporters")
    write(exporters, "Other-Exporter/exports/bar.yaml", BAR)
    text = sc.format_examples(sc.compare_examples(repo, exporters))
    assert (
        "detectors/object_detectors/bar/bar.yaml: same\n  exporter copy: Other-Exporter/exports/bar.yaml\n"
        in text
    )
    assert text.endswith("2 examples: 1 same, 0 different, 1 unavailable\n")


# --------------------------------------------------------------------------------------------
# Command line (on the real repository, read only)
# --------------------------------------------------------------------------------------------


@needs_git
def test_main_impact_for_an_empty_range(capsys: pytest.CaptureFixture[str]) -> None:
    assert st.main(["impact", "HEAD..HEAD"]) == 0
    assert "No section is affected." in capsys.readouterr().out


@needs_git
def test_main_impact_for_a_bad_range(capsys: pytest.CaptureFixture[str]) -> None:
    assert st.main(["impact", "no-such-revision-0123456789"]) == 1
    assert capsys.readouterr().err.startswith("error: ")


def test_main_examples_needs_a_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert st.main(["examples", "--exporters-root", str(tmp_path / "absent")]) == 2
    assert "not a folder" in capsys.readouterr().err


def test_main_examples_prints_one_entry_for_each_example(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert st.main(["examples", "--exporters-root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert out.count(": unavailable\n") == len(ss.load_inventory()["examples"])
    assert not list(tmp_path.iterdir())


def test_main_needs_a_command(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        st.main([])
    assert exc.value.code == 2


# --------------------------------------------------------------------------------------------
# The imports of the tool
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", TRACE_MODULES)
def test_the_tool_imports_only_the_standard_library_yaml_and_its_siblings(name: str) -> None:
    tree = ast.parse((ss.REPO_ROOT / "tools" / f"{name}.py").read_text(encoding="utf-8"))
    modules: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            modules.add((node.module or "").split(".")[0])
    allowed = set(sys.stdlib_module_names) | {"yaml"} | {path.stem for path in (ss.REPO_ROOT / "tools").glob("*.py")}
    assert modules <= allowed, modules - allowed


def test_the_tool_loads_the_lead_copy_of_the_selector_matching() -> None:
    path = ss.REPO_ROOT / "model-sidecars" / "reference" / "sidecar_normalize.py"
    assert Path(ss.sidecar_normalize.__file__).resolve() == path.resolve()
