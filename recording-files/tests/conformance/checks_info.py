"""The JSON files and the calibration TOML of a take folder (SPEC.md sections 5, 13, 14, 15 and 22).

A `*_faults` function returns a list of texts, one for each fault, and `[]` when there is none.
"""

from __future__ import annotations

import json
import math
import tomllib
from decimal import Decimal
from pathlib import Path

import pytest

from checks import MANIFEST, load_json, manifest, one, sha256, write_json
from checks_timing import HEX8, INTEGER, INTEGER_KEYS, INTEGER_OR_EMPTY_KEYS, UUID4, footer_values, read_sidecar

# ---------------------------------------------------------------- SFT-700: text files, integers, JSON, IDs, CRCs

MANIFEST_MEMBERS = [
    "skellyspecs", "format_version", "writer", "take_uuid", "recording_name", "purpose", "state", "cameras", "audio", "calibration", "files", "warnings", "privacy", "summary",
]  # fmt: skip
MANIFEST_CAMERA = ["camera_key", "camera_label", "group_position", "video", "timing", "calibration_camera"]
MANIFEST_FILE = ["path", "role", "owner", "sha256"]
MANIFEST_WARNING = ["code", "source", "camera_key", "detail"]
SUMMARY = ["take_start_utc", "duration_s", "cameras", "audio", "calibration", "processing_runs", "warnings"]
SUMMARY_CAMERA = [
    "camera_label", "user_name", "model", "stored_px", "display_rotation", "nominal_fps", "gaps", "filled", "missing",
    "exposure_us",
]  # fmt: skip
SUMMARY_AUDIO = ["file", "sample_rate", "channels", "duration_s"]
CAPTURE_INFO = ["skellyspecs", "format_version", "writer", "take_uuid", "camera_configs", "audio"]
CAMERA_CONFIG = ["camera_label", "user_name", "key_origin", "device", "requested", "controls", "exposure_step"]
DEVICE = ["model", "os_name", "vendor_id", "product_id", "serial", "port_path", "os_device_id", "backend", "os_index"]
REQUESTED = ["width", "height", "framerate", "capture_format", "exposure_mode"]
CAPTURE_AUDIO = ["device_name", "host_api", "device_channels"]
PROCESSING_INFO = ["skellyspecs", "format_version", "writer", "take_uuid", "processed"]
PROCESSED = [
    "parquet_sha256", "recording_id", "parquet", "selected_run_id", "runs", "conventions", "export_inventories",
]  # fmt: skip
# The integer members of the manifest, the capture info JSON and the processing info JSON. A general
# rule is not possible: a text member can hold only digits (a serial, or `visibility` in G3).
INTEGER_MEMBERS = {
    "group_position", "os_index", "width", "height", "device_channels", "sample_rate", "channels", "display_rotation",
    "gaps", "filled", "selected_run_id", "sample_count",
}  # fmt: skip


def number_text(value: float) -> str:
    """The form of RFC 8785 for a number that is not an integer, from 1e-6 to 1e21."""
    return format(Decimal(repr(value)), "f")


def _check_json_text(path: Path, text: str) -> dict:
    def integer(literal: str) -> int:
        assert INTEGER.fullmatch(literal), f"{path.name}: the integer {literal} has the form of SFF-702"
        return int(literal)

    def other(literal: str) -> float:
        value = float(literal)
        assert not value.is_integer(), f"{path.name}: {literal} has an integer value and must have no fraction (SFF-702)"
        assert literal == number_text(value), f"{path.name}: {literal} is not the shortest form (SFF-702)"
        return value

    value = json.loads(text, parse_int=integer, parse_float=other)
    assert isinstance(value, dict), f"{path.name} has one object at the top (SFF-702)"

    def walk(node, key=None):
        if isinstance(node, dict):
            for name, child in node.items():
                walk(child, name)
        elif isinstance(node, list):
            for child in node:
                walk(child, key)
        elif key in INTEGER_MEMBERS:
            assert node is None or type(node) is int, f"{path.name}: the member {key} is an integer in a string (SFF-702)"

    walk(value)
    return value


