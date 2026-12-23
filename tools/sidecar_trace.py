#!/usr/bin/env python3
"""Trace the sections of the sidecar spec to models, code, tests and vectors.

The section files of ``model-sidecars/`` carry front matter. Its ``selectors`` say which sidecars a
section applies to. Its ``implemented_by``, ``tests`` and ``vectors`` say what implements and checks
the section. This tool joins that front matter with the sidecars that exist.

Commands::

    uv run --group specs python tools/sidecar_trace.py matrix [--check]
    uv run --group specs python tools/sidecar_trace.py impact GIT_RANGE
    uv run --group specs python tools/sidecar_trace.py examples --exporters-root DIR

This file holds the command line. ``sidecar_sections.py`` reads the section files, ``sidecar_matrix.py``
scans the sidecars and makes the matrix, ``sidecar_impact.py`` and ``sidecar_compare.py`` hold the
other two commands, and ``sidecar_resolve.py`` resolves each ``$ref``.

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
on both sides and compares the parsed YAML, so comments
and ``$ref`` fragments do not count. When the exporter's copy does not resolve, the tool compares
it as written and says so. It prints to stdout only. CI does not run it: CI has no exporter
checkouts.

**Front matter.** ``FrontMatter`` gives the schema of the front matter. It checks each section file
when the tool loads the sections. ``implemented_by`` names one function for each step of the
section, as ``path::Symbol`` or ``missing``. A ``missing`` step is in the backlog of
``TRACEABILITY.md``. The section has an "Inverse" heading exactly when it has the ``inverse`` step.
Normalization and interpolation have no inverse, so they have no ``inverse`` step and no entry in
the backlog for it.

**Scan.** The tool scans ``model-sidecars/examples/``, with that folder as the sidecar root. It does not
read the sidecars that a package ships. A YAML file is a sidecar when its top level has
``schema_version`` and a ``model_id`` equal to its file name without the extension. The tool skips
every other YAML file. It resolves each sidecar and checks the hash of each ``$ref``. The key of a
sidecar is ``<model_id>@<source>``: ``source.name`` when the sidecar has it, else the ``source`` of
the example in ``inventory.yaml``. Every example holds ``source.name`` now, and no inventory entry
has a ``source``, so the examples of this repo do not use the last fallback. The tool keeps it for an
example without ``source``. Then the tool normalizes the resolved sidecar with ``sidecar_normalize``
and matches the section selectors against it. ``sidecar_normalize`` is the lead copy
``model-sidecars/reference/sidecar_normalize.py``, which the tool loads by its path.

The tool resolves and matches. It does not validate sidecars.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sidecar_compare import compare_examples, format_examples
from sidecar_impact import format_impact, impact
from sidecar_matrix import traceability_is_current, write_traceability
from sidecar_sections import REPO_ROOT, TraceError


def main(argv: list[str] | None = None) -> int:
    """Run one command."""
    parser = argparse.ArgumentParser(
        prog="sidecar_trace.py",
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
    try:
        if args.command == "matrix":
            if args.check:
                if traceability_is_current():
                    print("TRACEABILITY.md is current")
                    return 0
                print(
                    "TRACEABILITY.md is not current; run: uv run --group specs python tools/sidecar_trace.py matrix",
                    file=sys.stderr,
                )
                return 1
            print(f"wrote {write_traceability().relative_to(REPO_ROOT).as_posix()}")
            return 0
        if args.command == "impact":
            changed, affected = impact(args.git_range)
            print(format_impact(args.git_range, changed, affected), end="")
            return 0
        if not args.exporters_root.is_dir():
            print(f"not a folder: {args.exporters_root}", file=sys.stderr)
            return 2
        print(format_examples(compare_examples(REPO_ROOT, args.exporters_root)), end="")
        return 0
    except TraceError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
