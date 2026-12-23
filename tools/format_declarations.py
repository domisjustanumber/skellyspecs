"""The format versions that an implementing repository declares, against `formats.toml` (ADR-5EC2).

`run_conformance.py` with no suite runs this check. `[[tool.skellyspecs.format]]` of the
`pyproject.toml` of the repository has one table for each format: `id`, `writes` (the version that it
writes), `reads` (the majors that it reads) and `written_in` (the files whose text holds the version
that it writes). The check fails when:

- `writes` is not a version that `formats.toml` gives at one of the pinned commits;
- a file of `written_in` does not hold that version;
- `reads` has a gap, or does not hold the major of `writes`;
- a final release of the repository writes a pre-release of a format;
- the repository is in `major_follows` of the format, and the format has a higher major than the
  repository.

It gives a notice, not a failure, for a format that a newer skellyspecs steps, for a suite with an
older pin than the default pin, for a suite whose format has no declaration, and for a major of
`reads` that no suite tests.

Standard library only.
"""

from __future__ import annotations

import filecmp
import re
import tomllib
from pathlib import Path

from format_versions import REGISTRY, Version

KEYS = {"id", "writes", "reads", "written_in"}
APP_VERSION = re.compile(r"v?(\d+)\.\d+\.\d+(.*)")
CALVER = 2000  # shortcut: a repository that still has a CalVer version skips the two checks of its own version


def registry(tree: Path) -> dict[str, dict]:
    """The formats of a skellyspecs tree. A commit before ADR-YA05 has none."""
    path = tree / REGISTRY
    return {item["id"]: item for item in tomllib.loads(path.read_text(encoding="utf-8"))["format"]} if path.is_file() else {}


def app_version(project: dict) -> tuple[int, bool] | None:
    """The major of the repository, and True for a final release. None with no SemVer version in the file."""
    match = APP_VERSION.fullmatch(str(project.get("version", "")))
    return (int(match[1]), not match[2]) if match and int(match[1]) < CALVER else None


def faults(root: Path, data: dict, registries: list[dict[str, dict]]) -> list[str]:
    """`registries` holds the formats at each pinned commit. The first is that of the default pin."""
    lines, seen = [], set()
    project = data.get("project", {})
    app = app_version(project)
    for item in data["tool"]["skellyspecs"].get("format", []):
        name = item.get("id")
        known = [formats[name] for formats in registries if name in formats]
        if not known or name in seen or set(item) - KEYS or not {"writes", "reads"} & set(item):
            lines.append(f"{name}: a format needs one table, with an `id` of {REGISTRY}, `writes` or `reads`, and no key but {sorted(KEYS)}")
            continue
        seen.add(name)
        majors = list(item.get("reads", []))
        if "reads" in item and (not majors or majors != list(range(majors[0], majors[0] + len(majors)))):
            lines.append(f"{name}: `reads` must be the majors in order, with no gap: {majors}")
        if "writes" in item:
            version, writes = item["writes"], Version.parse(item["writes"])
            allowed = {v for entry in known for v in (entry["current"], *(old["version"] for old in entry.get("version", [])))}
            if version not in allowed:
                lines.append(f"{name}: writes {version}, which {REGISTRY} does not give at a pinned commit ({', '.join(sorted(allowed))})")
            if majors and writes.major not in majors:
                lines.append(f"{name}: writes {version} and does not read major {writes.major}")
            if app and app[1] and writes.alpha is not None:
                lines.append(f"{name}: a final release cannot write the pre-release {version}: release the format version first")
            lines += [
                f"{name}: {path} does not hold {known[0].get('value_prefix', '')}{version}"
                for path in item.get("written_in", [])
                if f"{known[0].get('value_prefix', '')}{version}" not in re.split(r"[\"'`\s]", (root / path).read_text(encoding="utf-8"))
            ]
            majors.append(writes.major)
        if app and project.get("name") in known[0].get("major_follows", []) and max(majors, default=0) > app[0]:
            lines.append(f"{name}: major {max(majors)} needs version {max(majors)} of {project['name']}, which is at {app[0]}")
    return lines


def changed_files(old: Path, new: Path) -> int:
    """How many files of `new` are not the same in `old`."""
    return sum(1 for path in new.rglob("*") if path.is_file() and not (
        (old / path.relative_to(new)).is_file() and filecmp.cmp(path, old / path.relative_to(new), shallow=False)))


def notices(data: dict, trees: dict[str, Path], newest: dict[str, dict]) -> list[str]:
    """`trees` holds the skellyspecs tree of each pinned commit."""
    table = data["tool"]["skellyspecs"]
    default = trees[table["commit"]]
    declared = {item["id"]: item for item in table.get("format", [])}
    lines, tested = [], set()
    for suite in table["suite"]:
        name = suite["path"].split("/")[0]
        tree = trees[suite.get("commit", table["commit"])]
        if name in (formats := registry(tree)):
            tested.add((name, Version.parse(formats[name]["current"]).major))
        if name not in declared:
            lines.append(f"{name}: the suite {suite['name']} runs, but the format has no declaration")
        if tree != default and (count := changed_files(tree / name, default / name)):
            lines.append(f"{name}: the suite {suite['name']} has an older pin. {count} files of {name}/ differ at the default pin")
    for name, item in declared.items():
        lines += [f"{name}: reads major {major}, and no suite tests it" for major in item.get("reads", []) if (name, major) not in tested]
        if "writes" in item and name in newest and item["writes"] != newest[name]["current"]:
            lines.append(f"{name}: this repository writes {item['writes']}. skellyspecs now gives {newest[name]['current']}")
    return sorted(set(lines))
