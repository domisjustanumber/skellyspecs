"""The rows of the tracking Parquet (SPEC.md section 16).

A `*_faults` function returns a list of texts, one for each fault, and `[]` when there is none. freemocap writes the
Parquet, so the tests run these checks on the golden folders (decision G21H item 4).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tomllib
from pathlib import Path

import pytest

from checks import MEDIA, load_json, one, sha256, write_json
from checks_media import stored_size
from checks_timing import strict_by_label

# ---------------------------------------------------------------- processing info JSON (section 14, SFT-737)

INFO_DATA_KINDS = {"LANDMARKS_3D", "KEYPOINTS_3D", "RAW_KEYPOINTS_3D", "OVERLAY_2D", "SEGMENT_ORIGINS", "ROTATIONS_WORLD"}


def channel_key(channel: dict) -> tuple:
    return (channel["sensor_group"], channel["source"], channel["reference_frame"], channel["kind"])


def processing_info_parquet_faults(folder: Path) -> list[str]:
    """The golden part of SFT-737 in stage 2: the processing info JSON of a take against its Parquet."""
    processed = load_json(one(folder, "*_recording_info.json"))["processed"]
    parquet = one(folder, "*_data.parquet")
    faults = []
    if processed["parquet_sha256"] != sha256(parquet):
        faults.append("parquet_sha256 is not the SHA-256 of the Parquet")
    runs = descriptor(parquet)["runs"]
    for run_id, run in processed["runs"].items():
        kinds = {channel_key(c) for c in runs[run_id]["channels"] if c["kind"] in INFO_DATA_KINDS}
        data = {(item["sensor_group"], item["source"], item["reference_frame"], item["channel"]) for item in run["data"]}
        if data != kinds:
            faults.append(f"run {run_id}: `channel` of a data item is not the `kind` of its descriptor channel")
    return faults


# ---------------------------------------------------------------- tracking Parquet (section 16)

DESCRIPTOR_KEY = b"freemocap.recording"
COLUMNS = [
    ("timestamp_s", "double", False), ("sensor_group", "string", False), ("frame_number", "int32", False),
    ("source", "string", False), ("reference_frame", "string", True), ("channel", "string", False),
    ("name", "string", False), ("component", "string", False), ("value", "float", True),
    ("value_f64", "double", True), ("units", "string", False), ("run_id", "int32", False),
]  # fmt: skip


def arrow():
    """pyarrow and pyarrow.parquet, or a skip when the group `conformance` is not installed."""
    return pytest.importorskip("pyarrow"), pytest.importorskip("pyarrow.parquet")


def descriptor(parquet: Path) -> dict:
    _, pq = arrow()
    return json.loads(pq.read_schema(parquet).metadata[DESCRIPTOR_KEY])


def rows_of(parquet: Path) -> list[dict]:
    _, pq = arrow()
    return pq.read_table(parquet).to_pylist()


def rewrite_parquet(folder: Path, change=None, int64: bool = False, rename: tuple[str, str] | None = None) -> Path:
    """Write the Parquet of a copy of a take again, with a changed descriptor or with int64 columns.

    `change(descriptor)` changes the descriptor in place, or returns a new one. `rename` is (old, new):
    a text to replace in the columns `source` and `reference_frame`. The processing info JSON gets the
    new `parquet_sha256`, so that only the Parquet differs from the committed case.
    """
    pa, pq = arrow()
    path = one(folder, "*_data.parquet")
    table = pq.read_table(path)
    if change is not None:
        changed = json.loads(table.schema.metadata[DESCRIPTOR_KEY])
        changed = change(changed) or changed
        text = json.dumps(changed, separators=(",", ":"), ensure_ascii=False).encode()
        table = table.replace_schema_metadata({**table.schema.metadata, DESCRIPTOR_KEY: text})
    if rename is not None:
        compute = pytest.importorskip("pyarrow.compute")
        for name in ("source", "reference_frame"):
            index = table.schema.get_field_index(name)
            table = table.set_column(index, table.schema.field(name), compute.replace_substring(table.column(name), *rename))
    if int64:
        for name in ("frame_number", "run_id"):
            index = table.schema.get_field_index(name)
            field = pa.field(name, pa.int64(), nullable=False)
            table = table.set_column(index, field, table.column(name).cast(pa.int64()))
    pq.write_table(
        table, path, compression="zstd", compression_level=3, use_dictionary=False,
        column_encoding={"value": "BYTE_STREAM_SPLIT", "value_f64": "BYTE_STREAM_SPLIT"},
    )  # fmt: skip
    info_path = one(folder, "*_recording_info.json")
    info = load_json(info_path)
    info["processed"]["parquet_sha256"] = sha256(path)
    write_json(info_path, info)
    return path


def schema_faults(parquet: Path) -> list[str]:
    """SFF-816, SFF-818 and SFF-823: the Arrow schema, the encodings and the row groups."""
    _, pq = arrow()
    file = pq.ParquetFile(parquet)
    schema = file.schema_arrow
    faults = []
    if [(field.name, str(field.type), field.nullable) for field in schema] != COLUMNS:
        faults.append("the Arrow schema is not the table of section 16")
    for group_index in range(file.metadata.num_row_groups):
        group = file.metadata.row_group(group_index)
        for column_index in range(group.num_columns):
            column = group.column(column_index)
            if column.compression != "ZSTD":
                faults.append(f"row group {group_index}, {column.path_in_schema}: the codec is {column.compression}")
            if column.path_in_schema in ("value", "value_f64"):
                if "BYTE_STREAM_SPLIT" not in column.encodings or column.has_dictionary_page:
                    faults.append(f"row group {group_index}, {column.path_in_schema}: {column.encodings}")
                if {"PLAIN_DICTIONARY", "RLE_DICTIONARY"} & set(column.encodings):
                    faults.append(f"row group {group_index}, {column.path_in_schema}: a dictionary encoding")
        rows = file.read_row_group(group_index, columns=["run_id", "sensor_group", "source", "reference_frame", "channel"])
        if len({tuple(row.values()) for row in rows.to_pylist()}) != 1:
            faults.append(f"row group {group_index} does not hold the rows of one channel")
    return faults


def run_channels(descriptor_: dict, run_id: int) -> dict[tuple, dict]:
    return {channel_key(channel): channel for channel in descriptor_["runs"][str(run_id)]["channels"]}


def row_channel(descriptor_: dict, row: dict) -> dict | None:
    key = (row["sensor_group"], row["source"], row["reference_frame"], row["channel"])
    return run_channels(descriptor_, row["run_id"]).get(key) if str(row["run_id"]) in descriptor_["runs"] else None


def row_value(channel: dict, row: dict):
    """The value of a row, from the column that the `dtype` of its channel names (SFF-820)."""
    return row["value_f64"] if channel["dtype"] == "float64" else row["value"]


def value_faults(parquet: Path) -> list[str]:
    """SFF-820 and SFF-821: each value is in the column of its `dtype`, and no value is NaN."""
    described = descriptor(parquet)
    faults = []
    for index, row in enumerate(rows_of(parquet)):
        channel = row_channel(described, row)
        if channel is None:
            faults.append(f"row {index}: no channel of the descriptor declares it")
            continue
        other = row["value"] if channel["dtype"] == "float64" else row["value_f64"]
        if other is not None:
            faults.append(f"row {index}: a value is in the column that the dtype does not name")
        value = row_value(channel, row)
        if value is not None and not math.isfinite(value):
            faults.append(f"row {index}: the value is NaN or infinite")
    return faults[:20]


def row_rule_faults(parquet: Path) -> list[str]:
    """The faults against the row rules 1 to 9 of parts/parquet-descriptor.md (SFF-822, SFF-831)."""
    described = descriptor(parquet)
    rows = rows_of(parquet)
    faults = []
    trajectories: dict[tuple, list[tuple]] = {}
    quaternions: list[tuple] = []
    points: dict[tuple, dict] = {}
    for index, row in enumerate(rows):
        channel = row_channel(described, row)
        declared = channel is not None and row["name"] in channel["names"]
        if not declared or channel["components"].get(row["component"]) != row["units"]:
            faults.append(f"rule 1, row {index}: the channel, name, component or units are not declared")
            continue
        value = row_value(channel, row)
        if row["frame_number"] < 0 or (value is not None and not math.isfinite(value)):
            faults.append(f"rule 2, row {index}")
        context = (row["run_id"], *channel_key(channel))
        key = (*context, row["name"], row["component"])
        trajectories.setdefault(key, []).append((row["frame_number"], row["timestamp_s"]))
        kind = row["channel"]
        if kind in ("ROTATIONS_LOCAL", "ROTATIONS_WORLD"):
            quaternions.append((*context, row["name"], row["frame_number"], row["component"], value))
        if kind == "TIMESTAMPS":
            good = (row["component"], row["units"], row["reference_frame"]) == ("timestamp_s", "s", None)
            if not good or value != row["timestamp_s"]:
                faults.append(f"rule 6, row {index}")
        if kind in ("OVERLAY_2D", "BOXES_2D"):
            points.setdefault((kind, *context, row["name"], row["frame_number"]), {})[row["component"]] = value
        if kind == "OVERLAY_2D" and row["source"].startswith("keypoint_model:") and row["name"].find(".") < 1:
            faults.append(f"rule 9, row {index}: the name {row['name']} has no tracker stage")
    for key, samples in trajectories.items():
        count = described["runs"][str(key[0])]["sensor_groups"][key[1]]["sample_count"]
        rising = all(a[0] < b[0] and a[1] < b[1] for a, b in zip(samples, samples[1:]))
        if len(samples) != count or not rising:
            faults.append(f"rule 3, trajectory {key}: {len(samples)} rows for sample_count {count}, rising {rising}")
    grids: dict[tuple, list] = {}
    for key, samples in trajectories.items():
        if grids.setdefault(key[:4], samples) != samples:  # (run_id, sensor_group, source, reference_frame)
            faults.append(f"rule 4, context {key[:4]}: the trajectories do not share one grid")
    for start in range(0, len(quaternions), 4):
        four = quaternions[start : start + 4]
        values = [item[-1] for item in four]
        together = len({item[:-2] for item in four}) == 1 and [item[-2] for item in four] == ["w", "x", "y", "z"]
        unit = all(v is None for v in values) or (
            None not in values and abs(math.sqrt(sum(v * v for v in values)) - 1) <= 1e-5
        )
        if not together or not unit:
            faults.append(f"rule 5: the quaternion rows at {four[0][:-2]}")
    for key, values in points.items():
        if key[0] == "OVERLAY_2D":
            visibility = values.get("visibility")
            absent = values.get("x") is None or values.get("y") is None
            good = visibility is None or 0 <= visibility <= 1
            if absent:  # SFF-831: not detected, or a frame that a realtime run skipped
                good = good and values.get("x") is None and values.get("y") is None and visibility in (0, None)
            if not good:
                faults.append(f"rule 7: the point {key[1:]}")
        elif not (all(v is None for v in values.values()) or values.get("detector_ran") in (0, 1)):
            faults.append(f"rule 8: the box {key[1:]}")
    return faults[:20]


def group_times(folder: Path, described: dict, run_id: int) -> tuple[dict, dict]:
    """The strict time of each camera frame, and the group time m of each frame of each sensor group (SFF-828)."""
    strict = strict_by_label(folder)
    members: dict[str, list[str]] = {}
    for channel in described["runs"][str(run_id)]["channels"]:
        if channel["kind"] == "TIMESTAMPS" and channel["source"].startswith("camera:"):
            members.setdefault(channel["sensor_group"], []).append(channel["source"].split(":", 1)[1])
    groups = {
        group: [(2 * sum(times) + len(times)) // (2 * len(times)) for times in zip(*(strict[label] for label in labels))]
        for group, labels in members.items()
    }
    return strict, groups


def time_faults(folder: Path, run_id: int) -> list[str]:
    """SFF-827 and SFF-828: the times of the rows of one run against the timing sidecars of a golden case."""
    parquet = one(folder, "*_data.parquet")
    described = descriptor(parquet)
    strict, groups = group_times(folder, described, run_id)
    faults = []
    for index, row in enumerate(rows_of(parquet)):
        if row["run_id"] != run_id:
            continue
        frame = row["frame_number"]
        if row["channel"] == "TIMESTAMPS" and row["source"].startswith("camera:"):
            times = strict[row["source"].split(":", 1)[1]]
        elif row["channel"] in ("OVERLAY_2D", "BOXES_2D"):
            times = strict[row["reference_frame"].split(":")[1]]  # `camera:<label>:image`
        else:
            times = groups[row["sensor_group"]]
        if not 0 <= frame < len(times):
            faults.append(f"row {index}: frame_number {frame} is not a position of a frame")
        elif row["timestamp_s"] != times[frame] / 10**9:  # the division of two integers gives the nearest float64
            faults.append(f"row {index}: timestamp_s is not the time of frame {frame}")
        elif row["channel"] == "TIMESTAMPS" and row["value_f64"] != row["timestamp_s"]:
            faults.append(f"row {index}: the value of the TIMESTAMPS row is not its time")
    return faults[:20]


def spaces_faults(folder: Path) -> list[str]:
    """SFF-829 and SFF-830 (SFT-749): the image references and the 3D reference frame of a take."""
    parquet = one(folder, "*_data.parquet")
    described = descriptor(parquet)
    faults = []
    sizes = {}
    for run_id, run in described["runs"].items():
        cameras = {s["definition"]["camera_label"]: s["definition"] for s in run["sources"].values() if s["kind"] == "camera"}
        for label, definition in cameras.items():
            frame = run["reference_frames"].get(f"camera:{label}:image")
            size = stored_size(folder / MEDIA / definition["video_filename"])
            sizes[(run_id, f"camera:{label}:image")] = size
            if frame is None or (frame["width"], frame["height"]) != size:
                faults.append(f"run {run_id}: the image reference of {label} does not have the stored size {size}")
        for channel in run["channels"]:
            if channel["kind"] == "OVERLAY_2D" and [channel["components"].get(c) for c in ("x", "y")] != ["px", "px"]:
                faults.append(f"run {run_id}: a 2D channel is not in pixels")
        world = run["reference_frames"].get("calibrated_world")
        if len(cameras) >= 2 and (world is None or (world["basis"], world["units"]) != ("blender_x_right_y_forward_z_up", "mm")):
            faults.append(f"run {run_id}: the 3D reference frame is not calibrated_world with the Blender basis, in mm")
    # Each 2D value is a pixel of the stored JPEG, before `display_rotation` (SFF-829).
    for row in rows_of(parquet):
        size = sizes.get((str(row["run_id"]), row["reference_frame"]))
        if row["channel"] == "OVERLAY_2D" and size and row["component"] in ("x", "y") and row["value"] is not None:
            if not 0 <= row["value"] < size[row["component"] == "y"]:
                faults.append(f"run {row['run_id']}: a 2D {row['component']} of {row['reference_frame']} is outside the stored frame")
                break
    return faults


def sources_and_skeletons_faults(folder: Path) -> list[str]:
    """SFF-826 and SFF-832 (SFT-750): the camera sources and the models of each run."""
    described = descriptor(one(folder, "*_data.parquet"))
    members = {"camera_key", "camera_label", "video_filename", "timing_filename", "timing_method", "inferred_offset_s"}
    faults = []
    for run_id, run in described["runs"].items():
        for name, source in run["sources"].items():
            if source["kind"] != "camera":
                continue
            definition = source["definition"]
            if set(definition) != members or name != f"camera:{definition.get('camera_label')}":
                faults.append(f"run {run_id}, {name}: the definition has {sorted(definition)}")
                continue
            for file_name in (definition["video_filename"], definition["timing_filename"]):
                if "/" in file_name or "\\" in file_name or not (folder / MEDIA / file_name).is_file():
                    faults.append(f"run {run_id}, {name}: `{file_name}` is not a file name of the media folder")
        for model_id, model in run["models"].items():
            keypoints = set(model["tracker_keypoint_names"])
            pairs = model.get("tracker_connections")
            if pairs is not None and (pairs == [] or any(set(pair) - keypoints for pair in pairs)):
                faults.append(f"run {run_id}, model {model_id}: tracker_connections is empty or has an unknown name")
            want = [
                {
                    "name": segment["name"], "parent": model["rest_pose"]["parents"][segment["name"]],
                    "proximal": segment["frame"]["origin"], "distal": segment["frame"]["primary_point"],
                }
                for segment in model["skeleton"]["segments"]
            ]  # fmt: skip
            if model.get("segment_topology") != want:
                faults.append(f"run {run_id}, model {model_id}: segment_topology is not that of SFF-832")
    if list(folder.rglob("tracker_schema.json")):
        faults.append("a tracker_schema.json exists")
    return faults


def charuco_faults(folder: Path) -> list[str]:
    """SFF-836 (SFT-753): the Parquet of a calibration take."""
    parquet = one(folder, "*_data.parquet")
    board = tomllib.loads(one(folder, "*_camera_calibration.toml").read_text(encoding="utf-8"))["metadata"]["board"]
    source = f"charuco_detector:{board['squares_x']}x{board['squares_y']}"
    rows = rows_of(parquet)
    faults = [] if len(descriptor(parquet)["runs"]) == 1 else ["the Parquet does not have one run"]
    kinds = {row["channel"] for row in rows}
    if kinds != {"TIMESTAMPS", "OVERLAY_2D"}:
        faults.append(f"the channel kinds of the rows are {sorted(kinds)}")
    for row in rows:
        if row["channel"] == "OVERLAY_2D" and (row["source"] != source or not re.fullmatch(r"corner_(0|[1-9][0-9]*)", row["name"])):
            faults.append(f"a ChArUco row has the source {row['source']} and the name {row['name']}")
            break
    return faults


# ---------------------------------------------------------------- other Parquet readers (SFT-747)


def values_sha256(rows) -> str:
    """The digest of the Parquet values that recording-files/golden/README.md defines. Each row is a sequence in column order.

    A null is 00. Another value is 01 and then: a float64 as 8 bytes and a float32 as 4 bytes (IEEE 754,
    little-endian), an integer as 8 bytes (two's complement, little-endian), a text as its UTF-8 length
    in 4 bytes (little-endian) and its UTF-8 bytes.
    """
    digest = hashlib.sha256()
    for row in rows:
        values = list(row)
        assert len(values) == len(COLUMNS)
        for value, (_, kind, _) in zip(values, COLUMNS):
            if value is None:
                digest.update(b"\x00")
                continue
            if kind == "string":
                data = value.encode()
                data = struct.pack("<I", len(data)) + data
            elif kind == "float":
                data = struct.pack("<f", value)
                assert struct.unpack("<f", data)[0] == value, "a float32 value reads back as the same value"
            else:
                data = struct.pack("<d" if kind == "double" else "<q", value)
            digest.update(b"\x01" + data)
    return digest.hexdigest()


def pyarrow_rows(parquet: Path) -> list[list]:
    """Each row of a Parquet as a list in column order. pyarrow reads."""
    return [list(row.values()) for row in rows_of(parquet)]


HYPARQUET = """
import {asyncBufferFromFile, parquetReadObjects} from 'hyparquet';
import {compressors} from 'hyparquet-compressors';
const file = await asyncBufferFromFile(process.argv[1]);
const rows = await parquetReadObjects({file, compressors});
const view = new DataView(new ArrayBuffer(8));
const floats = new Set(['timestamp_s', 'value', 'value_f64']);
const hex = (v) => { view.setFloat64(0, v, true); return [...new Uint8Array(view.buffer)].map((b) => b.toString(16).padStart(2, '0')).join(''); };
const out = rows.map((row) => Object.entries(row).map(([key, v]) => v === null || v === undefined ? null : floats.has(key) ? hex(v) : typeof v === 'bigint' ? Number(v) : v));
process.stdout.write(JSON.stringify(out));
"""


def js_adapter() -> Path | None:
    """The folder of the JavaScript adapter: `SKELLYSPECS_JS_ADAPTER` of conftest.py, or None."""
    folder = os.environ.get("SKELLYSPECS_JS_ADAPTER", "")
    return Path(folder) if folder else None


def node_package_version(name: str) -> str | None:
    """The installed version of a Node package of the JavaScript adapter, or None when it is not installed."""
    folder = js_adapter()
    package = folder / "node_modules" / name / "package.json" if folder else None
    return load_json(package)["version"] if package and package.is_file() else None


def hyparquet_rows(parquet: Path) -> list[list]:
    """The rows of a Parquet in column order, read by hyparquet through Node. The script was not run at gate 2.

    The script gives the 64 bits of each float, so the values reach Python with no change.
    """
    node = shutil.which("node")
    command = [node, "--input-type=module", "--eval", HYPARQUET, str(parquet)]
    done = subprocess.run(command, capture_output=True, check=True, cwd=js_adapter())  # noqa: S603
    floats = {name for name, kind, _ in COLUMNS if kind in ("float", "double")}
    return [
        [struct.unpack("<d", bytes.fromhex(v))[0] if name in floats and v is not None else v for v, (name, _, _) in zip(row, COLUMNS)]
        for row in json.loads(done.stdout)
    ]
