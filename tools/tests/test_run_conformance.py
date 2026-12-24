"""The conformance runner and the launcher that each implementing repository copies (implementer-guide.md)."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

import format_declarations as fd
import run_conformance as rc

SUITE = (
    "def test_value(adapter):\n    assert adapter.value() == 1\n\n\n"
    "def test_other_value(adapter):\n    adapter.other_value()\n"
)
NO_OTHER = '[[result]]\ntest = "test_other_value"\noutcome = "skip"\nreason = "The fake adapter gives none."\n'
FAILING = '[[result]]\ntest = "test_value*"\noutcome = "fail"\nreason = "a gap"\n'


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A repository with a small suite and its adapter. The one test that the adapter does not skip fails."""
    for key in ("CI", "SKELLYSPECS_DIR", "PYTEST_ADDOPTS"):
        monkeypatch.delenv(key, raising=False)
    tree = tmp_path / "trees" / ("0" * 40)
    suite = tree / "small" / "tests" / "conformance"
    suite.mkdir(parents=True)
    tools = (rc.SPECS / "tools").as_posix()
    (tree / "pyproject.toml").write_text(f'[tool.pytest.ini_options]\npythonpath = ["{tools}"]\n', encoding="utf-8")
    (suite / "conftest.py").write_text("from conformance_suite import adapter\n", encoding="utf-8")
    (suite / "test_suite.py").write_text(SUITE, encoding="utf-8")
    root = tmp_path / "project"
    root.mkdir()
    (root / "pyproject.toml").write_text(
        f'[tool.skellyspecs]\nrepository = "{rc.SPECS.as_posix()}"\ncommit = "{"0" * 40}"\n\n'
        '[[tool.skellyspecs.suite]]\nname = "small"\npath = "small/tests/conformance"\n'
        'adapter = "fake_adapter"\nexpected = "expected.toml"\n',
        encoding="utf-8",
    )
    (root / "fake_adapter.py").write_text("def value():\n    return 2\n", encoding="utf-8")
    (root / "expected.toml").write_text(NO_OTHER + FAILING, encoding="utf-8")
    shutil.copy(rc.LAUNCHER, root / "test_skellyspecs.py")
    return root


def test_a_listed_failure_passes_and_an_unlisted_one_does_not(project: Path) -> None:
    assert rc.run(project, "small", project.parent / "trees") == []
    (project / "expected.toml").write_text(NO_OTHER, encoding="utf-8")
    assert rc.run(project, "small", project.parent / "trees")[0] == "test_value: fail, expected pass (no row)"


def test_a_broken_adapter_does_not_match_a_listed_failure_by_chance(project: Path) -> None:
    """An adapter without the function is skipped, not failed."""
    (project / "fake_adapter.py").write_text("", encoding="utf-8")
    assert rc.run(project, "small", project.parent / "trees")[0] == "test_value: skip, expected fail (a gap)"


def test_an_edited_launcher_is_a_difference(project: Path) -> None:
    launcher = project / "test_skellyspecs.py"
    launcher.write_text(launcher.read_text(encoding="utf-8") + "# edited\n", encoding="utf-8")
    assert "is not the launcher of the pinned commit" in rc.check_formats(project, launcher=launcher)[0]


def test_a_suite_that_does_not_run_is_a_difference(project: Path) -> None:
    text = (project / "pyproject.toml").read_text(encoding="utf-8")
    (project / "pyproject.toml").write_text(text + 'pytest_args = ["-k", "no_such_test"]\n', encoding="utf-8")
    assert "the suite did not run" in rc.run(project, "small", project.parent / "trees")[0]


def test_the_first_row_applies_and_each_row_is_used() -> None:
    rows = [
        {"test": "test_vector[a:*]", "outcome": "skip", "reason": "r"},
        {"test": "test_vector[*", "outcome": "pass", "reason": "r"},
        {"test": "test_gone", "outcome": "fail", "reason": "r"},
    ]
    found = {"test_vector[a:1]": "skip", "test_vector[b:1]": "pass", "test_other": "fail"}
    assert rc.differences(found, rows) == ["test_other: fail, expected pass (no row)", "test_gone: this row applies to no test"]


def test_a_row_needs_a_reason(tmp_path: Path) -> None:
    path = tmp_path / "expected.toml"
    path.write_text(FAILING.replace("a gap", " "), encoding="utf-8")
    with pytest.raises(ValueError, match="reason"):
        rc.expected_rows(path)


