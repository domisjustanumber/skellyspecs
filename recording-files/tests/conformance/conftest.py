"""Fixtures of the conformance tests (decision YBT1, recording-files/conformance.md, "The test adapter").

The tests reach an implementation only through its test adapter. `SKELLYSPECS_ADAPTER` names
the importable module of the Python adapter, and `SKELLYSPECS_JS_ADAPTER` the folder of the
JavaScript adapter (decision K4Y1). The Python adapter is the shared `Adapter` of
`tools/conformance_suite.py`: a part that it does not have skips the test (decision 57Z4).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from conformance_suite import Adapter

ROOT = Path(__file__).resolve().parents[2]
JS_ADAPTER = "SKELLYSPECS_JS_ADAPTER"
NO_JS_ADAPTER = (
    f"no JavaScript test adapter is configured: set {JS_ADAPTER} to the folder that holds "
    "`bin/read-folder.mjs` (recording-files/conformance.md, 'The test adapter')"
)


def js_command(folder: Path, records: bool = False) -> list[str]:
    """The command of the JavaScript adapter for a folder. A test with no adapter or no `node` fails with one line."""
    adapter = os.environ.get(JS_ADAPTER, "")
    if not adapter:
        pytest.fail(NO_JS_ADAPTER, pytrace=False)
    script, node = Path(adapter) / "bin" / "read-folder.mjs", shutil.which("node")
    if node is None or not script.is_file():
        pytest.fail(f"the JavaScript adapter `{script}`, or `node`, does not exist", pytrace=False)
    return [node, str(script), str(folder), *(["--records"] if records else [])]


@pytest.fixture
def reader():
    """The reader of the Python adapter: `read_folder`, `canonical_json` and the detail functions."""
    return Adapter()


@pytest.fixture
def writer():
    """The writer of the Python adapter: `TakeWriter`, `repair_take` and `release_check`."""
    return Adapter()


@pytest.hookimpl(wrapper=True)
def pytest_runtest_call(item):
    """Skip a test when a method of `TakeWriter` raises `NotImplementedError`. `Adapter` does this for a function."""
    try:
        return (yield)
    except NotImplementedError as error:
        pytest.skip(f"the adapter: {error or 'not implemented'}")


@pytest.fixture
def js_reader():
    """A function that runs the JavaScript adapter on a folder and returns the bytes of its standard output."""

    def run(folder: Path, records: bool = False) -> bytes:
        return subprocess.run(js_command(folder, records), capture_output=True, check=True).stdout  # noqa: S603

    return run


@pytest.fixture
def golden():
    """A function that returns the folder of a case, for example `golden("G01")` or `golden("G01", "confirmed_key")`.

    The two expected results are beside the folder: `<case>.full.json` and `<case>.player.json`.
    """

    def case_folder(name: str, case: str = "take") -> Path:
        folder = ROOT / "golden" / name / case
        if not folder.is_dir():
            pytest.fail(f"the golden case `recording-files/golden/{name}/{case}` does not exist", pytrace=False)
        return folder

    return case_folder


# --- Marks (conformance.md, "How to read a test"; decision QH61 item 46) ---


def pytest_configure(config):
    config.addinivalue_line(
        "markers", "external(program): the repository of that program runs the test; it is skipped here"
    )
    config.addinivalue_line(
        "markers", "provisional(open_item): the test waits for an open item; it is skipped until then"
    )
    config.addinivalue_line("markers", "no_adapter: the test uses no adapter; CI of skellyspecs runs it")


def pytest_collection_modifyitems(items):
    for item in items:
        item.add_marker(f"stage{stage_of(item)}")
        if not {"reader", "writer", "js_reader"} & set(item.fixturenames):
            item.add_marker("no_adapter")
        mark = item.get_closest_marker("external")
        if mark is not None:
            reason = f"external: {mark.args[0]}; the repository of that program runs it"
            item.add_marker(pytest.mark.skip(reason=reason))
        mark = item.get_closest_marker("provisional")
        if mark is not None:
            item.add_marker(pytest.mark.skip(reason=f"provisional: {mark.args[0]}"))


# --- Stages (conformance.md, "The stage of each test"; decisions CPM2 and YBT1) ---
# A stage is a label for the program and the need that a test serves, not a build stage.


def _rows(text: str, first: str) -> list[list[str]]:
    """The cells of each table row whose first cell starts with `first`."""
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in text.splitlines() if line.startswith(f"| {first}")]


def parse_tests(text: str) -> tuple[dict, dict, set]:
    """The stage of each test, its parts with an earlier stage, and the tests with `<golden case>`, from the first table."""
    stages, parts, golden = {}, {}, set()
    for test, stage, earlier in _rows(text, "SFT-"):
        number = test.removeprefix("SFT-")
        stages[number] = stage
        for group in filter(None, (group.strip() for group in earlier.split(";"))):
            if group == "`<golden case>`":
                golden.add(number)
                continue
            name, patterns = group.split(":", 1)
            parts.setdefault(number, {})[name] = re.findall(r"`([^`]+)`", patterns)
    return stages, parts, golden


def parse_golden(text: str) -> dict:
    """The stage of the `full` and of the `player` result, from the second table. The key is `G<NN>/<case>`, or `G<NN>` for each other case."""
    found = {}
    for folder, cases, full, player in _rows(text, "G"):
        key = f"G{int(folder[1:]):02d}"
        for name in re.findall(r"`([^`]+)`", cases) or [None]:
            found[f"{key}/{name}" if name else key] = (full, player)
    return found


_TABLES = (ROOT / "conformance.md").read_text(encoding="utf-8").split("\n## The stage of each test\n", 1)[1].split("\n## ", 1)[0]
STAGES, PARTS, GOLDEN_RULE = parse_tests(_TABLES)
GOLDEN_STAGES = parse_golden(_TABLES)

_SFT = re.compile(r"test_sft_(\d{3})_(\w+)$")

# The only test functions with no SFT ID: they check the fixtures (test_fixtures.py), in stage 1a.
FIXTURE_TESTS = {"test_golden_g01_is_present", "test_reader_has_its_interface"}


def _matches(pattern: str, function: str, name: str) -> bool:
    text = name if "[" in pattern else function
    return re.fullmatch(re.escape(pattern).replace(r"\*", ".*"), text) is not None


def stage_of(item) -> str:
    """The stage of a collected test: `1a`, `1b`, `2`, `3` or `4`. A test with no SFT ID that is not in FIXTURE_TESTS is an error."""
    found = _SFT.match(item.originalname)
    if found is None:
        if item.originalname in FIXTURE_TESTS:
            return "1a"
        raise ValueError(f"{item.nodeid}: a conformance test function must be `test_sft_<NNN>_<part>` (conformance.md, 'The stage of each test')")
    number, function = found.groups()
    name = function + item.name[len(item.originalname) :]
    for stage, patterns in PARTS.get(number, {}).items():
        if any(_matches(pattern, function, name) for pattern in patterns):
            return stage
    params = item.callspec.params if hasattr(item, "callspec") else {}
    if number in GOLDEN_RULE:
        case = f"{params['name']}/{params['case']}" if "name" in params and "case" in params else params.get("case")
        if isinstance(case, str) and "/" in case:
            full, player = GOLDEN_STAGES.get(case) or GOLDEN_STAGES[case.split("/")[0]]
            return player if params.get("kind") in ("player", "js") else full
    return STAGES[number]


# --- Golden folders (SPEC.md Appendix A, "Layout and cases") ---

GOLDEN = ROOT / "golden"


def golden_or_skip(name: str, case: str = "take") -> Path:
    """Return the case folder `recording-files/golden/<name>/<case>`. Skip the test when `recording-files/golden/<name>` is absent."""
    if not (GOLDEN / name).is_dir():
        pytest.skip(f"golden folder {name} is not built yet")
    folder = GOLDEN / name / case
    if not folder.is_dir():
        pytest.fail(f"the golden case `recording-files/golden/{name}/{case}` does not exist", pytrace=False)
    return folder


def expected(name: str, case: str, scope: str) -> bytes:
    """Return the bytes of `recording-files/golden/<name>/<case>.<scope>.json`. `scope` is `full` or `player`."""
    golden_or_skip(name, case)
    return (GOLDEN / name / f"{case}.{scope}.json").read_bytes()


def truth(name: str, case: str):
    """Return the parsed `recording-files/golden/<name>/<case>.truth.json`."""
    import json

    golden_or_skip(name, case)
    return json.loads((GOLDEN / name / f"{case}.truth.json").read_bytes())


@pytest.fixture(name="golden_or_skip")
def _golden_or_skip_fixture():
    """The function `golden_or_skip(name, case="take") -> Path`."""
    return golden_or_skip


@pytest.fixture(name="expected")
def _expected_fixture():
    """The function `expected(name, case, scope) -> bytes`."""
    return expected


@pytest.fixture(name="truth")
def _truth_fixture():
    """The function `truth(name, case) -> dict`."""
    return truth


@pytest.fixture
def variant(tmp_path):
    """A function that copies a golden case to a temporary directory and returns the copy.

    `variant(name, case="take", folder_name=None) -> Path`. The copy keeps the modification times. Its
    folder name is `folder_name`, or the case name. Each call gives a new copy. The test changes the
    copy: a "G3 with X" input is made at test time and is never committed.
    """
    count = 0

    def copy(name: str, case: str = "take", folder_name: str | None = None) -> Path:
        nonlocal count
        source = golden_or_skip(name, case)
        count += 1
        return Path(shutil.copytree(source, tmp_path / f"variant{count}" / (folder_name or case)))

    return copy