def members(value: dict, expected: list[str], where: str) -> None:
    assert list(value) == expected, f"{where} has the members of its section, in order"


def check_manifest_members(manifest: dict) -> None:
    members(manifest, MANIFEST_MEMBERS, "the manifest")
    for item in manifest["cameras"]:
        members(item, MANIFEST_CAMERA, "a manifest camera")
    for item in manifest["files"]:
        members(item, MANIFEST_FILE, "a manifest file")
    for item in manifest["warnings"]:
        members(item, MANIFEST_WARNING, "a manifest warning")
    members(manifest["summary"], SUMMARY, "the summary")
    for item in manifest["summary"]["cameras"]:
        members(item, SUMMARY_CAMERA, "a summary camera")
    if manifest["summary"]["audio"] is not None:
        members(manifest["summary"]["audio"], SUMMARY_AUDIO, "the summary audio")


def check_capture_info_members(info: dict) -> None:
    members(info, CAPTURE_INFO, "the capture info JSON")
    for config in info["camera_configs"].values():
        members(config, CAMERA_CONFIG, "a camera config")
        members(config["device"], DEVICE, "a device")
        members(config["requested"], REQUESTED, "requested")
    if info["audio"] is not None:
        members(info["audio"], CAPTURE_AUDIO, "the capture info audio")


def _uuids(node, found: list) -> None:
    if isinstance(node, dict):
        for name, child in node.items():
            if name in ("take_uuid", "calibration_uuid") and isinstance(child, str):
                found.append(child)
            _uuids(child, found)
    elif isinstance(node, list):
        for child in node:
            _uuids(child, found)


def check_text_conventions(folder: Path) -> None:
    """SFT-700, for each CSV, JSON and TOML file of a take folder outside `exports/`."""
    uuids: list[str] = []
    paths = [p for p in sorted(folder.rglob("*")) if p.suffix in (".csv", ".json", ".toml") and "exports" not in p.parts]
    assert paths
    for path in paths:
        data = path.read_bytes()
        assert not data.startswith(b"\xef\xbb\xbf"), f"{path.name} has no BOM (SFF-700)"
        assert b"\r" not in data, f"{path.name} has LF line ends (SFF-700)"
        text = data.decode("utf-8")
        if path.suffix == ".toml":
            _uuids(tomllib.loads(text), uuids)
        elif path.suffix == ".json":
            value = _check_json_text(path, text)
            _uuids(value, uuids)
            kind = value.get("skellyspecs")
            if kind == "recording_manifest":
                check_manifest_members(value)
            elif kind == "capture_info":
                check_capture_info_members(value)
            elif kind == "processing_info":
                members(value, PROCESSING_INFO, "the processing info JSON")
                members(value["processed"], PROCESSED, "`processed`")
        elif text.startswith("# skellyspecs="):
            sidecar = read_sidecar(path)
            uuids.append(sidecar.header["take_uuid"])
            for key, value in sidecar.header.items():
                if key in INTEGER_KEYS or (key in INTEGER_OR_EMPTY_KEYS and value):
                    assert INTEGER.fullmatch(value), f"{path.name}: {key}={value} has the form of SFF-701"
            for part in sidecar.header.get("nominal_rate", "1/1").split("/"):
                assert INTEGER.fullmatch(part), f"{path.name}: nominal_rate has the form of SFF-701"
            assert not sidecar.bad_crc, f"{path.name}: each row has a correct CRC (SFF-704)"
            for row in sidecar.rows:
                assert HEX8.fullmatch(row["crc32"]), f"{path.name}: a CRC is 8 lowercase hexadecimal characters (SFF-704)"
                for column, value in row.items():
                    if column != "crc32":
                        # A time is an integer, relative to the take start. An absent value is an empty field (SFF-705).
                        assert value == "" or INTEGER.fullmatch(value), f"{path.name}: {column}={value}"
                assert all(row[column] != "" for column in ("arrival_ns", "host_ns", "flags") if column in row)
            for line in sidecar.footer:
                word, values = footer_values(line, sidecar.kind)
                for key, value in values.items():
                    if word in ("fit_segment", "end") or key in ("cut_bytes", "media_cut_bytes"):
                        assert INTEGER.fullmatch(value), f"{path.name}: {key}={value} has the form of SFF-701"
    for value in uuids:
        assert UUID4.fullmatch(value), f"{value} is 32 lowercase hexadecimal characters of a UUID version 4 (SFF-703)"


