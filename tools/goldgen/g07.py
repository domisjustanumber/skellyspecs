"""Golden folder G7 (recording-files/SPEC.md Appendix A): two copies of G3 whose manifest the reader cannot use, in
the cases `no_manifest` and `other_take_manifest`.

`no_manifest` is G3 with no `recording_manifest.json`. `other_take_manifest` is G3 whose manifest holds
another `take_uuid`. In each case, the reader rebuilds the links by a scan (SFF-731, SFF-867).
recording-files/golden/G07_G09_CHOICES.md gives each value that the spec does not give.
"""

from __future__ import annotations

from pathlib import Path

from goldgen import folder_common as fc
from goldgen import g03
from goldgen.capture_cases import MANIFEST, replace_json, write_scopes

OTHER_TAKE_UUID = "00000000000040008000000000000701"  # a take that is in no golden folder


def link(take: dict, check: str) -> dict:
    (item,) = [item for item in take["links"] if item["check"] == check]
    return item


def rebuilt_result(facts: dict, scope: str, manifest: str) -> dict:
    """The result of G3 when the reader does not use the manifest (SFF-731, SFF-867, SFF-872, SFF-883)."""
    result = fc.expected_result(facts, scope)
    (take,) = result["takes"]
    take["manifest"] = manifest
    take["warnings"] = ["manifest_missing"]  # SFF-731: also when `manifest` is `invalid`
    # SFF-872: with no manifest, `camera_key` and `calibration` have no part. `files` has only its
    # Parquet part, which the scope `player` does not read (SFF-892).
    for check in ("camera_key", "calibration", *(("files",) if scope == "player" else ())):
        link(take, check)["state"] = "not_checked"
    return result


def build(out: Path) -> None:
    for case in ("no_manifest", "other_take_manifest"):
        folder = out / case
        facts, _, _ = g03.write_case(folder)
        if case == "no_manifest":
            (folder / MANIFEST).unlink()
            write_scopes(out, case, lambda scope: rebuilt_result(facts, scope, "missing"))
            continue
        replace_json(folder, MANIFEST, lambda m: m.update(take_uuid=OTHER_TAKE_UUID))

        def result_of(scope: str) -> dict:
            result = rebuilt_result(facts, scope, "invalid")
            # SFF-867: no take uses the manifest, and it holds a `take_uuid`. The scope `player`
            # reads it, because it is a JSON file (SFF-892).
            result["other_files"] = [{"name": MANIFEST, "state": "invalid", "reason": "take_fact_mismatch"}]
            result["folder_warnings"] = ["orphan_file"]
            return result

        write_scopes(out, case, result_of)
