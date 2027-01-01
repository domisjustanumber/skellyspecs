"""The check of the parity files of a model: `parity.yaml` and its array files (ADR-T41E).

The manifest of a model of a chain reference has one more key, `chain_check` (ADR-BJ1D,
ADR-5WFS, ADR-DP0T, ADR-2R1V): `model-sidecars/model-addition-workflow/parity.md`, "Manifest".
"""

from __future__ import annotations

import ast
import hashlib
import math
import re
import zipfile
from pathlib import Path

from plain_data import read_yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
SHA40 = re.compile(r"^[0-9a-f]{40}$")
SHA64 = re.compile(r"^[0-9a-f]{64}$")

PARITY_LIMIT = 512 * 1024  # ADR-5NVK
PARITY_ARRAY_FILE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]*\.(fp32|fp16)\.npz$")
PARITY_KEYS = {"parity_format", "exporter", "commit", "script", "upstream", "onnx_runtime", "seed", "images", "files"}
PARITY_OPTIONAL_KEYS = {"chain_check"}  # ADR-BJ1D: only for a model of a chain reference
CHAIN_TEXT_KEYS = {"pipeline", "inputs", "environment"}
CHAIN_KEYS = CHAIN_TEXT_KEYS | {"models", "final_outputs", "controls", "source_checks"}
# A check beside a part, and its keys: only when the user set its limits (ADR-DP0T, ADR-2R1V).
CHAIN_BESIDE_KEYS = {"copy_check": {"copied", "code", "final_outputs"}, "same_frame_check": {"port", "code", "final_outputs"}}
CHAIN_OPTIONAL_KEYS = set(CHAIN_BESIDE_KEYS)
CHAIN_OLD_KEYS = {"pairing", "final_output", "parts"}  # of the chain run, before ADR-DP0T
# The key of a final output: a port reference of `tracker-pipelines/graph.md`, with no `@prev`.
CHAIN_PORT = re.compile(r"^[a-z][a-z0-9_-]*\.[a-z][a-z0-9_]*$")
CHAIN_OUTPUT_KEYS = {"model", "upstream_output", "pairing", "depth", "class", "parts"}  # of one final output (ADR-DP0T)
CHAIN_PARTS = ("image", "stepwise")  # `image` for each final output; `stepwise` only for a pipeline with an `@prev` input
CHAIN_QUANTITIES = {"median", "p95", "missing", "extra"}  # each part of each final output has these
# The quantities that a part also has when the final output says that the run compares `z` or the class.
CHAIN_OUTPUT_QUANTITIES = {"depth": {"depth_median", "depth_p95"}, "class": {"other_class"}}
CHAIN_COUNTS = {"upstream", "sidecar", "pairs"}  # of a part: a part with no instance or no pair compares nothing
# `missing` and `extra` have four decimal places or more: one half of the fourth place, and the error of a float.
CHAIN_RATE_TOLERANCE = 0.00005 + 1e-12
CHAIN_CONTROL_KEYS = {"value", "wrong", "measured"}
CHAIN_SOURCE_CHECK_KEYS = CHAIN_CONTROL_KEYS | {"source"}  # ADR-5WFS
# A key of `final_limit` of a top-down `coordinate` file and its final array; `keypoint` always (ADR-BJ1D, ADR-P1QC).
COORDINATE_LIMITS = {"depth": "final_depth", "crop_score": "final_crop_score", "binary_class": "final_binary_class", "keypoint_score": "final_keypoint_scores"}
RAW_LIMIT_KINDS = {"box", "score", "keypoint", "keypoint_score"}  # the keys of a mapping of `raw_limit` (ADR-5DVQ, ADR-P1QC)
PARITY_FILE_KEYS = {"path", "sha256", "raw_limit", "final_limit", "inputs"}
PARITY_IMAGE_KEYS = ({"key", "source", "id", "sha256", "stop_gap"}, {"key", "made", "pixels_sha256", "stop_gap"})
# The standard parity image set (ADR-Z6JT): the only dataset images of a `parity.yaml`.
PARITY_IMAGES = "model-sidecars/model-addition-workflow/parity-images.yaml"


