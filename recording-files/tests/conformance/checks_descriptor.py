"""The descriptor of the tracking Parquet: its structure and the writer rules of a model (parts/parquet-descriptor.md)."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from checks import FORMAT_VERSION, manifest, one
from checks_parquet import channel_key, descriptor

# ---------------------------------------------------------------- the descriptor (parts/parquet-descriptor.md)

TXT, INT, FLT, BOOL, OBJ = "text", "integer", "float", "boolean", "object"


def opt(spec):
    return ("null", spec)


def arr(spec, count: int | None = None):
    return ("array", spec, count)


def mp(spec):
    return ("map", spec)


def closed(members: dict, omit: tuple = (), defaults: tuple = ()):
    """`omit`: the members that a writer omits when empty or null. `defaults`: the members whose row gives a default."""
    return ("closed", members, frozenset(omit), frozenset(defaults))


def either(*specs):
    return ("either", specs)


_FRAME = closed({
    "origin": TXT, "primary_point": TXT, "primary_axis": arr(INT, 2), "secondary_point": opt(TXT),
    "secondary_axis": opt(arr(INT, 2)), "handedness": INT,
})  # fmt: skip
_MATERIAL = closed({"color": TXT, "opacity": FLT})
_CHANNEL = closed({
    "sensor_group": TXT, "source": TXT, "reference_frame": opt(TXT), "kind": TXT, "names": arr(TXT),
    "components": mp(TXT), "stage": TXT, "dtype": TXT,
}, defaults=("dtype",))  # fmt: skip
_CONTOURS = closed({
    **dict.fromkeys(("segment", "crown", "chin", "left_ear", "right_ear", "left_eye", "right_eye"), TXT),
    "vertical_exponent": FLT, "horizontal_exponent": FLT, "posterior_depth": FLT, "samples": INT, "nose": opt(TXT),
    "line_material": opt(_MATERIAL), "shell_material": opt(_MATERIAL), "side_material": opt(_MATERIAL),
}, defaults=(
    "vertical_exponent", "horizontal_exponent", "posterior_depth", "samples", "nose", "line_material", "shell_material",
    "side_material",
))  # fmt: skip
_PRESENTATION = closed({
    "contours": arr(_CONTOURS), "excluded_origin_edges": arr(arr(TXT, 2)), "excluded_bones": arr(TXT),
    "connection_materials": arr(closed({"group": TXT, "material": _MATERIAL})),
}, defaults=("contours", "excluded_origin_edges", "excluded_bones", "connection_materials"))  # fmt: skip
_SKELETON = closed({
    "name": TXT,
    "landmarks": arr(closed({"name": TXT, "definition": TXT, "position": arr(FLT, 3), "segment": TXT, "aliases": arr(TXT)})),
    "segments": arr(closed({
        "name": TXT, "landmarks": arr(TXT), "frame": _FRAME, "aliases": arr(TXT), "anatomical_segment": opt(TXT),
        "observation_frame": _FRAME,
    }, omit=("observation_frame",))),
    "joints": arr(closed({
        "name": TXT, "parent": TXT, "child": TXT, "connect_at": TXT, "joint_type": TXT,
        "convention": closed({"sequence": TXT, "angle_names": arr(TXT, 3), "zero_offsets": arr(FLT, 3)}, defaults=("zero_offsets",)),
    })),
    "chains": arr(closed({"name": TXT, "segments": arr(TXT), "joints": arr(TXT)})),
    "landmark_groups": arr(closed({"name": TXT, "landmark_names": arr(TXT), "tags": arr(TXT)})),
    "landmark_connections": arr(closed({"name": TXT, "pairs": arr(arr(TXT, 2)), "tags": arr(TXT)})),
    "derived_quantities": arr(TXT), "coordinate_system": TXT, "presentation": _PRESENTATION,
}, omit=("presentation",))  # fmt: skip
_GEOMETRY = closed({
    "feature_names": arr(TXT), "segment_name": TXT, "source_mesh_units": TXT, "mesh_sha256": opt(TXT),
    "reference_unit_mm": FLT, "object_to_segment_reference": arr(FLT, 16),
    "source_mesh_to_segment_reference": arr(FLT, 16), "segment_reference_to_source_mesh": arr(FLT, 16),
})  # fmt: skip
MODEL = closed({
    "model_id": TXT, "detector_type": TXT, "tracker_keypoint_names": arr(TXT), "tracker_connections": arr(arr(TXT, 2)),
    "segment_topology": arr(closed({"name": TXT, "parent": opt(TXT), "proximal": TXT, "distal": TXT})),
    "skeleton": _SKELETON,
    "rest_pose": closed({
        "name": TXT, "root_segment_name": TXT, "parents": mp(opt(TXT)), "connect_ats": mp(TXT),
        "orientations": mp(closed(dict.fromkeys("wxyz", FLT))),
    }),
    "mappings": arr(closed({
        "entries": mp(either(TXT, arr(TXT), OBJ)), "prefix": opt(TXT), "known_tracker_keypoints": opt(arr(TXT)),
        "passthrough": BOOL,
    })),
    "center_of_mass": closed({"definitions": mp(closed({
        "name": TXT, "proximal": TXT, "distal": TXT, "weights": arr(closed({"landmark": TXT, "weight": FLT})),
        "sided": BOOL,
    }, defaults=("sided",)))}),
    "segment_masses": mp(FLT), "scale_reference_name": TXT, "anchor_segment_name": opt(TXT),
    "object_geometry": opt(_GEOMETRY), "tracker_stage_path": opt(arr(TXT)),
}, omit=("tracker_connections", "object_geometry", "tracker_stage_path"), defaults=("anchor_segment_name",))  # fmt: skip
_PROVENANCE = closed({
    "attempt_id": TXT, "recorded_at": TXT, "effective_settings": OBJ, "default_settings": opt(OBJ),
    "input_signatures": mp(TXT), "software": OBJ, "output_sources": arr(TXT), "limitations": arr(TXT),
    "base_run_id": opt(INT), "base_descriptor_signature": opt(TXT), "origin": TXT, "coverage": opt(OBJ),
}, defaults=("limitations",))  # fmt: skip
_RUN = closed({
    "calibration_updates": mp(closed({
        "calibration_uuid_before": TXT, "calibration_uuid_after": TXT, "transformations": arr(OBJ),
        "recording_id": opt(TXT),
    })),
    "scale_fits": arr(closed({
        "sensor_group": TXT, "source": TXT, "reference_frame": TXT, "units": TXT, "fit": opt(OBJ), "inputs": OBJ,
    })),
    "camera_geometry": mp(arr(closed({
        "id": TXT, "camera_key": TXT, "index": INT, "image_size": arr(INT, 2),
        "intrinsics": closed(dict.fromkeys(("fx", "fy", "cx", "cy", "k1", "k2", "p1", "p2"), FLT), defaults=("k1", "k2", "p1", "p2")),
        "extrinsics": closed({"quaternion_wxyz": arr(FLT, 4), "translation": arr(FLT, 3)}),
        "world_position": arr(FLT, 3), "world_orientation": arr(arr(FLT, 3), 3),
    }, defaults=("world_position", "world_orientation")))),
    "sensor_groups": mp(closed({"clock_description": TXT, "sample_count": INT})),
    "sources": mp(closed({"kind": TXT, "definition": OBJ})),
    "reference_frames": mp(OBJ), "models": mp(MODEL), "processing": mp(OBJ), "channels": arr(_CHANNEL),
    "static_channels": arr(closed({"channel": _CHANNEL, "values": mp(mp(FLT))})),
    "checkpoints": arr(closed({"sensor_group": TXT, "stage": TXT, "signature": TXT})),
}, defaults=("calibration_updates", "scale_fits", "camera_geometry", "static_channels", "checkpoints"))  # fmt: skip
RECORDING = closed({
    "format_version": TXT, "writer": TXT, "take_uuid": TXT, "recording_id": TXT, "recording_info": OBJ,
    "runs": mp(_RUN),
})  # fmt: skip
_CAMERA_SOURCE = closed({
    "camera_key": TXT, "camera_label": TXT, "video_filename": TXT, "timing_filename": TXT, "timing_method": TXT,
    "inferred_offset_s": FLT,
})  # fmt: skip
_IMAGE_FRAME = closed({"camera_key": TXT, "calibration_camera": opt(TXT), "width": INT, "height": INT})
_PROVENANCE_SET = closed({"version": INT, "stages": mp(_PROVENANCE)})


def _number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def structure_faults(value, spec, path: str = "$", reader: bool = False) -> list[str]:
    """The structure faults of a JSON value against a type of the part ("Structure rules and writer rules").

    With `reader`, a member whose row gives a default can be absent, and a member that a writer omits
    can be null (ADR-H2HQ item 2). Else the check is the one of a writer.
    """
    if isinstance(spec, str):
        good = {
            TXT: isinstance(value, str), INT: _number(value) and float(value).is_integer(), FLT: _number(value),
            BOOL: isinstance(value, bool), OBJ: isinstance(value, dict),
        }[spec]  # fmt: skip
        return [] if good else [f"{path}: not {spec}"]
    kind = spec[0]
    if kind == "null":
        return [] if value is None else structure_faults(value, spec[1], path, reader)
    if kind == "either":
        return [] if any(not structure_faults(value, part, path, reader) for part in spec[1]) else [f"{path}: no allowed type"]
    if kind == "array":
        if not isinstance(value, list) or (spec[2] is not None and len(value) != spec[2]):
            return [f"{path}: not an array" + (f" of {spec[2]} items" if spec[2] else "")]
        return [fault for index, item in enumerate(value) for fault in structure_faults(item, spec[1], f"{path}[{index}]", reader)]
    if not isinstance(value, dict):
        return [f"{path}: not an object"]
    if kind == "map":
        return [fault for key, item in value.items() for fault in structure_faults(item, spec[1], f"{path}.{key}", reader)]
    members, omit = spec[1], spec[2]
    may_lack = omit | spec[3] if reader else omit
    faults = [f"{path}: the member {name} is missing" for name in members if name not in value and name not in may_lack]
    faults += [f"{path}: the unknown member {name}" for name in value if name not in members]
    for name, part in members.items():
        # Of the omitted members, only an array (`tracker_connections`) is "omitted when empty", not "when null".
        if name in value and not (reader and name in omit and value[name] is None and part[0] != "array"):
            faults += structure_faults(value[name], part, f"{path}.{name}", reader)
    return faults


def descriptor_structure_faults(described: dict, reader: bool = False) -> list[str]:
    """The structure faults of a whole descriptor: the root, each run, and the objects that depend on a name."""
    faults = structure_faults(described, RECORDING, reader=reader)
    for run_id, run in described.get("runs", {}).items():
        if not isinstance(run, dict):
            continue
        at = f"$.runs.{run_id}"
        for name, source in run.get("sources", {}).items():
            if isinstance(source, dict) and source.get("kind") == "camera":
                faults += structure_faults(source.get("definition"), _CAMERA_SOURCE, f"{at}.sources.{name}.definition", reader)
        for name, frame in run.get("reference_frames", {}).items():
            if re.fullmatch(r"camera:[^:]+:image", name):
                faults += structure_faults(frame, _IMAGE_FRAME, f"{at}.reference_frames.{name}", reader)
        for group, processing in run.get("processing", {}).items():
            if isinstance(processing, dict) and "stage_provenance" in processing:
                where = f"{at}.processing.{group}.stage_provenance"
                faults += structure_faults(processing["stage_provenance"], _PROVENANCE_SET, where, reader)
    return faults


def _distinct(items) -> bool:
    items = [json.dumps(item) for item in items]
    return len(items) == len(set(items))


def _floats(value):
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        for item in value:
            yield from _floats(item)
    elif isinstance(value, float):
        yield value


def _mapping_keypoints(entry) -> list[str]:
    """The keypoint names of one mapping entry, in each of its four forms."""
    def ends(value) -> list[str]:
        return [value] if isinstance(value, str) else list(value)

    if isinstance(entry, str):
        return [entry]
    if isinstance(entry, list):
        return entry
    if entry.get("form") != "anatomical_offset":
        return list(entry)
    names = list(entry["origin"]) + ends(entry["reference_length"]["from"]) + ends(entry["reference_length"]["to"])
    return names + [name for axis in entry["frame"].values() for end in ("from", "to") for name in ends(axis[end])]


def model_rule_faults(model: dict) -> list[str]:
    """The faults of one `RecordedModel` against the writer rules of the part. The structure must be good.

    The rules of `SuperquadricContours` that need the compiled volume are not checked here
    (INTERFACE_NOTES_folder.md).
    """
    faults: list[str] = []

    def rule(good: bool, text: str) -> None:
        if not good:
            faults.append(text)

    skeleton, pose = model["skeleton"], model["rest_pose"]
    landmarks = {item["name"]: item for item in skeleton["landmarks"]}
    segments = {item["name"]: item for item in skeleton["segments"]}
    joints = {item["name"]: item for item in skeleton["joints"]}
    rule(all(math.isfinite(value) for value in _floats(model)), "a float is not finite")
    rule(bool(model["model_id"] and model["detector_type"] and model["scale_reference_name"]), "an empty text")
    keypoints = model["tracker_keypoint_names"]
    rule(bool(keypoints) and _distinct(keypoints), "tracker_keypoint_names is empty or has a name two times")
    if "tracker_connections" in model:
        pairs = model["tracker_connections"]
        rule(bool(pairs) and all(set(pair) <= set(keypoints) for pair in pairs), "tracker_connections")
    topology = [
        {"name": name, "parent": pose["parents"].get(name), "proximal": item["frame"]["origin"],
         "distal": item["frame"]["primary_point"]}
        for name, item in segments.items()
    ]  # fmt: skip
    rule(model["segment_topology"] == topology, "segment_topology is not that of SFF-832")
    rule(len(model["mappings"]) >= 1, "mappings is empty")
    rule(model["anchor_segment_name"] is None or model["anchor_segment_name"] in segments, "anchor_segment_name")
    # SkeletonSnapshot
    rule(bool(skeleton["name"] and skeleton["coordinate_system"]), "skeleton: an empty text")
    for member in ("landmarks", "segments", "joints", "chains", "landmark_groups", "landmark_connections"):
        rule(_distinct(item["name"] for item in skeleton[member]), f"skeleton.{member}: a name is there two times")
    rule(bool(landmarks) and bool(segments), "skeleton: no landmark or no segment")
    quantities = {"inertia", "extrapolated_center_of_mass", "center_of_pressure", "centroidal_moment_pivot", "roll_resolution"}
    derived = skeleton["derived_quantities"]
    rule(set(derived) <= quantities and derived == sorted(derived), "derived_quantities")
    owners = [name for item in segments.values() for name in item["landmarks"]]
    rule(sorted(owners) == sorted(landmarks), "each landmark is not in the landmarks of exactly one segment")
    segment_names = {alias for item in segments.values() for alias in [item["name"], *item["aliases"]]}
    rule(all(item["segment"] in segment_names for item in landmarks.values()), "a landmark names no segment")
    rule(_distinct(alias for item in landmarks.values() for alias in [item["name"], *item["aliases"]]), "two landmarks share a name or an alias")
    for item in [*landmarks.values(), *segments.values()]:
        aliases = item["aliases"]
        rule(_distinct(aliases) and "" not in aliases and item["name"] not in aliases, f"{item['name']}: aliases")
    rule(all(item["definition"] for item in landmarks.values()), "a landmark has an empty definition")
    for name, item in segments.items():
        rule(re.fullmatch(r"[a-z][a-z0-9]*(_[a-z0-9]+)*", name) is not None, f"segment {name}: the name")
        rule(item["frame"]["primary_point"] in item["landmarks"], f"segment {name}: primary_point is not its landmark")
        origin = item["frame"]["origin"]
        if origin in item["landmarks"] and origin in landmarks:
            rule(all(abs(v) <= 1e-9 for v in landmarks[origin]["position"]), f"segment {name}: the origin is not at 0")
        observed = item.get("observation_frame")
        if observed is not None:
            rule(None not in (observed["secondary_point"], observed["secondary_axis"]), f"segment {name}: observation_frame")
        for frame in filter(None, [item["frame"], observed]):
            points = [frame["origin"], frame["primary_point"], frame["secondary_point"]]
            rule(all(point is None or point in landmarks for point in points), f"segment {name}: a frame point is no landmark")
            rule(_distinct(point for point in points if point is not None), f"segment {name}: equal frame points")
            axes = [axis for axis in (frame["primary_axis"], frame["secondary_axis"]) if axis is not None]
            rule(all(axis[0] in (0, 1, 2) and axis[1] in (1, -1) for axis in axes), f"segment {name}: an axis")
            rule(len({axis[0] for axis in axes}) == len(axes), f"segment {name}: the two axes have one index")
            rule((frame["secondary_point"] is None) == (frame["secondary_axis"] is None), f"segment {name}: secondary")
            rule(frame["handedness"] in (1, -1), f"segment {name}: handedness")
    for name, item in joints.items():
        known = item["parent"] in segments and item["child"] in segments and item["child"] != item["parent"]
        rule(known, f"joint {name}: parent or child")
        rule(item["parent"] in segments and item["connect_at"] in segments[item["parent"]]["landmarks"], f"joint {name}: connect_at")
        rule(item["joint_type"] in {"ball", "hinge", "universal", "fixed"}, f"joint {name}: joint_type")
        sequence = item["convention"]["sequence"]
        good = re.fullmatch(r"[xyz]{3}", sequence) is not None and sequence[0] != sequence[1] != sequence[2]
        rule(good and _distinct(item["convention"]["angle_names"]), f"joint {name}: convention")
        rule(pose["parents"].get(item["child"]) == item["parent"], f"joint {name}: rest_pose.parents")
        rule(pose["connect_ats"].get(item["child"]) == item["connect_at"], f"joint {name}: rest_pose.connect_ats")
    rule(_distinct(name for item in joints.values() for name in item["convention"]["angle_names"]), "two joints share an angle name")
    if joints:
        children = [item["child"] for item in joints.values()]
        rule(_distinct(children) and len(set(segments) - set(children)) == 1, "the joints do not make one tree")
        parent_of = {item["child"]: item["parent"] for item in joints.values()}
        for start in parent_of:
            seen, at = set(), start
            while at in parent_of and at not in seen:
                seen.add(at)
                at = parent_of[at]
            rule(at not in seen, f"the joints make a cycle at {start}")
    if "inertia" in derived:
        rule(all(item["anatomical_segment"] is not None for item in segments.values()), "inertia with no anatomical_segment")
    for item in skeleton["chains"]:
        good = len(item["segments"]) >= 3 and len(item["joints"]) == len(item["segments"]) - 1
        rule(good and set(item["segments"]) <= set(segments) and set(item["joints"]) <= set(joints), f"chain {item['name']}")
    for item in skeleton["landmark_groups"]:
        names = item["landmark_names"]
        rule(bool(names) and _distinct(names) and set(names) <= set(landmarks), f"landmark group {item['name']}")
        rule(_distinct(item["tags"]) and "" not in item["tags"], f"landmark group {item['name']}: tags")
    for item in skeleton["landmark_connections"]:
        good = bool(item["pairs"]) and all(a != b and {a, b} <= set(landmarks) for a, b in item["pairs"])
        rule(good and _distinct(item["tags"]) and "" not in item["tags"], f"landmark connections {item['name']}")
    presentation = skeleton.get("presentation")
    if presentation is not None:
        rule(all(set(pair) <= set(segments) for pair in presentation["excluded_origin_edges"]), "excluded_origin_edges")
        rule(set(presentation["excluded_bones"]) <= set(segments), "excluded_bones")
        groups = [item["group"] for item in presentation["connection_materials"]]
        rule(_distinct(groups) and set(groups) <= {item["name"] for item in skeleton["landmark_connections"]}, "connection_materials")
        materials = [item["material"] for item in presentation["connection_materials"]]
        for contour in presentation["contours"]:
            at = f"contours of {contour['segment']}"
            materials += [contour[m] for m in ("line_material", "shell_material", "side_material") if contour[m]]
            points = ["crown", "chin", "left_ear", "right_ear", "left_eye", "right_eye"]
            own = segments.get(contour["segment"], {}).get("landmarks", [])
            named_points = [contour[point] for point in points] + ([contour["nose"]] if contour["nose"] else [])
            if contour["segment"] not in segments or not set(named_points) <= set(own) & set(landmarks):
                faults.append(f"{at}: the segment or a landmark")
                continue
            exponents = [contour[m] for m in ("vertical_exponent", "horizontal_exponent", "posterior_depth")]
            rule(all(0.2 <= value <= 2 for value in exponents) and 16 <= contour["samples"] <= 256, f"{at}: a range")
            x, y, z = ({point: landmarks[contour[point]]["position"][axis] for point in points} for axis in range(3))
            ears_z, eyes_z = (z["left_ear"] + z["right_ear"]) / 2, (z["left_eye"] + z["right_eye"]) / 2
            rule(z["crown"] > z["chin"], f"{at}: the crown is not above the chin")
            rule(z["chin"] < ears_z < z["crown"] and z["chin"] < eyes_z < z["crown"], f"{at}: the ears or the eyes")
            rule(x["left_ear"] != x["right_ear"], f"{at}: the ears have one x")
            rule(y["left_eye"] + y["right_eye"] > y["left_ear"] + y["right_ear"], f"{at}: the eyes are behind the ears")
        for material in materials:
            good = re.fullmatch(r"#[0-9a-fA-F]{6}", material["color"]) is not None and 0 <= material["opacity"] <= 1
            rule(good, f"the material {material}")
    # RestPoseSnapshot
    rule(pose["root_segment_name"] in segments, "rest_pose: the root is no segment")
    roots = [name for name, parent in pose["parents"].items() if parent is None]
    rule(set(pose["parents"]) == set(segments) and roots == [pose["root_segment_name"]], "rest_pose.parents")
    rule(all(parent is None or parent in segments for parent in pose["parents"].values()), "rest_pose.parents: a parent")
    rule(set(pose["connect_ats"]) == {item["child"] for item in joints.values()}, "rest_pose.connect_ats: the keys")
    rule(set(pose["orientations"]) == set(segments), "rest_pose.orientations: the keys")
    for name, q in pose["orientations"].items():
        rule(abs(math.sqrt(sum(q[c] ** 2 for c in "wxyz")) - 1) <= 1e-9, f"rest_pose.orientations.{name}: not unit")
    # TrackerMappingSnapshot
    for index, mapping in enumerate(model["mappings"]):
        at = f"mappings[{index}]"
        known = mapping["known_tracker_keypoints"]
        rule(set(mapping["entries"]) <= set(landmarks), f"{at}: a key of entries is no landmark")
        if mapping["passthrough"]:
            rule(mapping["entries"] == {} and bool(known), f"{at}: passthrough")
        if known is not None:
            rule(known == sorted(known), f"{at}: known_tracker_keypoints is not sorted")
            prefix = mapping["prefix"] or ""
            used = {prefix + name for entry in mapping["entries"].values() for name in _mapping_keypoints(entry)}
            rule(used <= set(known), f"{at}: a keypoint of entries is not in known_tracker_keypoints")
        for landmark, entry in mapping["entries"].items():
            if isinstance(entry, dict) and entry.get("form") == "anatomical_offset":
                good = set(entry) == {"form", "origin", "frame", "offset", "reference_length"} and len(entry["frame"]) == 2
                kinds = sorted(axis.get("kind") for axis in entry["frame"].values()) if good else []
                rule(good and kinds == ["approximate", "exact"] and bool(entry["origin"] and entry["offset"]), f"{at}.{landmark}")
            else:
                rule(bool(entry), f"{at}.{landmark}: an empty entry")
    # CenterOfMassDefinitions and segment_masses
    definitions = model["center_of_mass"]["definitions"]
    rule(bool(definitions) and all(key == item["name"] for key, item in definitions.items()), "center_of_mass: the keys")
    expanded = []
    for item in definitions.values():
        weights = [weight["weight"] for weight in item["weights"]]
        rule(bool(weights) and all(w > 0 for w in weights) and abs(sum(weights) - 1) <= 1e-6, f"center_of_mass {item['name']}: weights")
        for side in ("left_", "right_") if item["sided"] else ("",):
            expanded.append(side + item["name"])
            names = [item["proximal"], item["distal"], *(weight["landmark"] for weight in item["weights"])]
            rule({side + name for name in names} <= set(landmarks), f"center_of_mass {side}{item['name']}: a landmark")
    masses = model["segment_masses"]
    rule(sorted(masses) == sorted(expanded) and all(mass > 0 for mass in masses.values()), "segment_masses")
    geometry = model.get("object_geometry")
    rule(geometry is None or geometry["reference_unit_mm"] > 0, "object_geometry.reference_unit_mm")
    return faults


def descriptor_faults(folder: Path) -> list[str]:
    """SFF-817, SFF-824 and SFF-825 (SFT-746): the descriptor of the Parquet of a take validates against the part."""
    described = descriptor(one(folder, "*_data.parquet"))
    faults = descriptor_structure_faults(described)
    if faults:
        return faults
    if "selected_run_id" in described:
        faults.append("the descriptor has selected_run_id")
    listed = manifest(folder)
    if (described["take_uuid"], described["recording_id"]) != (listed["take_uuid"], listed["recording_name"]):
        faults.append("take_uuid or recording_id is not that of the take")
    if described["format_version"] != FORMAT_VERSION or not described["writer"]:
        faults.append("the format version or the writer")
    for run_id, run in described["runs"].items():
        at = f"run {run_id}"
        keys = [channel_key(c) for c in run["channels"]] + [channel_key(s["channel"]) for s in run["static_channels"]]
        if len(keys) != len(set(keys)):
            faults.append(f"{at}: two channels have one key")
        for channel in run["channels"]:
            known = channel["sensor_group"] in run["sensor_groups"] and channel["source"] in run["sources"]
            framed = channel["reference_frame"] is None or channel["reference_frame"] in run["reference_frames"]
            if not known or not framed or channel["dtype"] != ("float64" if channel["kind"] == "TIMESTAMPS" else channel["dtype"]):
                faults.append(f"{at}: the channel {channel_key(channel)}")
            if channel["dtype"] not in ("float32", "float64"):
                faults.append(f"{at}: the dtype of {channel_key(channel)}")
        for model_id, model in run["models"].items():
            if model["model_id"] != model_id:
                faults.append(f"{at}: models[{model_id}].model_id")
            faults += [f"{at}, model {model_id}: {fault}" for fault in model_rule_faults(model)]
    return faults
