"""Show, check and increase the file format versions of `formats.toml` (ADR-YA05).

Usage::

    uv run python tools/format_versions.py show
    uv run python tools/format_versions.py check
    uv run python tools/format_versions.py bump FORMAT PART [--to N] [--first-written-by TEXT] [--date DATE]
    uv run python tools/format_versions.py accept-rules FORMAT [--note TEXT]

`formats.toml` in the repository root lists each file format of skellyspecs. skellyspecs gives the
version of each format. A code repository takes the version from this file, at its pinned commit.

`check` fails when:

- a version is not SemVer, or a pre-release is not `X.Y.Z-alpha.N`;
- the released versions are not in increasing order, or the current version is lower than the
  last released version;
- the changelog of a format has no `X.Y.Z` heading for a released version or for the current
  version;
- a file of `scan` (less the files of `scan_exclude`) gives a value of the version field that is
  not the current version or a released version. A value is the field name, then `:` or `=`, then
  the value. To name an old value in a fact, write it in another form, for example "`schema_version`
  with the value `"2.0.0"`";
- the text of the files of `rules` is not the text that `rules_sha256` records, or `rules_version` is
  not the current version (ADR-KP71). A change of line breaks and spaces only does not count.

`accept-rules` records the text of the files of `rules` for the current version. Run it after each
change of a rule file, and after each `bump`. When the version stays the same, `--note` tells why the
change needs no new version, for example "No program release wrote alpha.2 yet". `rules_note` keeps
the note, so that a reviewer sees it in the diff.

`bump` and `accept-rules` write only `formats.toml`. For `bump`, PART is one of:

- `major`, `minor`, `patch`: start the next version as `X.Y.Z-alpha.1`. The current version must
  be released. For a format with `major_follows`, `major` needs `--to N`: the next major that is
  higher than the major of each of these programs (ADR-5EC2).
- `alpha`: increase `N` of the current pre-release.
- `release`: remove the pre-release tag and record the version, its date and the program release
  that first wrote it. Add the changelog heading in the same commit, and tag the commit
  `<format>/vX.Y.Z`.

Standard library only.
"""

from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REGISTRY = "formats.toml"

SEMVER = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\.(?P<patch>0|[1-9]\d*)"
    r"(?:-(?P<pre>[0-9A-Za-z.-]+))?$"
)
ALPHA = re.compile(r"^alpha\.(?P<n>[1-9]\d*)$")
HEADING = re.compile(r"^#{2,4}\s+`?v?(\d+\.\d+\.\d+)`?\s*$", re.MULTILINE)
VALUE = r"([0-9][0-9A-Za-z.+-]*)"


@dataclass(frozen=True)
class Version:
    """One SemVer version. Only the pre-release form `alpha.N` is ordered."""

    major: int
    minor: int
    patch: int
    alpha: int | None = None

    @classmethod
    def parse(cls, text: str) -> Version:
        match = SEMVER.match(text)
        if not match:
            raise ValueError(f"not SemVer: {text!r}")
        alpha = None
        if match["pre"] is not None:
            pre = ALPHA.match(match["pre"])
            if not pre:
                raise ValueError(f"the pre-release of {text!r} is not alpha.N")
            alpha = int(pre["n"])
        return cls(int(match["major"]), int(match["minor"]), int(match["patch"]), alpha)

    @property
    def base(self) -> Version:
        return Version(self.major, self.minor, self.patch)

    def key(self) -> tuple[int, int, int, int, int]:
        # A pre-release is lower than its release (SemVer item 11).
        if self.alpha is None:
            return (self.major, self.minor, self.patch, 1, 0)
        return (self.major, self.minor, self.patch, 0, self.alpha)

    def __str__(self) -> str:
        text = f"{self.major}.{self.minor}.{self.patch}"
        return text if self.alpha is None else f"{text}-alpha.{self.alpha}"


@dataclass
class Format:
    id: str
    title: str
    spec: str
    changelog: str
    field: str
    current: str
    value_prefix: str = ""
    files: list[str] = field(default_factory=list)
    writers: list[str] = field(default_factory=list)
    readers: list[str] = field(default_factory=list)
    scan: list[str] = field(default_factory=list)
    scan_exclude: list[str] = field(default_factory=list)
    major_follows: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)
    rules_version: str = ""
    rules_sha256: str = ""
    rules_note: str = ""
    planned: bool = False
    owner: str = ""
    versions: list[dict] = field(default_factory=list)


def load(root: Path = REPO_ROOT) -> list[Format]:
    data = tomllib.loads((root / REGISTRY).read_text(encoding="utf-8"))
    result = []
    for item in data.get("format", []):
        item = dict(item)
        item["versions"] = list(item.pop("version", []))
        result.append(Format(**item))
    return result


def _value_pattern(fmt: Format) -> re.Pattern[str]:
    """The field name, then `:` or `=`, then the value, with or without quotes."""
    name = re.escape(fmt.field)
    prefix = re.escape(fmt.value_prefix)
    return re.compile(rf"[\"'`]?\b{name}\b[\"'`]?\s*[:=]\s*[\"'`]?{prefix}{VALUE}")


