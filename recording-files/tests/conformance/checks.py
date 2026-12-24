"""The base of the conformance tests: the names of a take folder, its JSON files, the golden cases and the readers.

It imports no implementation. A test gets the reader from a fixture of conftest.py.
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = ROOT / "golden"
MEDIA = "synchronized_videos"
LOCK = ".processing.lock"
RECORDING_LOCK = ".recording.lock"  # SFF-909
MANIFEST = "recording_manifest.json"
WRITER, REPAIR_WRITER = "skellycam 2.0.0", "skellycam 2.0.1"
G5_CASES = ["audio_clean_kill", "audio_torn_fragment"]  # the audio cases of G5
_FORMATS = tomllib.loads((ROOT.parent / "formats.toml").read_text(encoding="utf-8"))["format"]
# SFF-710: the format version of the current draft. A released writer of 2.0.0 writes `RELEASED`.
FORMAT_VERSION = next(item["current"] for item in _FORMATS if item["id"] == "recording-files")
RELEASED = FORMAT_VERSION.partition("-")[0]
# SFF-707: major.minor.patch, with the optional pre-release tag `alpha.N`; each number is 0 to 65,535.
VERSION_FORM = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(?:-alpha\.([1-9][0-9]*))?")


def version_parts(text: str) -> tuple[int, int, int, int | None]:
    """The major, minor, patch and `N` of `alpha.N` (None for no pre-release tag) of a `format_version` (SFF-707)."""
    match = VERSION_FORM.fullmatch(text)
    assert match, f"`{text}` is not a format version of SFF-707"
    parts = tuple(None if value is None else int(value) for value in match.groups())
    assert all(value is None or value <= 65535 for value in parts), f"`{text}` has a number above 65,535 (SFF-707)"
    return parts


def golden_cases() -> list[tuple[str, str]]:
    """Each case under `recording-files/golden/` at collection time: a folder with `<case>.full.json` beside it."""
    if not GOLDEN.is_dir():
        return []
    return sorted(
        (group.name, case.name)
        for group in GOLDEN.glob("G[0-9][0-9]")
        for case in group.iterdir()
        if case.is_dir() and case.with_name(case.name + ".full.json").is_file()
    )


def not_run_here() -> None:
    """The body of a test that this repository does not run. Its mark skips it before this line."""
    pytest.fail("this repository does not run this test; its mark must skip it", pytrace=False)


def load_json(path: Path):
    return json.loads(path.read_bytes())


def write_json(path: Path, value) -> None:
    """Write a JSON file of the format with the conventions of the golden folders (indent 2, one LF)."""
    path.write_bytes((json.dumps(value, indent=2, ensure_ascii=False) + "\n").encode())


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest(folder: Path) -> dict:
    return load_json(folder / MANIFEST)


def one(folder: Path, pattern: str) -> Path:
    """The one file of the folder that matches the pattern."""
    found = sorted(folder.glob(pattern))
    assert len(found) == 1, f"{folder.name}: {len(found)} files match {pattern}"
    return found[0]


def capture_info(folder: Path) -> Path:
    """The capture info JSON of a take folder that has a manifest."""
    return folder / f"{manifest(folder)['recording_name']}_info.json"


def media_files(folder: Path, suffix: str) -> list[Path]:
    return sorted((folder / MEDIA).glob(f"*{suffix}"))


def sidecar_path(folder: Path, name: str) -> Path:
    """The timing sidecar of a media file. `name` is the `name` of a `files` item."""
    return (folder / name).with_suffix(".csv")


def snapshot(folder: Path) -> dict:
    """The SHA-256 and the modification time of each file, by path (SFT-734)."""
    return {
        path.relative_to(folder).as_posix(): (sha256(path), path.stat().st_mtime_ns)
        for path in sorted(folder.rglob("*"))
        if path.is_file()
    }


def committed(folder: Path, scope: str = "full") -> dict:
    """The committed reader result beside a golden case folder."""
    return load_json(folder.with_name(f"{folder.name}.{scope}.json"))


# ---------------------------------------------------------------- the readers and their result

IMPLS = ["python_full", "python_player", "js"]


def scope_of(kind: str) -> str:
    return "player" if kind == "js" else kind.removeprefix("python_")


def read_bytes(kind: str, reader, js_reader, folder: Path, records: bool = True) -> bytes:
    """The canonical JSON of one reader. `kind` is an item of `IMPLS`, or `full` or `player` for the Python reader."""
    if kind == "js":
        return js_reader(folder, records=records)
    return reader.canonical_json(reader.read_folder(folder, records=records, scope=scope_of(kind)))


def read(reader, folder: Path, scope: str = "full", records: bool = False) -> dict:
    """The reader result of the Python reader, parsed from its canonical JSON."""
    return json.loads(read_bytes(scope, reader, None, folder, records))


def the_take(result: dict) -> dict:
    assert len(result["takes"]) == 1, f"the result has {len(result['takes'])} takes"
    return result["takes"][0]


def cameras_of(take: dict) -> list[dict]:
    return [item for item in take["files"] if item["kind"] == "camera"]


def audio_of(take: dict) -> dict:
    (item,) = [item for item in take["files"] if item["kind"] == "audio"]
    return item


def link(take: dict, check: str) -> str:
    return {item["check"]: item["state"] for item in take["links"]}[check]


def folder_file(take: dict, suffix: str) -> dict:
    """The `folder_files` item whose path ends with `suffix`."""
    found = [item for item in take["folder_files"] if item["path"].endswith(suffix)]
    assert len(found) == 1, f"{len(found)} folder_files items end with {suffix}"
    return found[0]


def named(items: list[dict], name: str) -> dict:
    found = [item for item in items if item["name"] == name]
    assert len(found) == 1, f"{len(found)} items have the name {name}"
    return found[0]
