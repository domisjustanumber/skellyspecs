"""The reader result: its members, its codes and the two scopes (SPEC.md section 23).

A `*_faults` function returns a list of texts, one for each fault, and `[]` when there is none.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from checks import sidecar_path, the_take
from checks_timing import ENCODE_SKIP, GAP, read_sidecar

# The cases of G9 and the member of the result that shows each vector (SPEC.md Appendix A, SFF-872).
G09_CHECKS = {
    "take_uuid": "take_uuid", "camera_key": "camera_key", "frame_range": "frames", "row_counts": "frames",
    "dimensions": "dimensions", "rotation_in_configs": "rotation", "unresolved_file": "files",
    "stale_parquet_sha256": "hashes", "calibration_hash": "hashes", "calibration_uuid": "calibration",
    "recording_id": None,
}  # fmt: skip


# ---------------------------------------------------------------- the reader result (section 23)

REASONS = {
    "bad_metadata", "missing_metadata", "bad_rate", "bad_rotation", "bad_label", "bad_time", "crc_mismatch",
    "take_fact_mismatch", "missing_media", "bad_schema", "code_in_file",
}  # fmt: skip
TAKE_WARNINGS = {
    "incomplete_take", "duplicate_label", "take_fact_mismatch", "extra_files", "manifest_missing",
    "camera_key_zero", "stale_processing_info", "summary_stale", "calibration_mismatch", "realtime_run",
}  # fmt: skip
FILE_WARNINGS = {"missing_fit", "encode_skip", "gap", "prerelease"}
FOLDER_WARNINGS = {"multiple_takes", "stray_tmp", "orphan_file"}
LEGACY_WARNINGS = [
    "legacy_calibration_unverified", "legacy_fake_confidence", "legacy_marker_order", "legacy_nonrigid_alignment",
]  # fmt: skip
FILE_STATES = {"unsupported_version", "invalid", "damaged", "unfinished", "repaired", "finished", "not_in_format"}
FOLDER_FILE_STATES = {"present", "missing", "invalid", "not_checked", "unsupported_version", "unfinished", "damaged"}
LINKS = ["take_uuid", "camera_key", "frames", "dimensions", "rotation", "files", "hashes", "calibration"]
PLAYER_UNREAD = (".toml", ".parquet", ".bin", ".npy", ".npz")  # SFF-892: the scope `player` reads none of them
PLAYER_LINKS = ("frames", "dimensions", "hashes", "calibration")
FULL_ONLY_WARNINGS = {"stale_processing_info", "calibration_mismatch", "realtime_run"}
FILE_MEMBERS = {"name", "kind", "state", "reason", "camera_key", "camera_label", "rows", "torn_bytes", "fit", "warnings"}
TAKE_MEMBERS = {
    "take_uuid", "recording_name", "state", "manifest", "warnings", "may_contain_private_data", "files",
    "folder_files", "links",
}  # fmt: skip
JOURNAL_MEMBERS = {"records", "rejected_records", "torn_bytes"}


def canonical(value) -> bytes:
    """The RFC 8785 form of a value with no float. A reader result holds no float (SFF-885)."""
    if isinstance(value, dict):
        keys = sorted(value, key=lambda key: key.encode("utf-16-be"))
        return b"{" + b",".join(canonical(key) + b":" + canonical(value[key]) for key in keys) + b"}"
    if isinstance(value, list):
        return b"[" + b",".join(canonical(item) for item in value) + b"]"
    assert not isinstance(value, float), "a reader result holds no float"
    return json.dumps(value, ensure_ascii=False).encode()


def _warnings_faults(where: str, codes: list, allowed) -> list[str]:
    faults = [f"{where}: the code {code} is not allowed" for code in codes if code not in allowed]
    if codes != sorted(set(codes)):
        faults.append(f"{where}: the warnings are not sorted, or a code is there two times")
    return faults


def _path_faults(where: str, path: str) -> list[str]:
    bad = "\\" in path or path.startswith("/") or ".." in path.split("/") or re.match(r"[A-Za-z]:", path)
    return [f"{where}: `{path}` is not a path relative to the take folder with `/`"] if bad else []


def result_faults(raw: bytes) -> list[str]:
    """The faults of one reader result against SFF-885, SFF-886, SFF-887 and SFF-890 (SFT-768)."""
    result = json.loads(raw)
    faults = [] if raw == canonical(result) else ["the bytes are not the canonical form of RFC 8785"]
    top = {"folder_state", "folder_warnings", "takes", "other_files", "legacy"}  # no `result_version` (ADR-P3HY)
    if set(result) != top:
        return [*faults, f"the members of the result are {sorted(result)}"]
    if result["folder_state"] not in {"ok", "unreadable", "legacy", "empty"}:
        faults.append(f"folder_state is {result['folder_state']}")
    faults += _warnings_faults("folder_warnings", result["folder_warnings"], FOLDER_WARNINGS)
    if [take["take_uuid"] for take in result["takes"]] != sorted(take["take_uuid"] for take in result["takes"]):
        faults.append("the takes are not in order of take_uuid")
    for take in result["takes"]:
        where = f"take {take.get('take_uuid')}"
        if set(take) != TAKE_MEMBERS:
            faults.append(f"{where}: the members are {sorted(take)}")
            continue
        if take["state"] not in {"complete", "incomplete"} or take["manifest"] not in {"present", "missing", "invalid"}:
            faults.append(f"{where}: state {take['state']}, manifest {take['manifest']}")
        if not isinstance(take["may_contain_private_data"], bool):
            faults.append(f"{where}: may_contain_private_data is not a boolean")
        faults += _warnings_faults(where, take["warnings"], TAKE_WARNINGS)
        kinds = [item.get("kind") for item in take["files"]]
        if kinds != sorted(kinds, key=["camera", "audio"].index):
            faults.append(f"{where}: an audio file is before a camera file")
        for item in take["files"]:
            at = f"{where}, file {item.get('name')}"
            if set(item) - {"records"} != FILE_MEMBERS:
                faults.append(f"{at}: the members are {sorted(item)}")
                continue
            faults += _path_faults(at, item["name"]) + _warnings_faults(at, item["warnings"], FILE_WARNINGS)
            if item["state"] not in FILE_STATES or item["reason"] not in REASONS | {None}:
                faults.append(f"{at}: state {item['state']}, reason {item['reason']}")
            if item["kind"] == "audio" and (item["camera_key"], item["camera_label"]) != (None, None):
                faults.append(f"{at}: an audio item has a camera_key or a camera_label")
            if item["camera_key"] is not None and not isinstance(item["camera_key"], str):
                faults.append(f"{at}: camera_key is not a text")
            refused = item["state"] in {"invalid", "unsupported_version"}
            numbers = [item["rows"], item["torn_bytes"], item["fit"]]
            if refused and numbers != [None, None, None]:
                faults.append(f"{at}: rows, torn_bytes and fit are not null")
            if not refused and (type(item["rows"]) is not int or type(item["torn_bytes"]) is not int):
                faults.append(f"{at}: rows or torn_bytes is not an integer")
            if not refused and not isinstance(item["fit"], bool):
                faults.append(f"{at}: fit is not a boolean")
            if refused and item.get("records") is not None:
                faults.append(f"{at}: a refused item has records that are not null")  # ADR-FB8P item 3, ADR-783H item 8
            for record in item.get("records") or []:
                if len(record) != 5 or any(value is not None and type(value) is not int for value in record):
                    faults.append(f"{at}: the record {record} does not have 5 integers or nulls")
                    break
        paths = [item.get("path", "") for item in take["folder_files"]]
        if paths != sorted(paths, key=str.encode):
            faults.append(f"{where}: folder_files is not in order of the bytes of the path")
        for item in take["folder_files"]:
            at = f"{where}, folder file {item.get('path')}"
            journal = JOURNAL_MEMBERS if item.get("role") == "realtime_journal" else set()
            if set(item) != {"path", "role", "state", "reason", "warnings"} | journal:
                faults.append(f"{at}: the members are {sorted(item)}")
                continue
            faults += _path_faults(at, item["path"]) + _warnings_faults(at, item["warnings"], FILE_WARNINGS)
            if item["state"] not in FOLDER_FILE_STATES or item["reason"] not in REASONS | {None}:
                faults.append(f"{at}: state {item['state']}, reason {item['reason']}")
            if any(item[member] is not None and type(item[member]) is not int for member in journal):
                faults.append(f"{at}: a count of the journal is not an integer or null")
        if [item.get("check") for item in take["links"]] != LINKS:
            faults.append(f"{where}: links does not hold each check one time in the order of SFF-872")
        for item in take["links"]:
            if set(item) != {"check", "state", "detail"} or item["detail"] is not None:
                faults.append(f"{where}: the link {item.get('check')} has other members, or a detail")
            elif item["state"] not in {"ok", "mismatch", "not_checked"}:
                faults.append(f"{where}: the link {item['check']} has the state {item['state']}")
    names = [item.get("name", "") for item in result["other_files"]]
    if names != sorted(names, key=str.encode):
        faults.append("other_files is not in order of the bytes of the path")
    for item in result["other_files"]:
        at = f"other file {item.get('name')}"
        if set(item) != {"name", "state", "reason"}:
            faults.append(f"{at}: the members are {sorted(item)}")
            continue
        faults += _path_faults(at, item["name"])
        if item["state"] not in FILE_STATES or item["reason"] not in REASONS | {None}:
            faults.append(f"{at}: state {item['state']}, reason {item['reason']}")
    legacy = result["legacy"]
    if legacy is not None:
        if set(legacy) != {"family", "release_range", "ambiguous", "eras", "warnings", "calibration"}:
            faults.append(f"legacy: the members are {sorted(legacy)}")
        else:
            faults += _warnings_faults("legacy", legacy["warnings"], LEGACY_WARNINGS)
            if legacy["family"] not in {"v1", "pre_v1", "unknown"} or result["takes"] != []:
                faults.append("legacy: the family is not known, or the result has a take")
    return faults


def scope_faults(full: dict, player: dict) -> list[str]:
    """The faults of a `player` result against the `full` result of the same folder (SFF-892, SFT-769)."""
    faults = []
    full, player = json.loads(json.dumps(full)), json.loads(json.dumps(player))  # the lines below change them
    if len(full["takes"]) != len(player["takes"]):
        return ["the two results do not have the same number of takes"]
    for take_full, take_player in zip(full["takes"], player["takes"], strict=True):
        where = f"take {take_player['take_uuid']}"
        if [item["path"] for item in take_full["folder_files"]] != [item["path"] for item in take_player["folder_files"]]:
            faults.append(f"{where}: the paths of folder_files differ")
            continue
        for item_full, item_player in zip(take_full["folder_files"], take_player["folder_files"], strict=True):
            unread = item_player["path"].endswith(PLAYER_UNREAD)
            if unread and item_full["state"] != "missing":
                want = {"state": "not_checked", "reason": None, "warnings": []}
                want |= {member: None for member in JOURNAL_MEMBERS if member in item_full}
                if {member: item_player.get(member, "absent") for member in want} != want:
                    faults.append(f"{where}: {item_player['path']} is not `not_checked` with null and empty members")
                item_full.update(want)
                item_player.update(want)
        states = {item["check"]: item["state"] for item in take_player["links"]}
        faults += [f"{where}: the link {check} is {states[check]}" for check in PLAYER_LINKS if states[check] != "not_checked"]
        if FULL_ONLY_WARNINGS & set(take_player["warnings"]):
            faults.append(f"{where}: the player result has a warning of the scope full")
        take_full["warnings"] = [code for code in take_full["warnings"] if code not in FULL_ONLY_WARNINGS]
        take_full["links"] = take_player["links"] = None  # the four other checks can have fewer parts
    if full["legacy"] is not None and full["legacy"]["family"] == "v1":
        want = full["legacy"] | {
            "release_range": ["v1.0.25", "v1.8.2"], "ambiguous": True, "eras": [], "warnings": LEGACY_WARNINGS,
        }  # fmt: skip
        if player["legacy"] != want:
            faults.append(f"legacy: the player result has {player['legacy']}")
        full["legacy"] = player["legacy"] = None
    if full != player:
        faults.append("a member that SFF-892 does not name differs between the two results")
    return faults


def file_warning_faults(folder: Path, result: dict) -> list[str]:
    """SFT-768: a finished camera file has the file warning `gap` or `encode_skip` only when a row has that flag."""
    faults = []
    for item in the_take(result)["files"]:
        if item["kind"] == "camera" and item["state"] == "finished":
            flags = read_sidecar(sidecar_path(folder, item["name"])).integers("flags")
            for code, bit in (("gap", GAP), ("encode_skip", ENCODE_SKIP)):
                if (code in item["warnings"]) != any(value & bit for value in flags):
                    faults.append(f"{item['name']}: the file warning {code} does not agree with the flags of the rows")
    return faults