@pytest.mark.parametrize(("ci", "outcome"), [(None, "2 skipped"), ("true", "2 errors")])
def test_no_checkout_is_a_skip_on_a_developer_system_and_a_failure_in_ci(project: Path, ci: str | None, outcome: str) -> None:
    env = dict(os.environ, **({"CI": ci} if ci else {}))
    command = [sys.executable, "-m", "pytest", "test_skellyspecs.py", "-q", "-p", "no:cacheprovider", "--rootdir", str(project)]
    done = subprocess.run(command, cwd=project, env=env, capture_output=True, text=True, check=False)  # noqa: S603
    assert outcome in done.stdout, done.stdout + done.stderr


@pytest.mark.parametrize("module", ["model-sidecars", "tracker-pipelines"])
def test_each_suite_loads_with_the_modules_of_tools(module: str) -> None:
    """A rename in `tools/` must not break a suite: no repository runs the suites before it moves its pin."""
    pytest.importorskip("yaml")
    pytest.importorskip("numpy")  # the job spec-tools has it, and doc-checks does not
    command = [sys.executable, "-m", "pytest", f"{module}/tests/conformance", "--collect-only", "-q", "-p", "no:cacheprovider"]
    done = subprocess.run(command, cwd=rc.SPECS, capture_output=True, text=True, check=False)  # noqa: S603
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr


def test_a_suite_runs_from_its_own_pin(project: Path, tmp_path: Path) -> None:
    """Each suite runs from the tree of its commit. A suite with no commit runs from the default tree."""
    text = (project / "pyproject.toml").read_text(encoding="utf-8")
    old = "1" * 40
    (project / "pyproject.toml").write_text(text + f'commit = "{old}"\n', encoding="utf-8")
    trees = tmp_path / "other-trees"
    (trees / ("0" * 40)).mkdir(parents=True)
    suite = trees / old / "small" / "tests" / "conformance"
    suite.mkdir(parents=True)
    (trees / old / "pyproject.toml").write_text("[tool.pytest.ini_options]\n", encoding="utf-8")
    (suite / "test_old.py").write_text("def test_value_of_the_old_commit():\n    assert False\n", encoding="utf-8")
    (project / "expected.toml").write_text(FAILING, encoding="utf-8")
    assert rc.run(project, "small", trees) == []
    (project / "pyproject.toml").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="at the pin"):
        rc.run(project, "small", trees)


REGISTRY = {"rec": {"current": "3.0.0-alpha.1", "version": [{"version": "2.0.0"}], "major_follows": ["app"]}}


@pytest.mark.parametrize(
    ("app", "table", "fault"),
    [
        ("2.4.0", {"writes": "2.0.0", "reads": [2]}, None),
        ("5.0.0", {"writes": "2.0.0", "reads": [2]}, None),
        ("3.0.0a1", {"writes": "3.0.0-alpha.1", "reads": [2, 3]}, None),
        ("3.0.0a1", {"writes": "3.0.0-alpha.1", "reads": [3]}, None),
        ("3.0.0", {"writes": "3.0.0-alpha.1", "reads": [3]}, "a final release cannot write"),
        ("2.4.0", {"writes": "2.0.0", "reads": [2, 3]}, "needs version 3 of app"),
        ("3.0.0a1", {"writes": "3.0.0-alpha.1", "reads": [2]}, "does not read major 3"),
        ("5.0.0", {"reads": [2, 4]}, "no gap"),
        ("2.4.0", {"writes": "2.1.0"}, "does not give at a pinned commit"),
        ("2.4.0", {"writes": "2.0.0", "written_in": ["code.py"]}, "code.py does not hold 2.0.0"),
        ("v2024.09.1019", {"writes": "3.0.0-alpha.1"}, None),
        ("2.4.0", {}, "`writes` or `reads`"),
    ],
)
def test_the_declared_versions(tmp_path: Path, app: str, table: dict, fault: str | None) -> None:
    (tmp_path / "code.py").write_text('VERSION = "2.0.0-alpha.1"\n', encoding="utf-8")
    data = {"project": {"name": "app", "version": app}, "tool": {"skellyspecs": {"format": [{"id": "rec", **table}]}}}
    lines = fd.faults(tmp_path, data, [REGISTRY])
    assert (lines == []) if fault is None else (len(lines) == 1 and fault in lines[0]), lines


def test_a_newer_format_version_is_a_notice(project: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    text = (project / "pyproject.toml").read_text(encoding="utf-8")
    current = fd.registry(rc.SPECS)["model-sidecars"]["current"]
    declaration = f'\n[[tool.skellyspecs.format]]\nid = "model-sidecars"\nwrites = "{current}"\n'
    (project / "pyproject.toml").write_text(text + declaration, encoding="utf-8")
    newest = tmp_path / "formats.toml"
    newest.write_text('[[format]]\nid = "model-sidecars"\ncurrent = "9.0.0"\n', encoding="utf-8")
    assert rc.check_formats(project, newest=newest) == []
    assert "skellyspecs now gives 9.0.0" in capsys.readouterr().out
