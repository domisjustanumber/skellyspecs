#!/usr/bin/env python3
r"""List each fixed token of a reworded Markdown file whose count changed since a git revision.

Usage, from a folder that holds the files::

    uv run python tools/check_ste_tokens.py REV FILE...

A fixed token is one of these: the front matter, a code block, a heading, a rule ID with its place in
the file, a link, a code span, a table row, a comparison operator, and a number or a word with a digit
(``-90``, ``416x416``, ``10ms``, ``1e-5``, ``float32``). A table row is without the cell of its last
column when that column holds prose (``PROSE``). The tool does not read a setext heading, an indented
code block or a table row with no first pipe.

The exit status is 1 when a file has a change. A person reads the list and approves each change.
"""

import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

PROSE = {"description", "meaning", "rule", "semantics", "purpose", "reason", "contents", "typical use", "change"}
# The order counts: the tool removes each match of a kind of BLANKED from the text before the next kind.
KINDS = {
    "front matter": re.compile(r"\A---\n.*?\n---$", re.M | re.S),
    "code block": re.compile(r"^[ \t]*(`{3,}|~{3,})[^`\n]*\n.*?^[ \t]*\1[`~]*[ \t]*$", re.M | re.S),
    "heading": re.compile(r"^#{1,6} .*", re.M),
    "rule": re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+(?:\[[ xX]\][ \t]+)?`V-[^`]+`", re.M),
    "link": re.compile(
        r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\((?:[^()\s]|\([^()\s]*\))*(?:\s\"[^\"]*\")?\)|^\[[^\]]+\]: *\S+|<[a-z]+:[^>\s]+>", re.M
    ),
    "code span": re.compile(r"(?<!`)(`+)(?!`)(?:(?!\n\n).)+?(?<!`)\1(?!`)", re.S),
    "operator": re.compile(r"(?<=[ \w)])(?:[<>=!]=|[<>=≤≥≠±])(?=[\s\w(.-])"),
    "number": re.compile(r"(?:(?<![\w)])[-+−])?(?<![\w.])\w*\d(?:[\w.,×%°/:-]*[\w%°])?"),
}
BLANKED = {"front matter", "code block", "code span"}


def table_rows(text: str) -> list[str]:
    """Return each table row without its delimiter row and without the prose cell of its last column."""
    found, header = [], True
    keep = None
    for line in text.split("\n"):
        if not line.lstrip().startswith("|"):
            header = True
            continue
        cells = [cell.strip() for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if header:
            found.append(" | ".join(cells))
            keep = len(cells) - 1 if cells[-1].lower() in PROSE else None
            header = False
        elif not set(line) <= set("|:- \t"):
            found.append(" | ".join(cells[:keep]))
    return found


def tokens(text: str) -> Counter[tuple[str, str]]:
    text = text.removeprefix("\ufeff").replace("\r\n", "\n")
    found: Counter[tuple[str, str]] = Counter()
    for kind, pattern in KINDS.items():
        if kind == "heading":  # the code blocks are out of the text
            found.update(("table row", row) for row in table_rows(text))
        if kind == "operator":  # not the numbers of a link target or a rule ID
            text = re.sub(r"\]\([^)\s]*|<?\bhttps?://\S+|\bV-[\w.-]+", "]", text)
        matches = [m[0] if kind in ("front matter", "code block") else " ".join(m[0].split()) for m in pattern.finditer(text)]
        if kind == "rule":
            matches = [f"{place}. {match}" for place, match in enumerate(matches, 1)]
        found.update((kind, match) for match in matches)
        if kind in BLANKED:
            text = pattern.sub(" ", text)
    return found


def changes(old: str, new: str) -> list[tuple[str, str, int, int]]:
    """Return (kind, token, count before, count after) of each token whose count changed."""
    before, after = tokens(old), tokens(new)
    return [(*key, before[key], after[key]) for key in sorted(before.keys() | after.keys()) if before[key] != after[key]]


def main(revision: str, *files: str) -> int:
    status = 0
    for name in files:
        command = ["git", "show", f"{revision}:./{Path(name).as_posix()}"]
        old = subprocess.run(command, stdout=subprocess.PIPE, check=True).stdout.decode("utf-8")  # noqa: S603
        for kind, token, before, after in changes(old, Path(name).read_text(encoding="utf-8")):
            status = 1
            print(f"{name}: {kind} {token!r}: {before} -> {after}")
    return status


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit("usage: check_ste_tokens.py REV FILE...")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(*sys.argv[1:]))