def rules_hash(fmt: Format, root: Path = REPO_ROOT) -> str:
    """The SHA-256 of the names and the words of the files of `rules`. ValueError: a glob matches no file."""
    digest = hashlib.sha256()
    paths: set[Path] = set()
    for glob in fmt.rules:
        found = {p for p in root.glob(glob) if p.is_file()}
        if not found:
            raise ValueError(f"rules {glob!r} matches no file")
        paths |= found
    for name, path in sorted((p.relative_to(root).as_posix(), p) for p in paths):
        digest.update(f"{name}\0{' '.join(path.read_text(encoding='utf-8').split())}\0".encode())
    return digest.hexdigest()


def _check_rules(fmt: Format, root: Path) -> str | None:
    if not fmt.rules:
        return None
    try:
        actual = rules_hash(fmt, root)
    except ValueError as error:
        return str(error)
    command = f"tools/format_versions.py accept-rules {fmt.id}"
    if fmt.rules_version != fmt.current:
        return f"the rules are not recorded for {fmt.current}. Finish the spec change, then run `{command}`"
    if fmt.rules_sha256 != actual:
        return (
            f"a file of `rules` changed, and the version is still {fmt.current}. When the format changed, step "
            f"the version with `bump`, then run `{command}`. Else run `{command} --note \"<why no new version>\"`"
        )
    return None


def check(root: Path = REPO_ROOT) -> list[str]:
    problems: list[str] = []
    try:
        formats = load(root)
    except (OSError, tomllib.TOMLDecodeError, TypeError) as error:
        return [f"{REGISTRY}: {error}"]
    seen: set[str] = set()
    for fmt in formats:
        where = f"{REGISTRY} [{fmt.id}]"
        if fmt.id in seen:
            problems.append(f"{where}: the ID is not unique")
        seen.add(fmt.id)
        try:
            current = Version.parse(fmt.current)
            released = [Version.parse(v["version"]) for v in fmt.versions]
        except (KeyError, ValueError) as error:
            problems.append(f"{where}: {error}")
            continue
        for item, version in zip(fmt.versions, released, strict=True):
            if version.alpha is not None:
                problems.append(f"{where}: the released version {version} is a pre-release")
            for key in ("date", "first_written_by"):
                if not item.get(key):
                    problems.append(f"{where}: the released version {version} has no {key}")
        if [v.key() for v in released] != sorted({v.key() for v in released}):
            problems.append(f"{where}: the released versions are not in increasing order")
        if released and current.key() < released[-1].key():
            problems.append(f"{where}: the current version {current} is lower than {released[-1]}")
        if current.alpha is None and current not in released:
            problems.append(f"{where}: the current version {current} is not a pre-release and is not released")
        if fmt.planned:
            # A format with no spec yet (ADR-3P3G): only a pre-release, and no spec, changelog or scan.
            if current.alpha is None or released:
                problems.append(f"{where}: a planned format has only a pre-release and no released version")
            if fmt.spec or fmt.changelog or fmt.scan:
                problems.append(f"{where}: a planned format has no spec, changelog or scan")
            if not fmt.owner:
                problems.append(f"{where}: a planned format names the repository that holds its code")
            continue
        if not (root / fmt.spec).is_dir():
            problems.append(f"{where}: no spec folder {fmt.spec}")
        log = root / fmt.changelog
        if not log.is_file():
            problems.append(f"{where}: no changelog {fmt.changelog}")
            headings: set[str] = set()
        else:
            headings = set(HEADING.findall(log.read_text(encoding="utf-8")))
        for version in [*released, current.base]:
            if log.is_file() and str(version) not in headings:
                problems.append(f"{fmt.changelog}: no heading for the version {version}")
        if problem := _check_rules(fmt, root):
            problems.append(f"{where}: {problem}")
        allowed = {str(current), *(str(v) for v in released)}
        pattern = _value_pattern(fmt)
        excluded = {p for glob in fmt.scan_exclude for p in root.glob(glob)}
        for glob in fmt.scan:
            paths = sorted(p for p in root.glob(glob) if p.is_file())
            if not paths:
                problems.append(f"{where}: scan {glob!r} matches no file")
            for path in paths:
                if path in excluded:
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
                for number, line in enumerate(text.splitlines(), start=1):
                    for match in pattern.finditer(line):
                        value = match[1].rstrip(".,;")
                        if value not in allowed:
                            relative = path.relative_to(root).as_posix()
                            problems.append(
                                f"{relative}:{number}: {fmt.field} {value} is not a version of "
                                f"{fmt.id} in {REGISTRY} ({', '.join(sorted(allowed))})"
                            )
    return problems


def show(root: Path = REPO_ROOT) -> str:
    lines = ["| Format | Field | Current | Released |", "|---|---|---|---|"]
    for fmt in load(root):
        released = ", ".join(v["version"] for v in fmt.versions) or "none"
        name = f"{fmt.id} (planned, {fmt.owner})" if fmt.planned else fmt.id
        lines.append(f"| {name} | `{fmt.field}` | {fmt.current} | {released} |")
    return "\n".join(lines)


