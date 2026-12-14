#!/usr/bin/env python3
"""Copy the report format of skellycertify into ``certify-reports/`` and rewrite its links (ADR-6V2R).

Usage::

    python decisions/scripts/import_from_skellycertify.py SKELLYCERTIFY_CHECKOUT COMMIT

The script reads the files of COMMIT with ``git show``. It writes ``certify-reports/report-format.md``,
the entries of ``MOVED_ENTRIES`` in ``certify-reports/decisions/entries/``, and the files
``historical.md`` and ``open-work.md`` of ``certify-reports/decisions/``. It first deletes these
files here, so a second run gives the same result. It prints the counts of each rule.

Rules:

- ``report-format.md`` and each entry of ``MOVED_ENTRIES`` move. The entries of ``STAYING_ENTRIES``
  (the decision log, the relay and the repository of skellycertify) stay in skellycertify.
- A relative Markdown link to a moved file gets its new relative path. A link to the index or the
  template of the skellycertify log goes to the root log of this repository, and a link to its
  ``open-work.md`` goes to the open work of the new log.
- A link to an entry of ``STAYING_ENTRIES`` becomes the plain text ``skellycertify ADR-<ID>``.
- Each other relative link becomes its text and the path from the skellycertify root as code text,
  for example ``the relay (skellycertify `relay/README.md#the-issue`)``. In a status (the
  ``**Status:**`` paragraph of an entry and a row of the historical index), it becomes one code span,
  for example ```skellycertify/relay/README.md#the-issue```, because a status holds only links and
  code spans.
- A decided entry with a changed link gets one ``_Edited`` line with the kind ``link repair``.
- The historical index takes the rows of the moved entries. The open work takes each item whose
  title does not start with a prefix of ``STAYING_WORK``, and the section "Requests from packages".

Standard library and the git CLI only.
"""

from __future__ import annotations

import collections
import posixpath
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = "certify-reports"
STAYING_ENTRIES = ("0001", "6ARW", "MM1F", "TK35", "E6PB")
STAYING_WORK = ("The first real certify report", "The relay:")
LOG_FILES = {
    "decisions/README.md": "decisions/README.md",
    "decisions/template.md": "decisions/template.md",
    "decisions/open-work.md": f"{DEST}/decisions/open-work.md",
    "decisions/historical.md": f"{DEST}/decisions/historical.md",
}
LINK = re.compile(r"(?<!!)\[((?:[^\[\]]|\[[^\[\]]*\])*)\]\(([^)\s]+)\)")
ENTRY = re.compile(r"^decisions/entries/([0-9A-Za-z]{4})-[^/]+\.md$")
EDITED = "_Edited 2026-12-11 (this PR): link repair._"


def git_show(checkout: Path, commit: str, path: str) -> str:
    return subprocess.run(
        ["git", "-C", str(checkout), "show", f"{commit}:{path}"],
        check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout


def entry_files(checkout: Path, commit: str) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(checkout), "ls-tree", "--name-only", commit, "decisions/entries/"],
        check=True, capture_output=True, text=True,
    ).stdout
    return sorted(line for line in out.splitlines() if line.endswith(".md"))


def moved_map(entries: list[str]) -> dict[str, str]:
    moved = {"report-format.md": f"{DEST}/report-format.md"}
    for path in entries:
        match = ENTRY.match(path)
        if match and match.group(1) not in STAYING_ENTRIES:
            moved[path] = f"{DEST}/{path}"
    return moved


def rewrite(text: str, old: str, new: str, moved: dict[str, str], counts: collections.Counter) -> str:
    """Rewrite the relative links of ``text``, a file at ``old`` in skellycertify and ``new`` here."""
    status_file = old == "decisions/historical.md"
    parts = text.split("\n\n")
    return "\n\n".join(
        rewrite_part(part, old, new, moved, counts, status_file or part.startswith("**Status:**"))
        for part in parts
    )


