#!/usr/bin/env python3
"""Check a template file of the failure text of a certify report (certify-reports/failure-text.md).

Usage::

    python tools/check_certify_templates.py FILE [--codes CODE ...] [--codes-file PATH]

The tool checks the form of the template file (failure-text.md sections 2 and 3) and the text
rules of its sentences (section 5). ``--codes`` and ``--codes-file`` give the reason codes that the
package can write. The tool refuses each of them that has no entry. A codes file holds one code on
each line; an empty line and a line that starts with ``#`` are skipped.

Exit status: 0 when the file has no error, 1 when it has an error, 2 when a file cannot be read.

A package runs this tool in its CI at the skellyspecs commit that it pins. The functions
``check_file``, ``check_template``, ``load_failure_facts`` and ``load_banned_words`` are for the
tests of a package too. The tool uses only the standard library.
"""

from __future__ import annotations

import argparse
import re
import sys
import tomllib
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
MODULE = REPO_ROOT / "certify-reports"
BANNED_WORDS_FILE = MODULE / "tables" / "banned-words.toml"
FAILURE_FACTS_FILE = MODULE / "failure-facts.toml"

FORMAT_PREFIX = "skellycertify.templates/"
FORMAT_MAJOR = 1

PLACEHOLDERS = frozenset(
    {
        "package",
        "item_name",
        "other_item_name",
        "check_text",
        "os_name",
        "gpu_name",
        "controller_name",
        "failing_drivers",
        "passing_drivers",
        "newest_passing_driver",
    }
)

TOP_KEYS = {"format", "package", "names", "checks", "codes"}
RESULTS = {"fail", "not-run", "notice", "record-only"}
SENTENCE_KEYS = (
    ("summary",),
    ("affects", "all"),
    ("affects", "drivers"),
    ("fix", "none"),
    ("fix", "driver"),
    ("fix", "other"),
)
REQUIRED_FOR_FAIL = (("summary",), ("affects", "all"), ("fix", "none"))
ENTRY_KEYS = {"meaning", "results", "text", "team_note", "summary", "affects", "fix", "checks"}

MAX_WORDS = 20
PLACEHOLDER_WORDS = 3
MAX_SENTENCES = 3
MAX_TEXT = 200
MAX_NAME = 60

# The form of a reason code from format 1.13.0 (report-format.md 5.2, ADR-9BCA). The class name of
# an exception is the fact `error`, never a code, so it has no entry.
CODE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")
PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
PLACEHOLDER_RE = re.compile(r"\{([^{}]*)\}")
FORMAT_RE = re.compile(r"^skellycertify\.templates/(\d+)\.(\d+)\.(\d+)(?:-[0-9A-Za-z.-]+)?$")
EXTRA_CHARS = set(" .,:;_+=()'%/?·-")


def _allowed_char(ch: str, braces: bool) -> bool:
    if ch in EXTRA_CHARS or (braces and ch in "{}"):
        return True
    return unicodedata.category(ch)[0] in "LMN"


def load_banned_words(path: Path = BANNED_WORDS_FILE) -> dict[str, str]:
    """The banned words and phrases, in lower case, each with the text to use."""
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    return {str(k).lower(): str(v) for k, v in data["words"].items()}


def load_failure_facts(path: Path = FAILURE_FACTS_FILE) -> dict[str, str]:
    """The failure facts of report-format.md 5.9, each with its type."""
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    return {name: fact["type"] for name, fact in data["facts"].items()}


def _banned_pattern(word: str) -> re.Pattern[str]:
    # A word boundary on each side, where the word starts or ends with a letter or digit.
    start = r"(?<![\w])" if word[:1].isalnum() else ""
    end = r"(?![\w])" if word[-1:].isalnum() else ""
    return re.compile(start + re.escape(word) + end, re.IGNORECASE)


def split_sentences(value: str) -> list[str]:
    """The sentences of a value: each ends with a full stop that a space or the end follows."""
    parts = re.split(r"(?<=\.)\s+", value.strip())
    return [p for p in parts if p]


def count_words(sentence: str) -> int:
    """The words of a sentence. A placeholder counts as PLACEHOLDER_WORDS words."""
    count = 0
    for token in sentence.split():
        holders = PLACEHOLDER_RE.findall(token)
        rest = PLACEHOLDER_RE.sub("", token).strip(".,:;()'")
        count += PLACEHOLDER_WORDS * len(holders) + (1 if rest else 0)
    return count


