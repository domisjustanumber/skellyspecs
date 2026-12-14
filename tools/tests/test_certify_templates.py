"""The failure text of a certify report: the template checker, the tables and the word lists.

certify-reports/failure-text.md, ADR-8Q3X and ADR-P5TB.
"""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import pytest

import check_certify_templates as cct
import make_pci_names as mpn

REPO_ROOT = Path(cct.__file__).resolve().parents[1]
MODULE = REPO_ROOT / "certify-reports"


def entry(**extra: object) -> dict[str, object]:
    base: dict[str, object] = {
        "meaning": "The model did not load.",
        "results": ["fail"],
        "text": "The model did not load.",
        "summary": "The {check_text} check of {package} does not load the model on {os_name}.",
        "affects": {"all": "This failure occurs with all drivers seen so far."},
        "fix": {"none": "No workaround is known."},
    }
    base.update(extra)
    return base


def template(**codes: object) -> dict[str, object]:
    return {
        "format": "skellycertify.templates/1.0.0-alpha.2",
        "package": "skellytracker",
        "names": ["CUDA"],
        "checks": {"<label>:probe": "probe"},
        "codes": codes or {"load-failed": entry()},
    }


def errors(data: dict[str, object], codes: list[str] | None = None) -> list[str]:
    return cct.check_template(data, codes)


# --------------------------------------------------------------------------------------------
# The checker
# --------------------------------------------------------------------------------------------


def test_a_good_template_has_no_error() -> None:
    assert errors(template()) == []


def test_a_code_the_package_writes_needs_an_entry() -> None:
    found = errors(template(), codes=["load-failed", "new-code"])
    assert found == ["codes.new-code: the package can write this code, but it has no entry"]


def test_a_fail_code_needs_its_sentences() -> None:
    bad = entry()
    del bad["summary"]
    del bad["fix"]
    found = errors(template(**{"load-failed": bad}))
    assert any("summary: required" in e for e in found)
    assert any("fix.none: required" in e for e in found)


def test_a_not_run_code_needs_only_its_text() -> None:
    code = {"meaning": "The person did not select it.", "results": ["not-run"], "text": "Not selected."}
    assert errors(template(**{"not-selected": code})) == []


def test_a_record_only_code_needs_no_sentences() -> None:
    # ADR-9BCA: a code that a record-only check writes, for example `over-frame-period`, has an entry.
    code = {"meaning": "A frame took longer than the frame period.", "results": ["record-only"],
            "text": "The preview took longer than one frame."}
    assert errors(template(**{"over-frame-period": code})) == []


def test_a_fail_and_record_only_code_still_needs_its_sentences() -> None:
    bad = entry(results=["fail", "record-only"])
    del bad["summary"]
    assert any("summary: required" in e for e in errors(template(**{"load-failed": bad})))


def test_an_exception_class_name_is_not_a_reason_code() -> None:
    # ADR-9BCA: the class name is the fact `error`; the code is `raised` or a code of the package.
    for bad in ("PermissionError", "Timeout_Error", "-lead", "x" * 65):
        assert any("is not a reason code" in e for e in errors(template(**{bad: entry()}))), bad
    assert errors(template(**{"permission-denied": entry()})) == []


def test_text_and_team_note_are_exclusive() -> None:
    both = entry(team_note=True)
    assert any("one of 'text'" in e for e in errors(template(**{"x": both})))
    neither = entry()
    del neither["text"]
    assert any("one of 'text'" in e for e in errors(template(**{"x": neither})))


def test_a_sentence_has_at_most_20_words() -> None:
    long = " ".join(["word"] * 21) + "."
    found = errors(template(**{"x": entry(summary=long)}))
    assert any("21 words" in e for e in found)


def test_a_placeholder_counts_as_three_words() -> None:
    assert cct.count_words("The {check_text} check fails.") == 6
    # 15 plain words and 2 placeholders: 21 words.
    text = "{package} {os_name} " + " ".join(["word"] * 15) + "."
    assert any("21 words" in e for e in errors(template(**{"x": entry(summary=text)})))


