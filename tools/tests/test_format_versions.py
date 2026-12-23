"""Tests of `tools/format_versions.py` and the check of `formats.toml` (ADR-YA05)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import format_versions as fv  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_repository_formats_pass() -> None:
    assert fv.check(REPO_ROOT) == []
    assert [f.id for f in fv.load(REPO_ROOT) if not f.rules and not f.planned] == []


def _repo(tmp_path: Path, registry: str, changelog: str = "### 2.0.0\n", spec: str = "") -> Path:
    (tmp_path / "spec").mkdir()
    (tmp_path / "spec" / "changelog.md").write_text(changelog, encoding="utf-8")
    (tmp_path / "spec" / "SPEC.md").write_text(spec, encoding="utf-8")
    (tmp_path / "formats.toml").write_text(registry, encoding="utf-8")
    return tmp_path


BLOCK = """[[format]]
id = "demo"
title = "Demo"
spec = "spec"
changelog = "spec/changelog.md"
field = "format_version"
current = "{current}"
scan = ["spec/SPEC.md"]
"""


@pytest.mark.parametrize(
    ("text", "parsed"),
    [
        ("2.0.0", fv.Version(2, 0, 0)),
        ("2.0.0-alpha.1", fv.Version(2, 0, 0, 1)),
        ("10.20.30-alpha.12", fv.Version(10, 20, 30, 12)),
    ],
)
def test_parse(text: str, parsed: fv.Version) -> None:
    assert fv.Version.parse(text) == parsed
    assert str(parsed) == text


@pytest.mark.parametrize("text", ["2.0", "v2.0.0", "2.0.0-rc.1", "2.0.0-alpha.0", "02.0.0", "2.0.0-alpha"])
def test_parse_refuses(text: str) -> None:
    with pytest.raises(ValueError):
        fv.Version.parse(text)


def test_order_puts_a_pre_release_below_its_release() -> None:
    order = ["1.9.0", "2.0.0-alpha.1", "2.0.0-alpha.2", "2.0.0", "2.0.1-alpha.1", "2.1.0"]
    keys = [fv.Version.parse(v).key() for v in order]
    assert keys == sorted(keys)


@pytest.mark.parametrize(
    ("current", "part", "new"),
    [
        ("2.0.0-alpha.1", "alpha", "2.0.0-alpha.2"),
        ("2.0.0-alpha.3", "release", "2.0.0"),
        ("2.0.0", "major", "3.0.0-alpha.1"),
        ("2.0.0", "minor", "2.1.0-alpha.1"),
        ("2.0.0", "patch", "2.0.1-alpha.1"),
    ],
)
def test_next_version(current: str, part: str, new: str) -> None:
    assert str(fv.next_version(fv.Version.parse(current), part)) == new


@pytest.mark.parametrize(("current", "part"), [("2.0.0", "alpha"), ("2.0.0", "release"), ("2.0.0-alpha.1", "minor")])
def test_next_version_refuses(current: str, part: str) -> None:
    with pytest.raises(ValueError):
        fv.next_version(fv.Version.parse(current), part)


def test_check_passes_a_pre_release(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="2.0.0-alpha.1"), spec='"format_version": "2.0.0-alpha.1"\n')
    assert fv.check(root) == []


def test_check_finds_an_old_value_in_the_spec(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="2.0.0-alpha.1"), spec="format_version = \"2.0\"\n")
    problems = fv.check(root)
    assert len(problems) == 1
    assert problems[0].startswith("spec/SPEC.md:1: format_version 2.0 is not a version of demo")


def test_check_needs_a_changelog_heading(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="3.0.0-alpha.1"))
    assert fv.check(root) == ["spec/changelog.md: no heading for the version 3.0.0"]


def test_check_needs_a_pre_release_or_a_released_version(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="2.0.0"))
    assert fv.check(root) == [
        "formats.toml [demo]: the current version 2.0.0 is not a pre-release and is not released"
    ]


def test_check_reads_a_value_prefix(tmp_path: Path) -> None:
    block = BLOCK.format(current="1.12.0").replace('field = "format_version"', 'field = "schema"\nvalue_prefix = "demo/"')
    block += '\n[[format.version]]\nversion = "1.12.0"\ndate = "2026-12-11"\nfirst_written_by = "demo 1.0.0"\n'
    root = _repo(tmp_path, block, changelog="### 1.12.0\n", spec='"schema": "demo/1.12.0"\n"schema": "demo/1.11.0"\n')
    problems = fv.check(root)
    assert len(problems) == 1
    assert problems[0].startswith("spec/SPEC.md:2: schema 1.11.0")


def test_bump_alpha_and_release(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="2.0.0-alpha.1"))
    assert str(fv.bump("demo", "alpha", root=root)) == "2.0.0-alpha.2"
    assert str(fv.bump("demo", "release", "demo 2.0.0", "2026-12-11", root=root)) == "2.0.0"
    (fmt,) = fv.load(root)
    assert fmt.current == "2.0.0"
    assert fmt.versions == [{"version": "2.0.0", "date": "2026-12-11", "first_written_by": "demo 2.0.0"}]
    assert fv.check(root) == []
    assert str(fv.bump("demo", "minor", root=root)) == "2.1.0-alpha.1"
    assert "no heading for the version 2.1.0" in fv.check(root)[0]


def test_bump_release_needs_the_first_writer(tmp_path: Path) -> None:
    root = _repo(tmp_path, BLOCK.format(current="2.0.0-alpha.1"))
    with pytest.raises(ValueError):
        fv.bump("demo", "release", root=root)


def test_bump_changes_only_its_own_block(tmp_path: Path) -> None:
    other = BLOCK.format(current="5.0.0-alpha.1").replace('id = "demo"', 'id = "other"')
    root = _repo(tmp_path, BLOCK.format(current="2.0.0-alpha.1") + "\n" + other, changelog="### 2.0.0\n### 5.0.0\n")
    fv.bump("demo", "alpha", root=root)
    formats = {f.id: f.current for f in fv.load(root)}
    assert formats == {"demo": "2.0.0-alpha.2", "other": "5.0.0-alpha.1"}


def test_check_skips_an_excluded_file(tmp_path: Path) -> None:
    block = BLOCK.format(current="2.0.0-alpha.1").replace(
        'scan = ["spec/SPEC.md"]', 'scan = ["spec/*.md"]\nscan_exclude = ["spec/changelog.md"]'
    )
    root = _repo(tmp_path, block, changelog="### 2.0.0\n| 1 | `format_version: 1.0` |\n")
    assert fv.check(root) == []


PLANNED = """
[[format]]
id = "later"
title = "Later"
spec = ""
changelog = ""
field = "schema_version"
current = "{current}"
planned = true
owner = "{owner}"
"""


def test_check_passes_a_planned_format(tmp_path: Path) -> None:
    root = _repo(tmp_path, PLANNED.format(current="1.0.0-alpha.1", owner="code"))
    assert fv.check(root) == []


@pytest.mark.parametrize(
    ("block", "problem"),
    [
        (PLANNED.format(current="1.0.0", owner="code"), "only a pre-release"),
        (PLANNED.format(current="1.0.0-alpha.1", owner=""), "names the repository"),
        (PLANNED.format(current="1.0.0-alpha.1", owner="code").replace('spec = ""', 'spec = "spec"'), "no spec"),
    ],
)
def test_check_refuses_a_planned_format(tmp_path: Path, block: str, problem: str) -> None:
    root = _repo(tmp_path, block)
    assert any(problem in line for line in fv.check(root))


def test_bump_refuses_a_release_of_a_planned_format(tmp_path: Path) -> None:
    root = _repo(tmp_path, PLANNED.format(current="1.0.0-alpha.1", owner="code"))
    with pytest.raises(ValueError, match="planned"):
        fv.bump("later", "release", first_written_by="code 1.0.0", root=root)
    assert fv.bump("later", "alpha", root=root) == fv.Version.parse("1.0.0-alpha.2")


def test_a_major_that_follows_programs_needs_its_number(tmp_path: Path) -> None:
    released = '\n[[format.version]]\nversion = "2.0.0"\ndate = "2026-01-01"\nfirst_written_by = "app 2.0.0"\n'
    root = _repo(tmp_path, BLOCK.format(current="2.0.0") + 'major_follows = ["app"]\n' + released)
    for to in (None, 2):
        with pytest.raises(ValueError, match="--to"):
            fv.bump("demo", "major", root=root, to=to)
    assert str(fv.bump("demo", "major", root=root, to=5)) == "5.0.0-alpha.1"


RULES = BLOCK + 'rules = ["spec/SPEC.md"]\nrules_version = ""\nrules_sha256 = ""\nrules_note = ""\n'


def test_a_rule_change_needs_a_new_version_or_a_note(tmp_path: Path) -> None:
    root = _repo(tmp_path, RULES.format(current="2.0.0-alpha.1"), spec="Rule one.\n")
    rules = root / "spec" / "SPEC.md"
    assert "not recorded" in fv.check(root)[0]
    fv.accept_rules("demo", root=root)
    assert fv.check(root) == []

    rules.write_text("Rule\n  one.\n", encoding="utf-8")  # a new line break only
    assert fv.check(root) == []

    rules.write_text("Rule two.\n", encoding="utf-8")
    assert "still 2.0.0-alpha.1" in fv.check(root)[0]
    with pytest.raises(ValueError, match="--note"):
        fv.accept_rules("demo", root=root)
    note = 'No release wrote "alpha.1" \\ yet.'
    fv.accept_rules("demo", note, root=root)
    assert fv.check(root) == []
    assert fv.load(root)[0].rules_note == note

    rules.write_text("Rule three.\n", encoding="utf-8")
    fv.bump("demo", "alpha", root=root)
    assert "not recorded for 2.0.0-alpha.2" in fv.check(root)[0]
    fv.accept_rules("demo", root=root)
    assert fv.check(root) == []
    assert fv.load(root)[0].rules_note == ""


def test_a_rules_glob_with_no_file_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, RULES.format(current="2.0.0-alpha.1").replace("SPEC.md\"]\nrules_v", "NONE.md\"]\nrules_v"))
    assert "matches no file" in fv.check(root)[0]