def check_plain_text(value: str, where: str, banned: dict[str, str], braces: bool) -> list[str]:
    """Rules 4 and 5 of failure-text.md section 5 (and rule 6 when braces is False)."""
    errors: list[str] = []
    bad = sorted({ch for ch in value if not _allowed_char(ch, braces)})
    if bad:
        shown = " ".join(f"U+{ord(ch):04X}" for ch in bad)
        errors.append(f"{where}: characters that are not allowed: {shown}")
    lowered = value.lower()
    if "://" in lowered or "www." in lowered:
        errors.append(f"{where}: holds '://' or 'www.'")
    for word, use in banned.items():
        if _banned_pattern(word).search(value):
            errors.append(f"{where}: banned word '{word}' (use: {use})")
    return errors


def check_sentences(value: Any, where: str, banned: dict[str, str]) -> list[str]:
    """Rules 1 to 5 of failure-text.md section 5 for the value of a sentence key."""
    if not isinstance(value, str) or not value.strip():
        return [f"{where}: must be a text that is not empty"]
    errors = check_plain_text(value, where, banned, braces=True)
    if not value.rstrip().endswith("."):
        errors.append(f"{where}: must end with '.'")
    sentences = split_sentences(value)
    if len(sentences) > MAX_SENTENCES:
        errors.append(f"{where}: {len(sentences)} sentences, at most {MAX_SENTENCES}")
    for n, sentence in enumerate(sentences, 1):
        words = count_words(sentence)
        if words > MAX_WORDS:
            errors.append(f"{where}: sentence {n} has {words} words, at most {MAX_WORDS}")
    for name in PLACEHOLDER_RE.findall(value):
        if name not in PLACEHOLDERS:
            errors.append(f"{where}: unknown placeholder '{{{name}}}'")
    if PLACEHOLDER_RE.sub("", value).count("{") or PLACEHOLDER_RE.sub("", value).count("}"):
        errors.append(f"{where}: a brace that is not part of a placeholder")
    return errors


def _get(table: dict[str, Any], path: tuple[str, ...]) -> Any:
    value: Any = table
    for part in path:
        if not isinstance(value, dict) or part not in value:
            return None
        value = value[part]
    return value


def _check_sentence_tables(
    table: dict[str, Any], where: str, banned: dict[str, str], allowed_top: set[str]
) -> list[str]:
    errors: list[str] = []
    for key in ("affects", "fix"):
        sub = table.get(key)
        if sub is None:
            continue
        if not isinstance(sub, dict):
            errors.append(f"{where}.{key}: must be a table")
            continue
        names = {p[1] for p in SENTENCE_KEYS if p[0] == key}
        for extra in sorted(set(sub) - names):
            errors.append(f"{where}.{key}: unknown key '{extra}'")
    for extra in sorted(set(table) - allowed_top):
        errors.append(f"{where}: unknown key '{extra}'")
    for path in SENTENCE_KEYS:
        value = _get(table, path)
        if value is not None:
            errors.extend(check_sentences(value, f"{where}.{'.'.join(path)}", banned))
    return errors


def check_entry(code: str, entry: Any, checks: dict[str, Any], banned: dict[str, str]) -> list[str]:
    """Section 3 of failure-text.md for one entry."""
    where = f"codes.{code}"
    if not isinstance(entry, dict):
        return [f"{where}: must be a table"]
    errors: list[str] = []
    if not CODE_RE.match(code):
        errors.append(f"{where}: the code is not a reason code (lower case letters, digits, '-')")
    meaning = entry.get("meaning")
    if not isinstance(meaning, str) or not meaning.strip():
        errors.append(f"{where}.meaning: required")
    results = entry.get("results")
    if not isinstance(results, list) or not results or not set(results) <= RESULTS:
        errors.append(f"{where}.results: a list of one or more of {sorted(RESULTS)}")
        results = []
    has_text = "text" in entry
    team_note = entry.get("team_note")
    if has_text == (team_note is True):
        errors.append(f"{where}: give one of 'text' and 'team_note = true'")
    if "team_note" in entry and team_note is not True:
        errors.append(f"{where}.team_note: must be true when it is present")
    if has_text:
        text = entry["text"]
        if not isinstance(text, str) or not text.strip():
            errors.append(f"{where}.text: must be a text that is not empty")
        else:
            if len(text) > MAX_TEXT:
                errors.append(f"{where}.text: {len(text)} characters, at most {MAX_TEXT}")
            errors.extend(check_plain_text(text, f"{where}.text", banned, braces=False))
    if "fail" in results:
        for path in REQUIRED_FOR_FAIL:
            if _get(entry, path) is None:
                errors.append(f"{where}.{'.'.join(path)}: required for a code with the result fail")
    errors.extend(_check_sentence_tables(entry, where, banned, ENTRY_KEYS))
    overrides = entry.get("checks", {})
    if not isinstance(overrides, dict):
        errors.append(f"{where}.checks: must be a table")
    else:
        for name, sub in overrides.items():
            sub_where = f'{where}.checks."{name}"'
            if name not in checks:
                errors.append(f"{sub_where}: not a check name of the table 'checks'")
            if not isinstance(sub, dict) or not sub:
                errors.append(f"{sub_where}: must be a table with one or more sentence keys")
                continue
            errors.extend(_check_sentence_tables(sub, sub_where, banned, {"summary", "affects", "fix"}))
    return errors


