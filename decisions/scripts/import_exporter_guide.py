#!/usr/bin/env python3
"""Copy the exporter guide of skellytracker into this repository (ADR-NRH7).

Usage::

    python decisions/scripts/import_exporter_guide.py SKELLYTRACKER_CHECKOUT COMMIT

The script reads ``specs/draft/exporter-guide/`` of COMMIT with ``git archive`` and writes
``exporter-guide/``. It first deletes that folder here, so a second run gives the same result.
It uses the link rules and the path-text rule of ``import_from_skellytracker.py``, with the guide
as a third folder. It then replaces the path text ``specs/draft/exporter-guide`` by
``exporter-guide`` in the files that the first import wrote: the two spec folders and the four
skills. A file of a proposal record and a decided entry keep their text. It prints the counts.

Standard library and the git CLI only.
"""

from __future__ import annotations

import collections
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import import_from_skellytracker as base

SOURCE, DEST = "specs/draft/exporter-guide", "exporter-guide"
TEXT = (*base.TEXT, ".toml")


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    base.FOLDERS[SOURCE] = DEST
    root = Path(__file__).resolve().parents[2]
    archive = subprocess.run(
        ["git", "-C", sys.argv[1], "archive", sys.argv[2], SOURCE], check=True, capture_output=True
    ).stdout
    shutil.rmtree(root / DEST, ignore_errors=True)
    counts: collections.Counter = collections.Counter()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            if not member.isfile():
                continue
            old = member.name
            assert old.endswith(TEXT), old
            text = tar.extractfile(member).read().decode("utf-8")
            if old.endswith(".md"):
                text = base.rewrite_links(old, text, counts)
            for source, dest in base.FOLDERS.items():
                counts["path text"] += text.count(source)
                text = text.replace(source, dest)
            target = root / base.new_path(old)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(text.encode("utf-8"))
            counts["guide file"] += 1
    ported = ["model-sidecars", "tracker-pipelines", *(f".claude/skills/{name}" for name in base.MOVED_SKILLS)]
    for folder in ported:
        for path in sorted((root / folder).rglob("*")):
            name = path.relative_to(root).as_posix()
            if not path.is_file() or not name.endswith(TEXT) or base.is_record(name) or base.is_decided(name):
                continue
            text = path.read_bytes().decode("utf-8")
            if SOURCE in text:
                counts["path text in a file of the first import"] += text.count(SOURCE)
                path.write_bytes(text.replace(SOURCE, DEST).encode("utf-8"))
    for key in sorted(counts):
        print(f"{counts[key]:5d} {key}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