def test_an_unknown_placeholder_is_an_error() -> None:
    found = errors(template(**{"x": entry(summary="The {issue_title} fails.")}))
    assert any("unknown placeholder '{issue_title}'" in e for e in found)


def test_a_banned_word_is_an_error_in_any_case() -> None:
    found = errors(template(**{"x": entry(summary="Users Should update the driver.")}))
    assert any("banned word 'should'" in e for e in found)


def test_a_banned_word_inside_another_word_is_not_an_error() -> None:
    # "may" is banned, "mayhem" is not.
    assert errors(template(**{"x": entry(summary="The check causes mayhem.")})) == []


def test_a_link_or_a_bad_character_is_an_error() -> None:
    found = errors(template(**{"x": entry(summary="See https://example.org now.")}))
    assert any("'://'" in e for e in found)
    found = errors(template(**{"x": entry(summary="It fails <badly>.")}))
    assert any("not allowed" in e for e in found)


def test_a_text_holds_no_placeholder() -> None:
    found = errors(template(**{"x": entry(text="The {package} check failed.")}))
    assert any("text: characters that are not allowed" in e for e in found)


def test_a_sentence_ends_with_a_full_stop() -> None:
    found = errors(template(**{"x": entry(summary="The check fails")}))
    assert any("must end with '.'" in e for e in found)


def test_an_override_names_a_check_of_the_table() -> None:
    good = entry(checks={"<label>:probe": {"summary": "The probe of {item_name} fails."}})
    assert errors(template(**{"x": good})) == []
    bad = entry(checks={"cpu:jpeg": {"summary": "The JPEG check fails."}})
    assert any("not a check name" in e for e in errors(template(**{"x": bad})))


def test_unknown_keys_are_errors() -> None:
    data = template(**{"x": entry(colour="red")})
    data["extra"] = 1
    found = errors(data)
    assert "unknown top-level key 'extra'" in found
    assert any("unknown key 'colour'" in e for e in found)


def test_another_major_version_is_an_error() -> None:
    data = template()
    data["format"] = "skellycertify.templates/2.0.0"
    assert any(e.startswith("format:") for e in errors(data))


def test_the_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    good = tmp_path / "certify-templates.toml"
    good.write_text((MODULE / "common-templates.toml").read_text(encoding="utf-8"), encoding="utf-8")
    codes = tmp_path / "codes.txt"
    codes.write_text("# codes\ntimed-out\n\nnot-built\n", encoding="utf-8")
    assert cct.main([str(good), "--codes-file", str(codes)]) == 0
    assert cct.main([str(good), "--codes", "no-such-code"]) == 1
    missing = tmp_path / "missing.toml"
    assert cct.main([str(missing)]) == 2
    capsys.readouterr()


# --------------------------------------------------------------------------------------------
# The common codes of report-format.md 5.3
# --------------------------------------------------------------------------------------------


def common_codes_of_checks() -> dict[str, str]:
    """The codes of the table of 5.3 whose Where has check or section, with their person text."""
    text = (MODULE / "report-format.md").read_text(encoding="utf-8")
    section = text.split("### 5.3 Common reason codes", 1)[1].split("### 5.4", 1)[0]
    codes: dict[str, str] = {}
    texts: dict[str, str] = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 3 and re.fullmatch(r"`[a-z-]+`", cells[0]):
            if re.search(r"\b(check|section)\b", cells[1]):
                codes[cells[0].strip("`")] = ""
        elif len(cells) == 2 and re.fullmatch(r"`[a-z-]+`", cells[0]):
            texts[cells[0].strip("`")] = cells[1]
    for code in codes:
        codes[code] = texts.get(code, "")
    return codes


def test_the_common_template_file_is_good() -> None:
    codes = list(common_codes_of_checks())
    assert len(codes) >= 11
    assert cct.check_file(MODULE / "common-templates.toml", codes) == []