def _npy_header(archive: zipfile.ZipFile, member: str) -> dict:
    """Return the header of the `.npy` member: `descr` and `shape`. It is empty for a member that is not one."""
    with archive.open(member) as handle:
        head = handle.read(12)
        size = int.from_bytes(head[8:10] if head[6:7] == b"\x01" else head[8:12], "little")
        text = (head[10:] if head[6:7] == b"\x01" else b"") + handle.read(size)
    header = ast.literal_eval(text[:size].decode("latin-1"))
    return header if member.endswith(".npy") and head[:6] == b"\x93NUMPY" and isinstance(header.get("descr"), str) else {}


def _npz_problems(path: Path) -> list[str]:
    """Return why the array file `path` is not a zip of plain `.npy` arrays. It loads no array."""
    try:
        with zipfile.ZipFile(path) as archive:
            for member in archive.namelist():
                if "O" in _npy_header(archive, member).get("descr", "O"):
                    return [f"{member} is not a plain array: an array file holds only numeric .npy arrays"]
    except (zipfile.BadZipFile, ValueError, SyntaxError, AttributeError, OSError):
        return ["not a readable .npz file"]
    return []


def decision_passes(stored: float, threshold: float, limit: float, package: bool) -> bool:
    """Return whether a decision of the package passes check 1 or 2 of the top-down `coordinate` gate (ADR-BJ1D).

    `package` is the decision of the package: the instance is present, or its class is `high`.
    It must be the result of the rule of the sidecar on the stored upstream value: the strict
    comparison with the threshold, with float32 values. Within `limit` of the threshold, each
    decision passes. A stored NaN gives not present.
    """
    return abs(stored - threshold) <= limit or package == (stored > threshold)


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _numbers(value: object) -> bool:
    # A limit that is not finite is no limit: `.inf` in YAML.
    return isinstance(value, dict) and all(isinstance(number, (int, float)) and not isinstance(number, bool) and number >= 0 and math.isfinite(number) for number in value.values())


def _part_problems(where: str, part: object, wanted: set[str]) -> tuple[list[str], bool]:
    """Return the findings of one `{limit, measured, counts}` mapping, and whether its `limit` has the form."""
    if not (isinstance(part, dict) and set(part) == {"limit", "measured", "counts"} and _numbers(part["limit"]) and set(part["limit"]) == wanted):
        return [f"{where} must have limit, measured and counts, and limit must have a finite number for exactly {sorted(wanted)}"], False
    problems = []
    counts = part["counts"]
    counted = isinstance(counts, dict) and set(counts) == CHAIN_COUNTS and all(type(count) is int and count >= 1 for count in counts.values()) and counts["pairs"] <= min(counts["upstream"], counts["sidecar"])
    if not counted:
        problems.append(f"{where}: counts must have a whole number of 1 or more for exactly {sorted(CHAIN_COUNTS)}, and pairs is not above upstream or sidecar")
    if not (_numbers(part["measured"]) and set(part["measured"]) == wanted):
        return [*problems, f"{where}: measured must have a number for each key of limit"], True
    if counted:
        for key, side in (("missing", "upstream"), ("extra", "sidecar")):
            rate = (counts[side] - counts["pairs"]) / counts["upstream"]
            if abs(part["measured"][key] - rate) > CHAIN_RATE_TOLERANCE:
                problems.append(f"{where}: the measured {key} does not agree with counts: ({side} - pairs) / upstream is {rate:.4f}")
    return problems + [f"{where}: the measured {key} is above its limit" for key in sorted(wanted) if part["measured"][key] > part["limit"][key]], True