# ---------------------------------------------------------------- capture info JSON (section 13, SFT-735)

CONTROLS = {
    "exposure_us", "gain", "white_balance_k", "focus", "zoom", "pan_deg", "tilt_deg", "power_line_hz",
    "auto_exposure_priority", "brightness", "contrast", "saturation", "sharpness", "gamma", "backlight_compensation",
}  # fmt: skip


def capture_info_faults(info: dict, camera_keys: list[str], microphone: str) -> list[str]:
    """The faults of a capture info JSON against the Pass text of SFT-735 (SFF-800, SFF-802)."""
    faults = []
    if list(info) != CAPTURE_INFO:
        faults.append(f"the members are {list(info)}")
    if sorted(info.get("camera_configs", {})) != sorted(camera_keys):
        faults.append("camera_configs is not keyed by the camera_key of each camera")
    for key, config in info.get("camera_configs", {}).items():
        if list(config) != CAMERA_CONFIG:
            faults.append(f"{key}: the members of the camera config are {list(config)}")
            continue
        if config["key_origin"] not in {"computed", "confirmed_by_user", "assigned", "provisional"}:
            faults.append(f"{key}: key_origin is {config['key_origin']}")
        if config["requested"].get("capture_format") not in {"MJPG", "YUYV", "NV12"}:
            faults.append(f"{key}: capture_format is {config['requested'].get('capture_format')}")
        if list(config["device"]) != DEVICE:
            faults.append(f"{key}: the members of device are {list(config['device'])}")
        elif not isinstance(config["device"]["os_device_id"], (str, type(None))):
            faults.append(f"{key}: os_device_id is not a text or null")
        name = config["user_name"]
        if name is not None:
            good = isinstance(name, str) and 1 <= len(name.encode()) <= 128
            if not good or any(ord(c) < 32 or 127 <= ord(c) < 160 for c in name):
                faults.append(f"{key}: user_name is not a text of 1 to 128 bytes with no control character")
        if set(config["controls"]) - CONTROLS:
            faults.append(f"{key}: the control names {sorted(set(config['controls']) - CONTROLS)} are not in SFF-802")
    audio = info.get("audio")
    if not isinstance(audio, dict) or list(audio) != CAPTURE_AUDIO:
        faults.append("audio does not have the members device_name, host_api and device_channels")
    elif audio["device_name"] != microphone:
        faults.append("audio does not name the microphone")
    return faults


# ---------------------------------------------------------------- privacy list (section 22, SFT-766)


