"""No Python file of this repository imports a package of another repository.

The rule is in section 4 of the root `AGENTS.md`. It applies to each tracked `.py` file: a tool, a
test and a reference module. It does not apply to a script of a decision log: a script is a record
of its entry and does not change. The rule applies to an import inside a function too, and to
`import_module`, `__import__` or `pytest.importorskip` with a literal name.

A call with no literal name cannot be checked by its name. `DYNAMIC` is the reviewed list of the
functions that make such a call:

- `load_reference` and `_load_normalizer` load a reference module of this repository, or a file
  that the caller gives.
- `tools/make_golden.py` imports the modules of `tools/goldgen/`.
- `tools/conformance_suite.py` and the conformance tests of `recording-files/` import the adapter that the environment variable
  `SKELLYSPECS_ADAPTER` names, and the other Parquet readers of the dependency group
  `conformance`. An implementation runs these tests against its own adapter.

`reference_problems` of `tools/intake_bundle.py` reads a reference module with `ast` only. It makes
no such call. A new call needs a review, and then a new item in the list.
"""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FOREIGN = {"skellytracker", "skellycam", "skellysync", "freemocap", "skellyforge", "skelly_blender"}
DYNAMIC_CALLS = {"import_module", "__import__", "importorskip", "spec_from_file_location", "run_path", "run_module"}
DYNAMIC = {
    ("tools/make_vectors.py", "load_reference"),
    ("tools/sidecar_trace.py", "_load_normalizer"),
    ("tools/make_golden.py", "<module>"),
    ("tools/conformance_suite.py", "__init__"),
    ("recording-files/tests/conformance/conftest.py", "__getattr__"),
    ("recording-files/tests/conformance/test_s16_parquet.py", "test_sft_747_other_parquet_readers"),
}


def _imports(path: Path) -> tuple[set[str], set[tuple[str, str]]]:
    """Return the imported names of `path`, and (file, function) for each dynamic call with no literal name."""
    names: set[str] = set()
    dynamic: set[tuple[str, str]] = set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    functions = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.add(node.module or "")
        elif isinstance(node, ast.Call):
            callee = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if callee not in DYNAMIC_CALLS:
                continue
            if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                names.add(node.args[0].value)
                if callee != "spec_from_file_location":
                    continue  # an import of a named module, not a load of a file
            owner = min(
                (f for f in functions if f.lineno <= node.lineno <= (f.end_lineno or f.lineno)),
                key=lambda f: (f.end_lineno or f.lineno) - f.lineno,
                default=None,
            )
            dynamic.add((path.relative_to(REPO).as_posix(), owner.name if owner else "<module>"))
    return names, dynamic


def test_no_file_imports_a_package_of_another_repository() -> None:
    listed = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split()
    assert "tools/intake_bundle.py" in listed
    found: list[str] = []
    dynamic: set[tuple[str, str]] = set()
    for name in listed:
        if "decisions/scripts/" in name or not (REPO / name).is_file():
            continue
        names, calls = _imports(REPO / name)
        found += [f"{name}: {n}" for n in sorted(names) if n.split(".")[0] in FOREIGN]
        dynamic |= {c for c in calls if not c[0].startswith("tools/tests/")}
    assert found == []
    assert dynamic == DYNAMIC