def test_the_common_texts_match_5_3() -> None:
    with (MODULE / "common-templates.toml").open("rb") as fh:
        entries = tomllib.load(fh)["codes"]
    for code, person_text in common_codes_of_checks().items():
        if person_text.startswith("A note for the team"):
            assert entries[code].get("team_note") is True, code
        else:
            assert entries[code]["text"] == person_text, code


# --------------------------------------------------------------------------------------------
# The tables and the word lists
# --------------------------------------------------------------------------------------------


def test_the_failure_facts_have_known_types() -> None:
    with (MODULE / "failure-facts.toml").open("rb") as fh:
        data = tomllib.load(fh)
    types = {"word", "class-name", "symbol", "integer", "uint32", "index", "mib", "pci-id", "usb-controller-id", "mode",
             "usb-link", "driver", "words", "names"}
    assert set(data) == {"usb_link_words", "facts"}
    for name, fact in data["facts"].items():
        assert re.fullmatch(r"[a-z][a-z0-9_]{0,31}", name), name
        assert set(fact) == {"type", "meaning"}, name
        assert fact["type"] in types, name
    facts = cct.load_failure_facts()
    for name in ("error", "hresult", "errno", "requested_mode", "usb_link", "driver"):
        assert name in facts
    # ADR-26W6: an Apple silicon USB controller has no PCI id, so `controller` takes either form.
    assert facts["controller"] == "usb-controller-id"
    # ADR-9BCA: the class name of an exception is not a lower-case reason code.
    assert facts["error"] == "class-name"


def test_the_banned_words_are_lower_case_and_unique() -> None:
    with (MODULE / "tables" / "banned-words.toml").open("rb") as fh:
        words = tomllib.load(fh)["words"]
    assert 20 <= len(words) <= 60
    for word, use in words.items():
        assert word == word.lower(), word
        assert use and use.lower() != word, word


def test_the_os_names() -> None:
    with (MODULE / "tables" / "os-names.toml").open("rb") as fh:
        data = tomllib.load(fh)
    assert {"windows", "macos", "ubuntu", "fedora", "arch"} <= set(data["ids"])
    for os_id, row in data["ids"].items():
        assert re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,31}", os_id), os_id
        for key, value in row.items():
            assert key in {"text", "rolling"}, os_id
            assert cct.check_plain_text(value.replace("{version}", "1"), os_id, {}, braces=False) == []
    assert set(data["arch"]) == {"x86_64", "arm64"}


def test_the_pci_names_table() -> None:
    with (MODULE / "tables" / "pci-names.toml").open("rb") as fh:
        names = tomllib.load(fh)["names"]
    assert len(names) > 500
    for pci_id, name in names.items():
        assert re.fullmatch(r"[0-9a-f]{4}:[0-9a-f]{4}", pci_id), pci_id
        assert 0 < len(name) <= 100, pci_id
        assert cct.check_plain_text(name, pci_id, {}, braces=False) == [], pci_id


PCI_FIXTURE = """\
# a comment
10de  NVIDIA Corporation
\t2484  GA104 [GeForce RTX 3070]
\t\t1043 8870  a subsystem
\t1aef  GA102 High Definition Audio Controller
1b21  ASMedia Technology Inc.
\t2142  ASM2142/ASM3142 USB 3.1 Host Controller
\t0612  ASM1062 Serial ATA Controller
1234  Some Vendor
\t0001  Some Graphics Card
C 00  Unclassified device
\t00  Non-VGA unclassified device
"""


def test_make_pci_names_keeps_only_gpus_and_usb_controllers(tmp_path: Path) -> None:
    source = tmp_path / "pci.ids"
    source.write_text("# Version: 2099.01.01\n" + PCI_FIXTURE, encoding="utf-8")
    out = tmp_path / "pci-names.toml"
    assert mpn.main([str(source), "--out", str(out)]) == 0
    with out.open("rb") as fh:
        names = tomllib.load(fh)["names"]
    assert names == {
        "10de:2484": "NVIDIA GeForce RTX 3070",
        "1b21:2142": "ASMedia ASM2142/ASM3142 USB 3.1 Host Controller",
    }
    assert "2099.01.01" in out.read_text(encoding="utf-8")
