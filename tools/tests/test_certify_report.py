"""Tests of `tools/check_certify_report.py`: a good report passes, and each broken rule gives its problem."""

from __future__ import annotations

import copy
import sys
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import check_certify_report as ccr  # noqa: E402
from check_certify_templates import load_failure_facts  # noqa: E402
from format_versions import load  # noqa: E402

CURRENT = next(f for f in load() if f.id == "certify-reports")
HEX = "0123456789abcdef"

GOOD: dict[str, Any] = {
    "schema": CURRENT.value_prefix + CURRENT.current,
    "id": "3f2b8c1e-9a4d-4e7b-b6a1-0c5d2e8f7a90",
    "package": {
        "name": "demo",
        "version": "2.0.0-rc.1",
        "commit": (HEX * 3)[:40],
        "tree_modified": False,
        "tree_check": "git",
        "tree_rule": HEX * 4,
        "dependencies": [
            {"name": "other", "version": "1.0.0", "commit": None, "tree_modified": False, "tree_check": "record"}
        ],
    },
    "kind": "quick",
    "created_utc": "2026-12-23T10:00:00Z",
    "seconds": 12.5,
    "host": {
        "os": {"name": "Windows", "build": 26300, "key": "windows-11-x86_64", "distro": None},
        "cpu": {"name": "CPU"},
        "memory_bytes": 64 * 2**30,
        "gpus": [
            {
                "vendor": "nvidia",
                "name": "GPU",
                "id": "10de:2484",
                "driver_version": "591.44",
                "driver_stack": "nvidia",
                "vram_bytes": 8 * 2**30,
                "shared_memory_bytes": None,
            }
        ],
        "recording_disk": {"kind": "nvme", "write_mib_s": 1200},
    },
    "checks": [
        {"name": "ep:gate", "result": "pass", "reason": None, "module": "CUDA", "numbers": {"ms": 4.2, "bad": []}},
        {"name": "ep:run", "result": "fail", "reason": "raised", "facts": {"error": "OSError", "errno": -5}},
        {"name": "ep:later", "result": "not-run", "reason": "demo-code"},
    ],
    "cleanup": [{"name": "folder", "result": "fail", "reason": "raised", "facts": {"error": "OSError"}}],
    "summary": [
        {"group": "ep", "name": "CUDA", "device": "10de:2484", "result": "pass", "gate": "ep:gate"},
        {"group": "camera", "name": "Camera", "device": "046d:085c", "product": "C922 Pro", "result": "partial"},
        {"group": "camera", "name": "OBS virtual camera", "device": None, "source": "obs-virtual", "result": "pass"},
        {
            "group": "usb-controller",
            "name": "USB controller",
            "device": "AppleT8103USBXHCI",
            "result": "pass",
            "capacity": [{"cameras": 2, "mode": "1920x1080@60/MJPG", "fps_held": 59.9}],
        },
        {
            "group": "codec",
            "name": "nvJPEG decode",
            "device": None,
            "codec": "jpeg",
            "direction": "decode",
            "implementation": "nvjpeg",
            "result": "pass",
        },
        {"group": "component", "name": "Blender", "device": None, "result": "skipped", "reason": "not-installed"},
        {"group": "platform", "name": "FreeMoCap", "device": None, "result": "fail"},
        {"group": "benchmark", "name": "CPU", "device": None, "stage": "pipeline-3", "ms_per_frame": 10.0, "fps": 100.0},
    ],
    "notices": [{"code": "demo-code", "values": {"camera": "C922", "count": 2}}],
    "test_media": [{"name": "sample.mp4", "sha256": HEX * 4, "bytes": 5, "source": "shared"}],
    "evidence": {"valid": True, "reasons": []},
}
CODES = {"demo-code"}


def test_a_good_report_passes() -> None:
    assert ccr.report_problems(GOOD, CODES) == []


def test_each_fact_type_has_a_form() -> None:
    assert set(load_failure_facts().values()) <= set(ccr.FACT_FORMS)


def _set(*path: Any) -> Callable[[dict[str, Any]], None]:
    *keys, last, value = path

    def change(report: dict[str, Any]) -> None:
        target: Any = report
        for key in keys:
            target = target[key]
        target[last] = value

    return change