def privacy_fields(folder: Path) -> list[dict]:
    """The `fields` list that SFF-881 gives for the files of a take folder."""
    listed = manifest(folder)
    fields = [("recording_manifest.json", "/recording_name", "user_entered_name")]
    for index, camera in enumerate(listed["summary"]["cameras"]):
        fields += [
            ("recording_manifest.json", f"/summary/cameras/{index}/{member}", kind)
            for member, kind in (("user_name", "user_entered_name"), ("model", "device_name"))
            if camera[member] is not None
        ]
    timings = [camera["timing"] for camera in listed["cameras"]]
    timings += [listed["audio"]["timing"]] if listed["audio"] else []
    fields += [(path, "utc_offset_min", "time_zone") for path in timings if read_sidecar(folder / path).header.get("utc_offset_min")]
    for item in listed["files"]:
        if item["role"] != "capture_info":
            continue
        info = load_json(folder / item["path"])
        device_kinds = {
            "model": "device_name", "os_name": "device_name", "serial": "serial_number", "port_path": "device_path",
            "os_device_id": "device_path",
        }  # fmt: skip
        for key, config in info["camera_configs"].items():
            if config["user_name"] is not None:
                fields.append((item["path"], f"/camera_configs/{key}/user_name", "user_entered_name"))
            fields += [
                (item["path"], f"/camera_configs/{key}/device/{member}", kind)
                for member, kind in device_kinds.items()
                if config["device"][member] is not None
            ]
        if info["audio"] is not None and info["audio"]["device_name"] is not None:
            fields.append((item["path"], "/audio/device_name", "device_name"))
    if listed["calibration"] is not None:
        toml = tomllib.loads((folder / listed["calibration"]["file"]).read_text(encoding="utf-8"))
        if "alignment_recording_id" in toml["metadata"]:
            fields.append((listed["calibration"]["file"], "metadata.alignment_recording_id", "user_entered_name"))
    return [{"file": file, "field": field, "kind": kind} for file, field, kind in sorted(fields)]


def privacy_faults(folder: Path) -> list[str]:
    privacy = manifest(folder)["privacy"]
    faults = [] if privacy["fields"] == privacy_fields(folder) else ["`fields` is not the sorted list of SFF-881"]
    return faults + ([] if privacy["media_shows_people"] is True else ["media_shows_people is not true"])


# ---------------------------------------------------------------- processing info JSON (section 14, SFT-737)


def processing_info_faults(folder: Path) -> list[str]:
    """The golden part of SFT-737 in stage 1a: the processing info JSON of a take alone. It reads no Parquet."""
    info = load_json(one(folder, "*_recording_info.json"))
    faults = []
    if list(info) != PROCESSING_INFO or info["skellyspecs"] != "processing_info":
        faults.append(f"the members are {list(info)}")
    processed = info["processed"]
    if list(processed) != PROCESSED:
        faults.append(f"the members of processed are {list(processed)}")
    if str(processed["selected_run_id"]) not in processed["runs"]:
        faults.append("selected_run_id is not a key of runs")
    return faults


# ---------------------------------------------------------------- calibration TOML (section 15, SFT-738, SFT-739)

TOML_METADATA = {
    "format_version", "writer", "calibration_uuid", "reprojection_error_px", "initial_cost",
    "final_cost", "n_iterations", "solver_time_seconds", "n_observations_used", "n_observations_rejected", "aligned",
    "solver_method", "transformation_history", "board",
}  # fmt: skip
TOML_OPTIONAL = {"source_take_uuid"}  # "Absent when not known"
TOML_ALIGNMENT = {"alignment_method", "alignment_recording_id", "alignment_result"}
TOML_BOARD = {"squares_x", "squares_y", "square_length_mm", "marker_length_ratio", "aruco_dictionary_enum"}
TOML_CAMERA = {
    "name", "id", "camera_key", "camera_label", "index", "size", "matrix", "distortions", "rotation", "translation",
    "world_orientation", "world_position", "controls_at_calibration",
}  # fmt: skip


def rotation_matrix(rodrigues: list[float]):
    """The rotation matrix of a Rodrigues vector, as a numpy array."""
    np = pytest.importorskip("numpy")
    vector = np.array(rodrigues, dtype=float)
    angle = float(np.linalg.norm(vector))
    if angle == 0.0:
        return np.eye(3)
    x, y, z = vector / angle
    cross = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * cross + (1 - math.cos(angle)) * cross @ cross


def rodrigues(matrix) -> list[float]:
    """The Rodrigues vector of a rotation matrix whose angle is less than 180 degrees."""
    np = pytest.importorskip("numpy")
    angle = math.acos(max(-1.0, min(1.0, (float(np.trace(matrix)) - 1) / 2)))
    if angle < 1e-12:
        return [0.0, 0.0, 0.0]
    axis = np.array([matrix[2][1] - matrix[1][2], matrix[0][2] - matrix[2][0], matrix[1][0] - matrix[0][1]])
    return (axis / (2 * math.sin(angle)) * angle).tolist()