def next_version(current: Version, part: str) -> Version:
    if part == "alpha":
        if current.alpha is None:
            raise ValueError(f"{current} is released; use major, minor or patch first")
        return Version(current.major, current.minor, current.patch, current.alpha + 1)
    if part == "release":
        if current.alpha is None:
            raise ValueError(f"{current} is already released")
        return current.base
    if current.alpha is not None:
        raise ValueError(f"{current} is not released; use alpha or release")
    if part == "major":
        return Version(current.major + 1, 0, 0, 1)
    if part == "minor":
        return Version(current.major, current.minor + 1, 0, 1)
    if part == "patch":
        return Version(current.major, current.minor, current.patch + 1, 1)
    raise ValueError(f"unknown part {part!r}")


def bump(
    format_id: str,
    part: str,
    first_written_by: str | None = None,
    date: str | None = None,
    root: Path = REPO_ROOT,
    to: int | None = None,
) -> Version:
    """Change `current` of one format in `formats.toml`, and record a release. Keep the other text."""
    fmt = next((f for f in load(root) if f.id == format_id), None)
    if fmt is None:
        raise ValueError(f"no format {format_id!r} in {REGISTRY}")
    new = next_version(Version.parse(fmt.current), part)
    if (to is not None) != (part == "major" and bool(fmt.major_follows)):
        raise ValueError("--to N is for `major` of a format with major_follows, and that step needs it")
    if to is not None:
        if to < new.major:
            raise ValueError(f"--to {to} is not higher than the major of {fmt.current}")
        new = Version(to, 0, 0, 1)
    if part == "release" and fmt.planned:
        raise ValueError(f"{format_id!r} is planned: write its spec and changelog before a release (ADR-3P3G)")
    if part == "release" and not first_written_by:
        raise ValueError("release needs --first-written-by, for example 'skellycam 2.0.0'")
    entry = ""
    if part == "release":
        day = date or datetime.date.today().isoformat()
        entry = (
            f'\n[[format.version]]\nversion = "{new}"\ndate = "{day}"\n'
            f'first_written_by = "{first_written_by}"\n'
        )
    _write(root, format_id, {"current": str(new)}, entry)
    return new


def _write(root: Path, format_id: str, values: dict[str, str], tail: str = "") -> None:
    """Change the lines `<key> = "..."` of one block of `formats.toml`, and add `tail` at its end."""
    path = root / REGISTRY
    text = path.read_text(encoding="utf-8")
    block = re.compile(rf'(?ms)^\[\[format\]\]\s*\nid = "{re.escape(format_id)}"\n.*?(?=^\[\[format\]\]|\Z)')
    found = block.search(text)
    if not found:
        raise ValueError(f"no [[format]] block that starts with id = {format_id!r}")
    body = found[0]
    for key, value in values.items():
        line = f"{key} = {json.dumps(value, ensure_ascii=False)}"  # a JSON string is a TOML basic string
        body, count = re.subn(rf'(?m)^{key} = ".*"$', lambda _, line=line: line, body, count=1)
        if count != 1:
            raise ValueError(f"no {key} = line in the block of {format_id!r}")
    if tail:
        body = body.rstrip("\n") + "\n" + tail + ("\n" if found.end() < len(text) else "")
    path.write_text(text[: found.start()] + body + text[found.end() :], encoding="utf-8", newline="\n")


def accept_rules(format_id: str, note: str = "", root: Path = REPO_ROOT) -> None:
    """Record the text of the rule files for the current version. The same version needs a note."""
    fmt = next((f for f in load(root) if f.id == format_id), None)
    if fmt is None or not fmt.rules:
        raise ValueError(f"no format {format_id!r} with rules in {REGISTRY}")
    actual = rules_hash(fmt, root)
    if fmt.rules_version == fmt.current:
        if fmt.rules_sha256 == actual:
            return
        if not note.strip():
            raise ValueError(f"the version is still {fmt.current}: step it with bump, or give --note")
    _write(root, format_id, {"rules_version": fmt.current, "rules_sha256": actual, "rules_note": note.strip()})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("show")
    sub.add_parser("check")
    bump_parser = sub.add_parser("bump")
    bump_parser.add_argument("format")
    bump_parser.add_argument("part", choices=["major", "minor", "patch", "alpha", "release"])
    bump_parser.add_argument("--first-written-by")
    bump_parser.add_argument("--date")
    bump_parser.add_argument("--to", type=int)
    accept_parser = sub.add_parser("accept-rules")
    accept_parser.add_argument("format")
    accept_parser.add_argument("--note", default="")
    args = parser.parse_args(argv)
    if args.command == "show":
        print(show())
        return 0
    if args.command == "check":
        problems = check()
        for problem in problems:
            print(problem)
        print(f"format versions: {'fail' if problems else 'pass'}")
        return 1 if problems else 0
    try:
        if args.command == "accept-rules":
            accept_rules(args.format, args.note)
            print(f"{args.format}: the rules are recorded")
            return 0
        new = bump(args.format, args.part, args.first_written_by, args.date, to=args.to)
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    print(f"{args.format}: {new}")
    if args.part == "release":
        print(f"Add the changelog heading in this commit, then tag it {args.format}/v{new}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
