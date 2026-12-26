"""The check of the parity files of a model: `parity.yaml` and its array files (ADR-T41E).

The optional key `upstream_functions` of `parity.yaml` is a mapping with one key for each kind of
final array of the array files: the part of the array name after `__`, for example `final_boxes`.
Each value is a string that is not empty: the name of the upstream function of these arrays
(ADR-V2EK).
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
PARITY_OPTIONAL_KEYS = {"upstream_functions"}  # ADR-V2EK
PARITY_FILE_KEYS = {"path", "sha256", "raw_limit", "final_limit", "inputs"}
PARITY_IMAGE_KEYS = ({"key", "source", "id", "sha256", "stop_gap"}, {"key", "made", "pixels_sha256", "stop_gap"})
# The standard parity image set (ADR-Z6JT): the only dataset images of a `parity.yaml`.
PARITY_IMAGES = "model-sidecars/model-addition-workflow/parity-images.yaml"


def _final_kinds(path: Path) -> set[str]:
    """Return the kinds of the final arrays of the array file `path`: `final_boxes` for `<key>__final_boxes`."""
    try:
        with zipfile.ZipFile(path) as archive:
            names = [member.removesuffix(".npy").rpartition("__")[2] for member in archive.namelist()]
    except (zipfile.BadZipFile, OSError):
        return set()  # `_npz_problems` reports the file
    return {name for name in names if name.startswith("final_")}


def _npz_problems(path: Path) -> list[str]:
    """Return why the array file `path` is not a zip of plain `.npy` arrays. It loads no array."""
    try:
        with zipfile.ZipFile(path) as archive:
            for member in archive.namelist():
                with archive.open(member) as handle:
                    head = handle.read(12)
                    size = int.from_bytes(head[8:10] if head[6:7] == b"\x01" else head[8:12], "little")
                    text = (head[10:] if head[6:7] == b"\x01" else b"") + handle.read(size)
                descr = ast.literal_eval(text[:size].decode("latin-1")).get("descr")
                if not member.endswith(".npy") or head[:6] != b"\x93NUMPY" or not isinstance(descr, str) or "O" in descr:
                    return [f"{member} is not a plain array: an array file holds only numeric .npy arrays"]
    except (zipfile.BadZipFile, ValueError, SyntaxError, AttributeError, OSError):
        return ["not a readable .npz file"]
    return []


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
    functions = data.get("upstream_functions")
    if functions is not None and not (
        isinstance(functions, dict) and functions
        and all(isinstance(kind, str) and kind.startswith("final_") and isinstance(name, str) and name.strip() for kind, name in functions.items())
    ):
        problems.append("parity.yaml upstream_functions must map each kind of final array, for example final_boxes, to the name of its upstream function")
        functions = None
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
        problems += [f"{item['path']}: {p}" for p in _npz_problems(path)]
        if functions is not None and _final_kinds(path) != set(functions):
            problems.append(f"{item['path']}: upstream_functions must have exactly one key for each kind of final array: {sorted(_final_kinds(path))}")
    problems += [f"{name}: not parity.yaml and not an array file of parity.yaml" for name in names if name not in listed | {"parity.yaml"}]
    return problems