def calibration_toml_faults(path: Path) -> list[str]:
    """The golden part of SFT-738: one calibration TOML against section 15."""
    np = pytest.importorskip("numpy")
    toml = tomllib.loads(path.read_text(encoding="utf-8"))  # tomllib reads TOML 1.0.0
    faults = []
    if next(iter(toml)) != "metadata":
        faults.append("[metadata] is not the first table")
    metadata = toml["metadata"]
    want = TOML_METADATA | (TOML_ALIGNMENT if metadata.get("aligned") is True else set())
    if set(metadata) - TOML_OPTIONAL != want:
        faults.append(f"the keys of [metadata] are {sorted(metadata)}")
    if set(metadata.get("board", {})) != TOML_BOARD:
        faults.append("the keys of the board are not those of section 15")
    cameras = {key: table for key, table in toml.items() if key != "metadata"}
    if [table.get("index") for table in cameras.values()] != sorted(table.get("index") for table in cameras.values()):
        faults.append("the camera tables are not in order of `index`")
    for key, table in cameras.items():
        if set(table) != TOML_CAMERA:
            faults.append(f"[{key}]: the keys are {sorted(table)}")
            continue
        if key != table["camera_label"]:
            faults.append(f"[{key}]: the key of the table is not the camera_label")
        if metadata.get("aligned") is False and table["index"] == 0 and table["rotation"] + table["translation"] != [0.0] * 6:
            faults.append(f"[{key}]: camera 0 does not have zero rotation and translation")
        if not np.allclose(np.array(table["world_orientation"]), rotation_matrix(table["rotation"]).T, rtol=0, atol=1e-9):
            faults.append(f"[{key}]: world_orientation is not the transpose of the rotation matrix")
        position = -rotation_matrix(table["rotation"]).T @ np.array(table["translation"])
        if not np.allclose(np.array(table["world_position"]), position, rtol=0, atol=1e-6):
            faults.append(f"[{key}]: world_position is not -R^T t")
    return faults


def toml_text(value: dict, name: str = "") -> str:
    """A TOML text of a parsed calibration TOML: the scalars of a table first, then its tables."""
    def scalar(item) -> str:
        if isinstance(item, bool):
            return "true" if item else "false"
        if isinstance(item, str):
            return json.dumps(item)
        if isinstance(item, list):
            return "[" + ", ".join(scalar(part) for part in item) + "]"
        if isinstance(item, dict):
            return "{" + ", ".join(f"{key} = {scalar(part)}" for key, part in item.items()) + "}"
        return repr(item)

    plain = {key: item for key, item in value.items() if not isinstance(item, dict)}
    text = (f"[{name}]\n" if name else "") + "".join(f"{key} = {scalar(item)}\n" for key, item in plain.items())
    tables = [toml_text(item, f"{name}.{key}" if name else key) for key, item in value.items() if isinstance(item, dict)]
    return "\n".join([text, *tables]) if text else "\n".join(tables)


def change_calibration(folder: Path, change) -> None:
    """Change the calibration TOML of a copy of a take with `change(toml, numpy)`.

    The manifest gets the new SHA-256, so that only the geometry differs from the committed case.
    """
    np = pytest.importorskip("numpy")
    listed = manifest(folder)
    path = folder / listed["calibration"]["file"]
    toml = tomllib.loads(path.read_text(encoding="utf-8"))
    change(toml, np)
    for key, table in toml.items():
        if key != "metadata":
            turned = rotation_matrix(table["rotation"]).T
            table["world_orientation"] = turned.tolist()
            table["world_position"] = (-turned @ np.array(table["translation"])).tolist()
    path.write_bytes(toml_text(toml).encode())
    listed["calibration"]["sha256"] = sha256(path)
    write_json(folder / MANIFEST, listed)


def camera_tables(toml: dict) -> list[dict]:
    return sorted((table for key, table in toml.items() if key != "metadata"), key=lambda table: table["index"])