def rewrite_part(
    text: str, old: str, new: str, moved: dict[str, str], counts: collections.Counter, status: bool
) -> str:
    """Rewrite the relative links of one paragraph. ``status`` is true in a status."""

    def one(match: re.Match[str]) -> str:
        label, target = match.group(1), match.group(2)
        if target.startswith(("http://", "https://", "#", "mailto:")):
            return match.group(0)
        path, _, anchor = target.partition("#")
        source = posixpath.normpath(posixpath.join(posixpath.dirname(old), path))
        suffix = f"#{anchor}" if anchor else ""
        here = moved.get(source) or LOG_FILES.get(source)
        if here:
            rel = posixpath.relpath(here, posixpath.dirname(new))
            if rel + suffix == target:
                counts["link kept"] += 1
                return match.group(0)
            counts["link with a new relative path"] += 1
            return f"[{label}]({rel}{suffix})"
        entry = ENTRY.match(source)
        if entry:
            counts["link to a staying entry as plain text"] += 1
            return f"skellycertify ADR-{entry.group(1)}"
        counts["link as code text"] += 1
        if status:
            return f"`skellycertify/{source}{suffix}`"
        if label.strip("`") in (source, posixpath.basename(source)):
            return f"skellycertify `{source}{suffix}`"
        return f"{label} (skellycertify `{source}{suffix}`)"

    return LINK.sub(one, text)


OPEN_WORK_INTRO = (
    "# Open work of the certify report format\n\n"
    "This file holds the open work of the [decision log](README.md) of the certify report format.\n"
    "Read the items that apply to your task. Delete an item when its work is done. The PR that\n"
    "closes an item records the result. The open work of the relay stays in skellycertify.\n\n"
)
HISTORICAL_INTRO = (
    "# Decision log of the certify report format: historical entries\n\n"
    "These entries are `rejected`, `superseded by XXXX`, `absorbed into <path>#<anchor>`,\n"
    "`evidence; used by XXXX`, `evidence; replaced by XXXX` or `done`. They are not in the read path.\n"
    "Read an entry here only to find the reason for a decision. The [index](README.md) has the\n"
    "Active and Proposed entries. The [Rules](../../decisions/README.md#rules) are in the root log.\n\n"
    "### Historical\n\n"
    "| # | Decision | Status |\n"
    "|---|----------|--------|\n"
)


def open_work(text: str) -> str:
    """The open work items of the report format, from the open work of skellycertify."""
    head, _, requests = text.partition("\n## Requests from packages\n")
    lines = head.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("- **"))
    items, current = [], []
    for line in lines[start:]:
        if line.startswith("- **") and current:
            items.append(current)
            current = []
        current.append(line)
    if current:
        items.append(current)
    kept = [
        "\n".join(item).rstrip() for item in items
        if not item[0][len("- **"):].startswith(STAYING_WORK)
    ]
    return "\n".join(kept) + "\n\n## Requests from packages\n" + requests


def historical(text: str, moved_ids: set[str]) -> str:
    rows = [
        line for line in text.splitlines()
        if (m := re.match(r"^\| \[([0-9A-Za-z]{4})\]", line)) and m.group(1) in moved_ids
    ]
    return "\n".join(rows) + "\n"


def main(checkout: Path, commit: str) -> None:
    counts: collections.Counter = collections.Counter()
    entries = entry_files(checkout, commit)
    moved = moved_map(entries)
    moved_ids = {ENTRY.match(p).group(1) for p in moved if ENTRY.match(p)}
    shutil.rmtree(ROOT / DEST / "decisions" / "entries", ignore_errors=True)
    for old, new in moved.items():
        text = git_show(checkout, commit, old)
        out = rewrite(text, old, new, moved, counts)
        decided = "**Status:** proposed" not in text
        if ENTRY.match(old) and decided and out != text:
            out = out.rstrip("\n") + "\n\n" + EDITED + "\n"
            counts["decided entry with a link repair"] += 1
        target = ROOT / new
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(out, encoding="utf-8", newline="\n")
        counts["file moved"] += 1
    for old, build, intro in (
        ("decisions/historical.md", lambda t: historical(t, moved_ids), HISTORICAL_INTRO),
        ("decisions/open-work.md", open_work, OPEN_WORK_INTRO),
    ):
        new = LOG_FILES[old]
        text = rewrite(build(git_show(checkout, commit, old)), old, new, moved, counts)
        (ROOT / new).write_text(intro + text, encoding="utf-8", newline="\n")
    for rule, count in sorted(counts.items()):
        print(f"{count:4d} {rule}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]), sys.argv[2])