def _control_values(measured: object, limits: dict[str, dict[str, dict]], whole: bool) -> list[tuple[float, float]] | None:
    """Return each measured quantity of a control with its limit, or None when `measured` does not have the form.

    `measured` names one final output or more, and one part or more of each: only a part that the
    final output has. With `whole`, it has each quantity of the part. Else it has one or more.
    """
    if not (isinstance(measured, dict) and measured and set(measured) <= set(limits)):
        return None
    pairs = []
    for output, parts in measured.items():
        if not (isinstance(parts, dict) and parts and set(parts) <= set(limits[output])):
            return None
        for part, values in parts.items():
            limit = limits[output][part]
            if not (_numbers(values) and values and (set(values) == set(limit) if whole else set(values) <= set(limit))):
                return None
            pairs += [(value, limit[key]) for key, value in values.items()]
    return pairs


def _chain_problems(data: dict) -> list[str]:
    """Return the findings of `chain_check`, the record of the chain run of a chain reference (ADR-BJ1D, ADR-DP0T).

    The chain run has one final output or more. The key of each one is its port. Each one names
    its model, which is a model of `models`, and the last model of `models` is the model of one
    final output or more. `models` has each model one time. Each part of a final output has a
    limit for each of its quantities: also for the depth and for the class when the final output
    says that the run compares them. Each limit is a finite number. Each measured quantity must
    be at its limit or below it. Each part has its counts: one instance or more of each side, and
    one pair or more. The measured `missing` and `extra` agree with the counts. When one final output has the part `stepwise` or the key `no_stepwise`, each
    final output has exactly one of the two, and one or more have the part: a final output with no
    part `stepwise` needs the stepwise run of another one. `no_stepwise` gives the reason. Each
    negative control must fail in one part or more: one or more of its measured quantities must be above the limit of their final
    output in their part. A control that fails in no part is an item of `source_checks`, with the
    line of the upstream source that gives its value (ADR-5WFS): it has each quantity of each of
    its parts, for each final output that has the part, and none is above its limit. A copy check
    names only a part that its final output has: it does not replace a part. It has its own
    limits and counts. A same-frame check names the port of the one final output with `no_stepwise`,
    and it compares only a final output that has the part `stepwise`, with the rules of a copy
    check in that part (ADR-2R1V).
    """
    if "chain_check" not in data:
        return []
    check = data["chain_check"]
    if not (isinstance(check, dict) and set(check) - CHAIN_OPTIONAL_KEYS == CHAIN_KEYS and all(_text(check[key]) for key in CHAIN_TEXT_KEYS)):
        old = f". The keys {sorted(CHAIN_OLD_KEYS & set(check))} are of the form before ADR-DP0T: final_outputs replaces {sorted(CHAIN_OLD_KEYS)}" if isinstance(check, dict) and CHAIN_OLD_KEYS & set(check) else ""
        return [f"parity.yaml chain_check must have exactly the keys {sorted(CHAIN_KEYS)}, and each of {sorted(CHAIN_OPTIONAL_KEYS)} is optional: each of {sorted(CHAIN_TEXT_KEYS)} is a string that is not empty{old}"]
    problems = []
    models, outputs, controls, checks = check["models"], check["final_outputs"], check["controls"], check["source_checks"]
    if not (isinstance(models, list) and len(models) >= 2 and all(map(_text, models)) and len(set(models)) == len(models)):
        return ["parity.yaml chain_check models must list two or more models, each one time"]
    if not (isinstance(outputs, dict) and outputs and all(isinstance(name, str) and CHAIN_PORT.match(name) for name in outputs)):
        return ["parity.yaml chain_check final_outputs must have one final output or more: each key is the port of a final output, <node id>.<port name> with no @prev"]
    limits: dict[str, dict[str, dict]] = {}  # final output -> part -> limit
    for name in sorted(outputs):
        output = outputs[name]
        if not (
            isinstance(output, dict) and set(output) - {"no_stepwise"} == CHAIN_OUTPUT_KEYS and _text(output["pairing"]) and _text(output["upstream_output"])
            and all(isinstance(output[key], bool) for key in CHAIN_OUTPUT_QUANTITIES) and _text(output.get("no_stepwise", "x"))
        ):
            return [*problems, f"parity.yaml chain_check final_outputs.{name} must have exactly the keys {sorted(CHAIN_OUTPUT_KEYS)}, and no_stepwise is optional: depth and class are booleans, and upstream_output, pairing and no_stepwise are strings that are not empty"]
        if output["model"] not in models:
            problems.append(f"parity.yaml chain_check final_outputs.{name}: model must be a model of models")
        parts = output["parts"]
        if not (isinstance(parts, dict) and "image" in parts and set(parts) <= set(CHAIN_PARTS)):
            return [*problems, f"parity.yaml chain_check final_outputs.{name} parts must have the part image, and can have only the parts {list(CHAIN_PARTS)}"]
        if "stepwise" in parts and "no_stepwise" in output:
            problems.append(f"parity.yaml chain_check final_outputs.{name} has the part stepwise and no_stepwise: only one of the two")
        wanted = CHAIN_QUANTITIES.union(*(keys for key, keys in CHAIN_OUTPUT_QUANTITIES.items() if output[key]))
        for part in sorted(parts):
            found, formed = _part_problems(f"parity.yaml chain_check final_outputs.{name} parts.{part}", parts[part], wanted)
            if not formed:
                return [*problems, *found]
            problems += found
        limits[name] = {part: parts[part]["limit"] for part in parts}
    if models[-1] not in [output["model"] for output in outputs.values()]:
        problems.append("parity.yaml chain_check: the last model of models must be the model of one final output or more")
    looped = {name for name, output in outputs.items() if "stepwise" in output["parts"] or "no_stepwise" in output}
    if looped and looped != set(outputs):
        problems.append(f"parity.yaml chain_check: a final output has the part stepwise or no_stepwise, so each one must have one of the two: {sorted(set(outputs) - looped)}")
    if looped and not any("stepwise" in parts for parts in limits.values()):
        problems.append("parity.yaml chain_check: no_stepwise needs one final output or more with the part stepwise")
    for key in sorted(CHAIN_OPTIONAL_KEYS & set(check)):
        beside, texts = check[key], CHAIN_BESIDE_KEYS[key] - {"final_outputs"}
        records = beside.get("final_outputs") if isinstance(beside, dict) else None
        if not (isinstance(beside, dict) and set(beside) == CHAIN_BESIDE_KEYS[key] and all(_text(beside[name]) for name in texts) and isinstance(records, dict) and records and set(records) <= set(outputs)):
            problems.append(f"parity.yaml chain_check {key} must have exactly the keys {sorted(CHAIN_BESIDE_KEYS[key])}: {' and '.join(sorted(texts))} are strings that are not empty, and final_outputs has one key or more of final_outputs")
            continue
        same_frame = key == "same_frame_check"
        if same_frame:
            if "no_stepwise" not in outputs.get(beside["port"], ()):
                problems.append("parity.yaml chain_check same_frame_check: port must be the port of a final output with no_stepwise")
            if sum("no_stepwise" in output for output in outputs.values()) > 1:
                problems.append("parity.yaml chain_check same_frame_check: a chain run with two or more final outputs with no_stepwise has no same-frame check")
            records = {name: {"stepwise": record} for name, record in records.items()}  # it compares each final output in its part `stepwise`
        for name in sorted(records):
            parts = records[name]
            if not (isinstance(parts, dict) and parts and set(parts) <= set(limits[name])):
                rule = "must be a final output that has the part stepwise: the check does not replace that part" if same_frame else "must have one part or more of the parts of that final output: a copy check does not replace a part"
                problems.append(f"parity.yaml chain_check {key} final_outputs.{name} {rule}")
                continue
            for part in sorted(parts):
                where = f"parity.yaml chain_check {key} final_outputs.{name}" + ("" if same_frame else f".{part}")
                problems += _part_problems(where, parts[part], set(limits[name][part]))[0]
    if not (isinstance(controls, list) and controls):
        return [*problems, "parity.yaml chain_check controls must have one negative control or more"]
    for number, control in enumerate(controls, 1):
        values = _control_values(control.get("measured"), limits, whole=False) if isinstance(control, dict) else None
        if not (isinstance(control, dict) and set(control) == CHAIN_CONTROL_KEYS and _text(control["value"]) and _text(control["wrong"]) and values is not None):
            problems.append(f"parity.yaml chain_check controls[{number}] must have exactly the keys {sorted(CHAIN_CONTROL_KEYS)}: measured has, for one final output or more and one of its parts or more, a number for one or more keys of its limit")
        elif not any(value > limit for value, limit in values):
            problems.append(f"parity.yaml chain_check controls[{number}] fails in no part: no measured quantity is above its limit")
    if not isinstance(checks, list):
        return [*problems, "parity.yaml chain_check source_checks must be a list: [] when each control fails"]
    proven = [control["value"] for control in controls if isinstance(control, dict) and _text(control.get("value"))]
    for number, item in enumerate(checks, 1):
        values = _control_values(item.get("measured"), limits, whole=True) if isinstance(item, dict) else None
        if not (isinstance(item, dict) and set(item) == CHAIN_SOURCE_CHECK_KEYS and all(_text(item[key]) for key in CHAIN_SOURCE_CHECK_KEYS - {"measured"}) and values is not None):
            problems.append(f"parity.yaml chain_check source_checks[{number}] must have exactly the keys {sorted(CHAIN_SOURCE_CHECK_KEYS)}: measured has, for one final output or more and one of its parts or more, a number for each key of its limit")
        elif any(value > limit for value, limit in values):
            problems.append(f"parity.yaml chain_check source_checks[{number}] fails in a part: it is an item of controls")
        elif any(part in limits[name] and part not in item["measured"].get(name, ()) for parts in item["measured"].values() for part in parts for name in limits):
            problems.append(f"parity.yaml chain_check source_checks[{number}] names a part and not each final output of that part: an output that it leaves out can be above its limit")
        elif item["value"] in proven:
            problems.append(f"parity.yaml chain_check source_checks[{number}] is also a value of controls, or is two times in source_checks")
        else:
            proven.append(item["value"])
    return problems


