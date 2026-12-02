#!/usr/bin/env python3
"""Copy the two spec folders of skellytracker into this repository and rewrite their links (ADR-YYP7 item 7).

Usage::

    python decisions/scripts/import_from_skellytracker.py SKELLYTRACKER_CHECKOUT COMMIT
    python decisions/scripts/import_from_skellytracker.py SKELLYTRACKER_CHECKOUT COMMIT skills

With ``skills``, the script writes only the port of the four skills of ``MOVED_SKILLS`` in
``.claude/skills/``, with the same rules. Without it, the script reads the files of COMMIT with ``git archive``. It writes ``model-sidecars/`` (from
``specs/model-sidecar/``) and ``tracker-pipelines/`` (from ``specs/pipeline/``). It first deletes
these two folders here, so a second run gives the same result. It prints the counts of each rule.

Rules:

- A file of a proposal record (``proposals/<slug>/...``) is a byte copy.
- In each other file, the path text ``specs/model-sidecar`` becomes ``model-sidecars`` and
  ``specs/pipeline`` becomes ``tracker-pipelines``. A decided entry (a file in
  ``decisions/entries/`` or ``decisions/scripts/``) keeps its path text.
- A relative Markdown link to a file that has a place here gets the new relative path: a file of
  the two folders, ``AGENTS.md``, the three files of the root log, a tool of ``HERE_TOOLS`` and a
  skill of ``HERE_SKILLS``.
- A link to an entry of the skellytracker root log becomes the plain text
  ``skellytracker ADR-<ID>``.
- Each other link that leaves the two folders becomes its text and the path from the skellytracker
  root as code text.
- A decided entry with a changed link gets one ``_Edited`` line with the kind ``link repair``.

Standard library and the git CLI only.
"""

from __future__ import annotations

import collections
import io
import posixpath
import re
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

FOLDERS = {"specs/model-sidecar": "model-sidecars", "specs/pipeline": "tracker-pipelines"}
HERE_FILES = ("AGENTS.md", "decisions/README.md", "decisions/open-work.md", "decisions/template.md")
HERE_TOOLS = ("tools/intake_bundle.py",)
MOVED_SKILLS = ("author-sidecar", "propose-sidecar-change", "change-sidecar-spec", "change-pipeline-spec")
HERE_SKILLS = (*MOVED_SKILLS, "change-decision-log", "commit-files")
ROOT_ENTRY = re.compile(r"^decisions/entries/([0-9A-Za-z]{4})-[^/]+\.md$")
LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(([^)\s]+)\)")
EDITED = "_Edited 2026-12-02 (commit to main): link repair._"
TEXT = (".md", ".py", ".sh", ".txt", ".yaml", ".json")


def new_path(old: str) -> str | None:
    """The path here of a skellytracker path, or None when the file has no place here."""
    for source, dest in FOLDERS.items():
        if old == source or old.startswith(source + "/"):
            return dest + old[len(source):]
    if old in HERE_FILES or old in HERE_TOOLS:
        return old
    parts = old.split("/")
    if old.startswith(".claude/skills/") and len(parts) > 3 and parts[2] in HERE_SKILLS:
        return old
    return None


def is_record(old: str) -> bool:
    """True for a file in a folder of a proposal record: a frozen byte copy."""
    parts = old.split("/")
    return "proposals" in parts and len(parts) > parts.index("proposals") + 2


def is_decided(old: str) -> bool:
    return "/decisions/entries/" in old or "/decisions/scripts/" in old


def rewrite_links(old: str, text: str, counts: collections.Counter) -> str:
    here = posixpath.dirname(new_path(old))

    def one(match: re.Match) -> str:
        label, target = match.group(1), match.group(2)
        if re.match(r"[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            return match.group(0)
        path, _, anchor = target.partition("#")
        dest = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        moved = new_path(dest)
        if moved is not None:
            relative = posixpath.relpath(moved, here) + ("/" if path.endswith("/") else "")
            if relative == path:
                return match.group(0)
            counts["link to a new relative path"] += 1
            return f"[{label}]({relative}{'#' + anchor if anchor else ''})"
        entry = ROOT_ENTRY.match(dest)
        if entry:
            counts["root-log link to plain text"] += 1
            cite = f"skellytracker ADR-{entry.group(1).upper()}"
            bare = label.strip("`").removeprefix("ADR-").upper()
            return cite if bare == entry.group(1).upper() else f"{label} ({cite})"
        counts["other link to code text"] += 1
        plain = label.strip("`")
        return f"`{dest}`" if dest.endswith(plain) else f"{label} (`{dest}` of skellytracker)"

    return LINK.sub(one, text)


def main() -> int:
    if len(sys.argv) not in (3, 4) or sys.argv[3:] not in ([], ["skills"]):
        print(__doc__)
        return 2
    checkout, commit = sys.argv[1], sys.argv[2]
    skills = [f".claude/skills/{name}" for name in MOVED_SKILLS]
    sources = skills if sys.argv[3:] else list(FOLDERS)
    root = Path(__file__).resolve().parents[2]
    archive = subprocess.run(
        ["git", "-C", checkout, "archive", commit, *sources], check=True, capture_output=True
    ).stdout
    for dest in skills if sys.argv[3:] else FOLDERS.values():
        shutil.rmtree(root / dest, ignore_errors=True)
    counts: collections.Counter = collections.Counter()
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            if not member.isfile():
                continue
            old = member.name
            data = tar.extractfile(member).read()
            if is_record(old):
                counts["record file, byte copy"] += 1
            elif old.endswith(TEXT):
                text = data.decode("utf-8")
                if old.endswith(".md"):
                    linked = rewrite_links(old, text, counts)
                    if linked != text and is_decided(old):
                        linked = linked.rstrip("\n") + ("\n" if EDITED_BEFORE.search(linked) else "\n\n") + EDITED + "\n"
                        counts["decided entry with a link repair"] += 1
                    text = linked
                if not is_decided(old):
                    for source, dest in FOLDERS.items():
                        counts["path text"] += text.count(source)
                        text = text.replace(source, dest)
                data = text.encode("utf-8")
                counts["text file"] += 1
            else:
                counts["other file, byte copy"] += 1
            target = root / new_path(old)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
    for key in sorted(counts):
        print(f"{counts[key]:5d} {key}")
    return 0


EDITED_BEFORE = re.compile(r"^_Edited [^\n]*\._\s*\Z", re.MULTILINE)

if __name__ == "__main__":
    raise SystemExit(main())