@pytest.mark.parametrize(
    ("change", "problem"),
    [
        (_set("schema", "skellycertify.report/1.12.0"), "schema"),
        (_set("evidence", None), "evidence is missing"),
        (_set("id", "3f2b8c1e-9a4d-1e7b-b6a1-0c5d2e8f7a90"), "UUID"),
        (_set("kind", "passive"), "kind"),
        (_set("seconds", None), "seconds"),
        (_set("package", "commit", "abc"), "package.commit"),
        (_set("package", "tree_check", "none"), "tree-not-checked"),
        (_set("package", "dependencies", 0, "tree_modified", True), "dependency-modified"),
        (_set("package", "tree_modified", None), "modified-tree"),
        (_set("host", "memory_bytes", 64 * 2**30 + 1), "MiB"),
        (_set("host", "os", "key", "Windows-11"), "host.os.key"),
        (_set("host", "gpus", 0, "driver_version", "32.0.15.9144"), "driver_version"),
        (_set("host", "recording_disk", "write_mib_s", 1234), "write_mib_s"),
        (_set("checks", 0, "name", "ep:run"), "more than one time"),
        (_set("checks", 0, "facts", {"error": "OSError"}), "no reason"),
        (_set("checks", 0, "numbers", {"nested": {}}), "not flat"),
        (_set("checks", 1, "reason", None), "fail with no reason"),
        (_set("checks", 1, "reason", "OSError"), "not a reason code"),
        (_set("checks", 1, "reason", "other-code"), "not a code of the package"),
        (_set("checks", 1, "facts", {"new_fact": 1}), "not a fact"),
        (_set("checks", 1, "facts", {"hresult": -1}), "type uint32"),
        (_set("checks", 1, "facts", {"driver": "rocm x"}), "type driver"),
        (_set("checks", 1, "numbers", {"errno": 5}), "also in numbers"),
        (_set("checks", 2, "reason", "cancelled"), "evidence.reasons has no cancelled"),
        (_set("cleanup", 0, "result", "pass"), "cleanup[0]"),
        (_set("sections", [{"id": "1", "name": "One", "result": "pass", "reason": None}]), "no section"),
        (_set("summary", 0, "device", "10de:0000"), "host.gpus"),
        (_set("summary", 0, "gate", "ep:none"), "gate"),
        (_set("summary", 0, "reason", "busy"), "with the reason"),
        (_set("summary", 0, "product", "X"), "only for a camera"),
        (_set("summary", 1, "product", "two  spaces"), "product"),
        (_set("summary", 2, "device", "046d:085c"), "class text"),
        (_set("summary", 3, "capacity", 0, "fps_held", 59.94), "fps_held"),
        (_set("summary", 4, "direction", "both"), "direction"),
        (_set("summary", 6, "group", "component"), None),
        (_set("summary", 7, "result", "pass"), "benchmark"),
        (_set("notices", 0, "code", "unknown"), "notices[0]"),
        (_set("test_media", 0, "source", "web"), "source"),
        (_set("evidence", "valid", False), "evidence.valid"),
        (_set("details", {"Hostname": "x"}), "rule 2"),
        (_set("details", {"file": "clip.MP4"}), "rule 7"),
        (_set("details", {"test_media": [{"name": "clip.mp4"}]}), "rule 7"),
        (_set("details", {"at": "/" + "home/a"}), "rule 1"),
        (_set("details", {"bus": "0000:01:00.0"}), "rule 3"),
    ],
)
def test_a_broken_rule_gives_its_problem(change: Callable[[dict[str, Any]], None], problem: str | None) -> None:
    report = copy.deepcopy(GOOD)
    change(report)
    found = ccr.report_problems(report, CODES)
    assert (found == []) if problem is None else any(problem in text for text in found), found


@pytest.mark.parametrize("place", ["checks", "cleanup", "sections", "summary", "notices", "test_media", "answers"])
@pytest.mark.parametrize("item", ["text", None, []])
def test_a_list_item_that_is_not_an_object_is_a_problem(place: str, item: Any) -> None:
    report = copy.deepcopy(GOOD)
    report[place] = [item]
    assert ccr.report_problems(report, CODES) == [f"{place}[0] is not an object"]


def _places(value: Any, path: tuple[Any, ...] = ()) -> Iterator[tuple[Any, ...]]:
    items = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
    for key, item in items:
        yield (*path, key)
        yield from _places(item, (*path, key))


@pytest.mark.parametrize("wrong", [None, 1, "x", [], {}, ["x"], [[]]])
def test_a_wrong_type_in_any_place_raises_nothing(wrong: Any) -> None:
    for path in _places(GOOD):
        report = copy.deepcopy(GOOD)
        _set(*path, wrong)(report)
        ccr.report_problems(report, CODES)


def test_a_dependency_or_a_load_that_is_not_an_object_is_a_problem() -> None:
    report = copy.deepcopy(GOOD)
    report["package"]["dependencies"] = ["other"]
    assert ccr.report_problems(report, CODES) == ["package.dependencies[0] is not an object"]
    report = copy.deepcopy(GOOD)
    report["summary"][3]["capacity"] = ["load"]
    assert any("capacity" in text for text in ccr.report_problems(report, CODES))