def _array_problems(path: Path, item: dict, chain: bool) -> list[str]:
    """Return the findings of the arrays of the array file `path` against its item of `files`.

    An item array has the name `<item key>__<kind>`. Each item of `inputs`, and no other key, has
    each kind of item array of the file: the gate does not look at an image that `inputs` does not
    list. Each raw array but `raw_rows` has its limit in `raw_limit`, and the keypoints of a row
    have theirs in `final_limit`. An `accepted_` array fits its final array. A value of `raw_limit` is a number of 0 or more, or a mapping from
    the kinds of `RAW_LIMIT_KINDS` to such numbers (ADR-P1QC): a wrong key gives a value no limit.
    The function does not read the sidecar. Thus it does not know which output needs a mapping:
    the gate checks that. The function reads the type and the shape of an array from its header.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            arrays = {member.removesuffix(".npy"): _npy_header(archive, member) for member in archive.namelist()}
    except (zipfile.BadZipFile, ValueError, SyntaxError, AttributeError, OSError):
        return []  # `_npz_problems` reports the file
    kinds: dict[str, set[str]] = {}
    for name in arrays:
        key, mark, kind = name.rpartition("__")
        if mark:
            kinds.setdefault(kind, set()).add(key)
    items = set(item["inputs"]) if isinstance(item["inputs"], dict) else set()
    raw_limit, limit = (item[key] if isinstance(item[key], dict) else {} for key in ("raw_limit", "final_limit"))
    with_arrays = set().union(*kinds.values())
    problems = [f"the item keys of the arrays are not the keys of inputs: {sorted(with_arrays ^ items)}"] if with_arrays != items else []
    problems += [f"each item must have the array <item key>__{kind}: {sorted(with_arrays - keys)}" for kind, keys in sorted(kinds.items()) if keys != with_arrays]
    problems += [f"raw_limit must have the key {kind[4:]}: the limit of the array <item key>__{kind}" for kind in sorted(kinds) if kind.startswith("raw_") and kind != "raw_rows" and kind[4:] not in raw_limit]
    problems += [
        f"raw_limit {name} must be a number of 0 or more, or a mapping from the kinds {sorted(RAW_LIMIT_KINDS)} to such numbers"
        for name, value in raw_limit.items()
        if not (_numbers({name: value}) or (_numbers(value) and value and set(value) <= RAW_LIMIT_KINDS))
    ]
    for kind, key in (("final_row_keypoints", "keypoint"), ("final_row_keypoint_scores", "keypoint_score")):
        if kind in kinds and key not in limit:
            problems.append(f"final_limit must have the key {key}: the limit of the array <item key>__{kind}")
    # The changed reference of an accepted difference (ADR-Z8BV, ADR-DAB4). Only the arrays of rows can have another number of rows.
    for kind in sorted(kinds):
        final = kind.replace("accepted_", "final_", 1)
        for key in sorted(kinds[kind]) if kind.startswith("accepted_") else ():
            new, old = arrays[f"{key}__{kind}"], arrays.get(f"{key}__{final}")
            first = 1 if "final_boxes" in kinds else 0
            if old is None:
                problems.append(f"{key}__{kind} takes the place of no array: {key}__{final} is missing")
            elif new["descr"] != old["descr"] or len(new["shape"]) != len(old["shape"]) or new["shape"][first:] != old["shape"][first:]:
                problems.append(f"{key}__{kind} must have the type and the {'columns' if first else 'shape'} of {key}__{final}")
    if "final_boxes" in kinds and any(kind.startswith("accepted_") for kind in kinds):
        for key in sorted(with_arrays):
            used = {kind: arrays.get(f"{key}__accepted_{kind[6:]}", arrays.get(f"{key}__{kind}")) for kind in kinds if kind.startswith("final_")}
            if len({array["shape"][:1] for array in used.values() if array}) > 1:
                problems.append(f"the arrays of {key} that the gate uses must have the same number of rows: each __accepted_ array, and each __final_ array with no __accepted_ array")
    if chain:
        # The upstream program gives no final value for the input tensor of an item (ADR-BJ1D, ADR-DP0T).
        if limit or item["final_limit"] != {} or any(kind.startswith("final_") for kind in kinds):
            problems.append("a file of a model of a chain reference has no final array, and its final_limit is {}")
        return problems
    # A top-down model with the `coordinate` decode (ADR-BJ1D).
    if "roi" not in kinds and not ("keypoint" in limit and "box" not in limit):
        return problems
    wanted = {"keypoint"} | {key for key, kind in COORDINATE_LIMITS.items() if kind in kinds}
    if set(limit) != wanted:
        problems.append(f"final_limit must have exactly the keys {sorted(wanted)}: keypoint, and one for each other kind of final array")
    for kind, shape, right in (("roi", "(5)", lambda s: s == (5,)), ("final_keypoints", "(P, 2)", lambda s: len(s) == 2 and s[1] == 2)):
        if kind not in kinds:
            problems.append(f"the file must have the array <item key>__{kind}")
        for key in sorted(kinds.get(kind, ())):
            header = arrays[f"{key}__{kind}"]
            if header.get("descr", "")[1:] != "f8" or not right(header.get("shape", ())):
                problems.append(f"{key}__{kind} must be float64 with the shape {shape}")
    return problems


def _image_set_problems(images: list, repo: Path) -> list[str]:
    """Return the findings of the images of a `parity.yaml` against the standard parity image set (ADR-Z6JT).

    A dataset image must be in the list `PARITY_IMAGES`, with the `source`, the `id` and the
    `sha256` of the list. Each item of `from` of a made image must be an image of the list: a key
    or an `id` of the list, or the key of a dataset image of the manifest.
    """
    try:
        listed, problem = read_yaml(repo, PARITY_IMAGES)
    except OSError:
        listed, problem = None, PARITY_IMAGES
    if problem or not isinstance(listed, dict) or not isinstance(listed.get("images"), list):
        return [f"{PARITY_IMAGES} is not a readable list of the standard parity image set"]
    by_id = {image["id"]: image for image in listed["images"]}
    names = {image["key"] for image in listed["images"]} | set(by_id)
    problems = []
    for number, image in enumerate(images, 1):
        if not isinstance(image, dict) or set(image) not in PARITY_IMAGE_KEYS:
            continue  # the key check of `parity_problems` reports it
        if "source" in image:
            known = by_id.get(image["id"])
            if image["source"] != listed["source"] or known is None or known["sha256"] != image["sha256"]:
                problems.append(f"parity.yaml images[{number}] is not an image of {PARITY_IMAGES}, with its source, id and sha256")
            else:
                names.add(image["key"])
    for number, image in enumerate(images, 1):
        made = image.get("made") if isinstance(image, dict) and set(image) in PARITY_IMAGE_KEYS else None
        sources = made.get("from", []) if isinstance(made, dict) else []
        for source in sources if isinstance(sources, list) else [sources]:
            if not isinstance(source, (str, int)) or source not in names:
                problems.append(f"parity.yaml images[{number}]: from {source!r} is not an image of {PARITY_IMAGES}")
    return problems


def parity_problems(folder: Path, repo: Path = REPO_ROOT) -> list[str]:
    """Return the findings of the reference files in `folder`: a `parity/` folder or its tracked copy (ADR-T41E).

    The folder holds `parity.yaml` and one `<size>.<precision>.npz` for each item of `files`. Each
    array file has the SHA-256 of its item, is 512 KiB or smaller and holds only numeric arrays.
    Each dataset image is an image of the standard parity image set (`_image_set_problems`).
    The function uses only the standard library and YAML. It loads no array and runs no code.
    """
    names = sorted(path.relative_to(folder).as_posix() for path in folder.rglob("*") if path.is_file())
    data, problem = read_yaml(folder, "parity.yaml") if "parity.yaml" in names else (None, "parity.yaml is missing")
    if problem:
        return [problem]
    if not isinstance(data, dict) or set(data) - PARITY_OPTIONAL_KEYS != PARITY_KEYS or data["parity_format"] != 2:
        return [f"parity.yaml must have exactly the keys {sorted(PARITY_KEYS)}, with parity_format 2; {sorted(PARITY_OPTIONAL_KEYS)} is optional"]
    problems = [] if SHA40.match(str(data["commit"])) else ["parity.yaml commit must be 40 hex digits"]
    problems += _chain_problems(data)
    if not isinstance(data["images"], list) or not isinstance(data["files"], list):
        return [*problems, "parity.yaml images and files must be lists"]
    for number, image in enumerate(data["images"], 1):
        if not isinstance(image, dict) or set(image) not in PARITY_IMAGE_KEYS:
            problems.append(f"parity.yaml images[{number}] must have the keys of a dataset image or of a made image")
        elif not SHA64.match(str(image.get("sha256", image.get("pixels_sha256")))):
            problems.append(f"parity.yaml images[{number}] must have a SHA-256 of 64 hex digits")
    problems += _image_set_problems(data["images"], repo)
    listed = set()
    for number, item in enumerate(data["files"], 1):
        if not isinstance(item, dict) or set(item) != PARITY_FILE_KEYS or not PARITY_ARRAY_FILE.match(str(item["path"])):
            problems.append(f"parity.yaml files[{number}] must have exactly the keys {sorted(PARITY_FILE_KEYS)}, with the path <size>.<precision>.npz")
            continue
        listed.add(item["path"])
        path = folder / item["path"]
        if not path.is_file():
            problems.append(f"{item['path']}: named in parity.yaml, not in the folder")
            continue
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != item["sha256"]:
            problems.append(f"{item['path']}: does not have the sha256 of parity.yaml")
        if len(content) > PARITY_LIMIT:
            problems.append(f"{item['path']}: an array file must be 512 KiB or smaller")
        unreadable = _npz_problems(path)
        problems += [f"{item['path']}: {p}" for p in unreadable or _array_problems(path, item, "chain_check" in data)]
    problems += [f"{name}: not parity.yaml and not an array file of parity.yaml" for name in names if name not in listed | {"parity.yaml"}]
    return problems