def check_template(
    data: dict[str, Any], codes: list[str] | None = None, banned: dict[str, str] | None = None
) -> list[str]:
    """All the errors of a parsed template file. ``codes`` are codes that must have an entry."""
    banned = load_banned_words() if banned is None else banned
    errors: list[str] = []
    for extra in sorted(set(data) - TOP_KEYS):
        errors.append(f"unknown top-level key '{extra}'")
    for key in sorted(TOP_KEYS - set(data)):
        errors.append(f"missing top-level key '{key}'")
    fmt = data.get("format")
    match = FORMAT_RE.match(fmt) if isinstance(fmt, str) else None
    if fmt is not None and (match is None or int(match.group(1)) != FORMAT_MAJOR):
        errors.append(f"format: must be {FORMAT_PREFIX}{FORMAT_MAJOR}.<minor>.<patch>")
    package = data.get("package")
    if package is not None and (not isinstance(package, str) or not PACKAGE_RE.match(package)):
        errors.append("package: the distribution name of the package, in lower case")
    names = data.get("names", [])
    if not isinstance(names, list):
        errors.append("names: must be a list")
    else:
        for name in names:
            if not isinstance(name, str) or not name.strip() or len(name) > MAX_NAME:
                errors.append(f"names: '{name}' must be a text of 1 to {MAX_NAME} characters")
            else:
                errors.extend(check_plain_text(name, f"names: '{name}'", {}, braces=False))
        if len(set(names)) != len(names):
            errors.append("names: a name is in the list two times")
    checks = data.get("checks", {})
    if not isinstance(checks, dict):
        errors.append("checks: must be a table")
        checks = {}
    else:
        for name, text in checks.items():
            if not isinstance(text, str) or not text.strip() or len(text) > MAX_NAME:
                errors.append(f'checks."{name}": a text of 1 to {MAX_NAME} characters')
            else:
                errors.extend(check_plain_text(text, f'checks."{name}"', banned, braces=False))
    entries = data.get("codes", {})
    if not isinstance(entries, dict):
        errors.append("codes: must be a table")
        entries = {}
    for code, entry in entries.items():
        errors.extend(check_entry(code, entry, checks, banned))
    for code in codes or []:
        if code not in entries:
            errors.append(f"codes.{code}: the package can write this code, but it has no entry")
    return errors


def check_file(path: Path, codes: list[str] | None = None) -> list[str]:
    """All the errors of a template file. Raises OSError or tomllib.TOMLDecodeError."""
    with path.open("rb") as fh:
        data = tomllib.load(fh)
    return check_template(data, codes)


def read_codes_file(path: Path) -> list[str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.strip().startswith("#")]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("file", type=Path)
    parser.add_argument("--codes", nargs="*", default=[], help="codes that must have an entry")
    parser.add_argument("--codes-file", type=Path, help="a file with one code on each line")
    args = parser.parse_args(argv)
    codes = list(args.codes)
    try:
        if args.codes_file:
            codes += read_codes_file(args.codes_file)
        errors = check_file(args.file, codes)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"{args.file}: cannot read: {exc}", file=sys.stderr)
        return 2
    for error in errors:
        print(f"{args.file}: {error}")
    if errors:
        print(f"{len(errors)} error(s)", file=sys.stderr)
        return 1
    print(f"{args.file}: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
