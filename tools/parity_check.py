"""The check of the parity files of a model: `parity.yaml` and its array files (ADR-T41E).

The manifest of a model of a chain reference has one more key, `chain_check` (ADR-BJ1D,
ADR-5WFS): `model-sidecars/model-addition-workflow/parity.md`, "Manifest".
"""

from __future__ import annotations

import ast
import hashlib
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
CHAIN_TEXT_KEYS = {"pipeline", "inputs", "environment", "pairing"}
CHAIN_KEYS = CHAIN_TEXT_KEYS | {"models", "final_output", "parts", "controls", "source_checks"}
CHAIN_PARTS = ("image", "stepwise")  # `image` in each chain run; `stepwise` only for a pipeline with an `@prev` input
CHAIN_QUANTITIES = {"median", "p95", "missing", "extra"}  # each part has these
# The quantities that a part also has when `final_output` says that the run compares `z` or the class.
CHAIN_OUTPUT_QUANTITIES = {"depth": {"depth_median", "depth_p95"}, "class": {"other_class"}}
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
    return isinstance(value, dict) and all(isinstance(number, (int, float)) and not isinstance(number, bool) and number >= 0 for number in value.values())


def _chain_problems(data: dict) -> list[str]:
    """Return the findings of `chain_check`, the record of the chain run of a chain reference (ADR-BJ1D).

    Each part has a limit for each of its quantities: also for the depth and for the class when
    `final_output` says that the run compares them. Each measured quantity must be at its limit or
    below it. Each negative control must fail in one part or more: one or more of its measured
    quantities must be above the limit of their part. A control that fails in no part is an item
    of `source_checks`, with the line of the upstream source that gives its value (ADR-5WFS): it
    has each quantity of each of its parts, and none is above its limit.
    """
    if "chain_check" not in data:
        return []
    check = data["chain_check"]
    output = check.get("final_output") if isinstance(check, dict) else None
    if not (
        isinstance(check, dict) and set(check) == CHAIN_KEYS and all(_text(check[key]) for key in CHAIN_TEXT_KEYS)
        and isinstance(output, dict) and set(output) == set(CHAIN_OUTPUT_QUANTITIES) and all(isinstance(value, bool) for value in output.values())
    ):
        return [f"parity.yaml chain_check must have exactly the keys {sorted(CHAIN_KEYS)}: final_output has the booleans {sorted(CHAIN_OUTPUT_QUANTITIES)}, and each of {sorted(CHAIN_TEXT_KEYS)} is a string that is not empty"]
    problems = []
    models, parts, controls, checks = check["models"], check["parts"], check["controls"], check["source_checks"]
    if not (isinstance(models, list) and len(models) >= 2 and all(map(_text, models))):
        problems.append("parity.yaml chain_check models must list two or more models")
    wanted = CHAIN_QUANTITIES.union(*(keys for name, keys in CHAIN_OUTPUT_QUANTITIES.items() if output[name]))
    if not (isinstance(parts, dict) and "image" in parts and set(parts) <= set(CHAIN_PARTS)):
        return [*problems, f"parity.yaml chain_check parts must have the part image, and can have only the parts {list(CHAIN_PARTS)}"]
    for name in sorted(parts):
        part = parts[name]
        if not (isinstance(part, dict) and set(part) == {"limit", "measured"} and _numbers(part["limit"]) and set(part["limit"]) == wanted):
            return [*problems, f"parity.yaml chain_check parts.{name} must have limit and measured, and limit must have a number for exactly {sorted(wanted)}"]
        if not (_numbers(part["measured"]) and set(part["measured"]) == wanted):
            problems.append(f"parity.yaml chain_check parts.{name}: measured must have a number for each key of limit")
        else:
            problems += [f"parity.yaml chain_check parts.{name}: the measured {key} is above its limit" for key in sorted(wanted) if part["measured"][key] > part["limit"][key]]
    if not (isinstance(controls, list) and controls):
        return [*problems, "parity.yaml chain_check controls must have one negative control or more"]
    for number, control in enumerate(controls, 1):
        measured = control.get("measured") if isinstance(control, dict) else None
        if not (
            isinstance(control, dict) and set(control) == CHAIN_CONTROL_KEYS and _text(control["value"]) and _text(control["wrong"])
            and isinstance(measured, dict) and measured and set(measured) <= set(parts)
            and all(_numbers(values) and values and set(values) <= wanted for values in measured.values())
        ):
            problems.append(f"parity.yaml chain_check controls[{number}] must have exactly the keys {sorted(CHAIN_CONTROL_KEYS)}: measured has, for one part or more, a number for one or more keys of its limit")
        elif not any(value > parts[name]["limit"][key] for name, values in measured.items() for key, value in values.items()):
            problems.append(f"parity.yaml chain_check controls[{number}] fails in no part: no measured quantity is above its limit")
    if not isinstance(checks, list):
        return [*problems, "parity.yaml chain_check source_checks must be a list: [] when each control fails"]
    proven = [control["value"] for control in controls if isinstance(control, dict) and _text(control.get("value"))]
    for number, item in enumerate(checks, 1):
        measured = item.get("measured") if isinstance(item, dict) else None
        if not (
            isinstance(item, dict) and set(item) == CHAIN_SOURCE_CHECK_KEYS and all(_text(item[key]) for key in CHAIN_SOURCE_CHECK_KEYS - {"measured"})
            and isinstance(measured, dict) and measured and set(measured) <= set(parts)
            and all(_numbers(values) and set(values) == wanted for values in measured.values())
        ):
            problems.append(f"parity.yaml chain_check source_checks[{number}] must have exactly the keys {sorted(CHAIN_SOURCE_CHECK_KEYS)}: measured has, for one part or more, a number for each key of its limit")
        elif any(value > parts[name]["limit"][key] for name, values in measured.items() for key, value in values.items()):
            problems.append(f"parity.yaml chain_check source_checks[{number}] fails in a part: it is an item of controls")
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
    have theirs in `final_limit`. A value of `raw_limit` is a number of 0 or more, or a mapping from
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
    if chain:
        # The upstream program gives no final value of one model of a chain (ADR-BJ1D).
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
