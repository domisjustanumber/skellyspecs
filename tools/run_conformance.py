#!/usr/bin/env python3
"""Run one conformance suite, or the format check, against an implementing repository (implementer-guide.md).

    python tools/run_conformance.py --project ROOT [--trees FOLDER] SUITE
    python tools/run_conformance.py --project ROOT [--trees FOLDER] [--newest FILE] [--launcher FILE]

The launcher of the repository starts this tool from an export of the pinned skellyspecs commit, with
the Python of the repository. The tool reads the suite SUITE of `[tool.skellyspecs]` in
`ROOT/pyproject.toml`, and runs its tests with the adapter that the suite names. Then it compares the
outcome of each test with the expected results. It exits 1 and names each difference:

- A test with no row must pass.
- A test with a row must have the outcome of its row: `pass`, `fail` or `skip`. The first row whose
  `test` matches the name of the test applies. `*` matches any text.
- Each row must apply to one test or more, and must give a reason.

With no suite, it checks the format versions that the repository declares (`format_declarations.py`).
A line that starts with `notice: ` is not a failure. With `--launcher`, the file must have the text of
`tools/conformance_launcher.py`. `--newest` names a newer `formats.toml`, for the notices only.

`FOLDER/<commit>` holds the skellyspecs files of each pinned commit. A suite runs from the tree of its
own `commit`, else from the tree of the default commit. With no `--trees`, each suite runs from the
tree of this tool, for a test of a spec change before its commit.
Standard library only. The Python of the repository must have pytest.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import tomllib
import xml.etree.ElementTree as ET
from pathlib import Path

import format_declarations

SPECS = Path(__file__).resolve().parents[1]
LAUNCHER = SPECS / "tools" / "conformance_launcher.py"
OUTCOMES = ("pass", "fail", "skip")
SUITE_KEYS = {"name", "path", "adapter", "commit", "expected", "pytest_args"}


def load(project: Path) -> dict:
    return tomllib.loads((project / "pyproject.toml").read_text(encoding="utf-8"))


def pinned_trees(table: dict, folder: Path | None) -> dict[str, Path]:
    """The skellyspecs tree of each pinned commit. The default commit is the first."""
    commits = dict.fromkeys([table["commit"], *(suite["commit"] for suite in table["suite"] if "commit" in suite)])
    return {commit: folder / commit if folder else SPECS for commit in commits}


def suite_table(table: dict, name: str) -> dict:
    found = [suite for suite in table["suite"] if suite.get("name") == name]
    if len(found) != 1:
        raise ValueError(f"pyproject.toml has {len(found)} suites with the name {name!r}")
    suite = found[0]
    if unknown := set(suite) - SUITE_KEYS:
        raise ValueError(f"suite {name}: unknown keys {sorted(unknown)}")
    if missing := {"path", "adapter"} - set(suite):
        raise ValueError(f"suite {name}: no {sorted(missing)}")
    return suite


def expected_rows(path: Path) -> list[dict]:
    rows = tomllib.loads(path.read_text(encoding="utf-8")).get("result", [])
    for row in rows:
        if set(row) != {"test", "outcome", "reason"} or row["outcome"] not in OUTCOMES or not row["reason"].strip():
            raise ValueError(f"{path.name}: a row needs `test`, `outcome` ({', '.join(OUTCOMES)}) and `reason`: {row}")
    return rows


def outcomes(junit: Path) -> dict[str, str]:
    """The outcome of each test. A test with an error in its setup or its teardown is `fail`."""
    found: dict[str, str] = {}
    owner: dict[str, str] = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        name, tags = case.get("name", ""), {child.tag for child in case}
        if owner.setdefault(name, case.get("classname", "")) != case.get("classname", ""):
            raise ValueError(f"two test files of the suite have a test {name}")
        outcome = "fail" if tags & {"failure", "error"} else "skip" if "skipped" in tags else "pass"
        found[name] = "fail" if "fail" in (outcome, found.get(name)) else outcome
    return found


def differences(found: dict[str, str], rows: list[dict]) -> list[str]:
    patterns = [re.compile(".*".join(map(re.escape, row["test"].split("*"))), re.DOTALL) for row in rows]
    lines, used = [], set()
    for name, outcome in found.items():
        index = next((i for i, pattern in enumerate(patterns) if pattern.fullmatch(name)), None)
        used.add(index)
        want, reason = ("pass", "no row") if index is None else (rows[index]["outcome"], rows[index]["reason"])
        if outcome != want:
            lines.append(f"{name}: {outcome}, expected {want} ({reason})")
    lines += [f"{row['test']}: this row applies to no test" for i, row in enumerate(rows) if i not in used]
    return lines


def check_formats(project: Path, trees_folder: Path | None = None, newest: Path | None = None, launcher: Path | None = None) -> list[str]:
    """Check the launcher and the declared format versions. Return the faults."""
    if launcher is not None and launcher.read_text(encoding="utf-8") != LAUNCHER.read_text(encoding="utf-8"):
        return [f"{launcher.name} is not the launcher of the pinned commit: copy tools/conformance_launcher.py of skellyspecs to it"]
    data = load(project)
    trees = pinned_trees(data["tool"]["skellyspecs"], trees_folder)
    registries = [format_declarations.registry(tree) for tree in trees.values()]
    for line in format_declarations.notices(data, trees, format_declarations.registry(newest.parent) if newest else registries[0]):
        print(f"notice: {line}")
    return format_declarations.faults(project, data, registries)


def run(project: Path, name: str, trees_folder: Path | None = None) -> list[str]:
    """Run the suite. Return the differences."""
    table = load(project)["tool"]["skellyspecs"]
    suite = suite_table(table, name)
    specs = pinned_trees(table, trees_folder)[suite.get("commit", table["commit"])]
    if not (specs / suite["path"]).is_dir():
        raise ValueError(f"suite {name}: skellyspecs has no folder {suite['path']} at the pin")
    rows = expected_rows(project / suite["expected"]) if "expected" in suite else []
    path = os.pathsep.join(filter(None, [str(project), os.environ.get("PYTHONPATH")]))
    env = dict(os.environ, SKELLYSPECS_ADAPTER=suite["adapter"], PYTHONPATH=path)
    for key in ("PYTEST_ADDOPTS", "PYTEST_XDIST_WORKER"):  # the options of the outer run are not for this run
        env.pop(key, None)
    with tempfile.TemporaryDirectory() as folder:
        junit = Path(folder) / "results.xml"
        command = [sys.executable, "-m", "pytest", suite["path"], "-q", "-p", "no:cacheprovider", "--rootdir", str(specs),
                   "-c", str(specs / "pyproject.toml"), f"--junitxml={junit}", "-o", "junit_family=xunit2", "--tb=short", "--disable-warnings",
                   *suite.get("pytest_args", [])]
        done = subprocess.run(command, cwd=specs, env=env, capture_output=True, text=True, encoding="utf-8",  # noqa: S603
                              errors="replace", check=False)
        found = outcomes(junit) if junit.is_file() else {}
    output = f"{done.stdout[-6000:]}\n{done.stderr[-3000:]}"
    if done.returncode not in (0, 1) or not found:
        return [f"the suite did not run (pytest exit status {done.returncode}):\n{output}"]
    lines = differences(found, rows)
    print(f"{name}: " + ", ".join(f"{list(found.values()).count(outcome)} {outcome}" for outcome in OUTCOMES))
    return [*lines, output] if lines else []


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("suite", nargs="?")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--trees", type=Path)
    parser.add_argument("--newest", type=Path)
    parser.add_argument("--launcher", type=Path)
    args = parser.parse_args(argv)
    try:
        project = args.project.resolve()
        if args.suite:
            lines = run(project, args.suite, args.trees)
        else:
            lines = check_formats(project, args.trees, args.newest, args.launcher)
    except (OSError, KeyError, ValueError) as error:
        lines = [f"{type(error).__name__}: {error}"]
    print("\n".join(lines))
    return 1 if lines else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
