"""Reference implementation of the sidecar section pre.resize.interpolation.

Section ID: pre.resize.interpolation (model-sidecars/pre/interpolation.md).
Source commit: OpenMMLab-Exporter onnx_runtime/preprocess.py::letterbox and
onnx_runtime/preprocess.py::affine_person_crop at 5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
The code is unchanged at 18320f4e51660fe0cb9c546441eb9be09d53f339.
The host constants are _INTERPOLATION and COMPUTE_DTYPES of the same file.
Source commit of resize_limit, resize_difference and check_resize (proposal
resize-pixel-tolerance, heading "Resize limit"): none (no host code).
Imported section modules: none. Fixtures: none.
Vector results: the vector file has 7 validator cases (function: none; ADR-KV0Q added 3). The proposal
resize-pixel-tolerance added 13 cases of check_resize, so the file has 20 cases.
make_vectors.py fill wrote the expect values of the 13 new cases with this file.
Parity: yolox-person: unchanged. Its parity check ran with this module in place of the host code
(OpenMMLab-Exporter ADR-3NNK (decisions/scripts/yolox_person_reference_swap.py at 53a48480d0b715f9b726963bce002ddb503b050b)). That run used this file before this note changed (SHA-256 5c3efe96de6aeaf1494a34f3780cb8f7cd924d0d899ca851080ba54c1fa70dc4). rtmw-wholebody133: to run. Its intake has blocking rows, so it has no parity run of the model.

The module has one function for each part of the section:

- interpolation_flag: the OpenCV filter of input.resize.interpolation.
- compute_dtype: the dtype of input.resize.compute_dtype.
- to_compute_dtype: the cast of the 8-bit image before the resize and the pad.
- pixel_centre: the pixel-centre convention of the OpenCV call of each resize method.
- failed_rules: the validation rules V-pre.resize.interpolation-1 and V-pre.resize.interpolation-3.
- resize_limit: the resize limit of input.resize.compute_dtype.
- resize_difference: the check of a resize result of a host against the reference result.
- check_resize: the case function of resize_difference.

The resize methods (letterbox, stretch, fit, affine_crop) make the OpenCV call. Their
modules call these functions. This module does not resize an image.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import cv2
import numpy as np

SECTION = "pre.resize.interpolation"
RULE_COMPUTE_DTYPE = "V-pre.resize.interpolation-1"
RULE_NO_AREA_WARP = "V-pre.resize.interpolation-3"

DEFAULT_INTERPOLATION = "linear"
INTERPOLATION_FLAGS = {
    "linear": cv2.INTER_LINEAR,
    "area": cv2.INTER_AREA,
    "cubic": cv2.INTER_CUBIC,
    "nearest": cv2.INTER_NEAREST,
}

DEFAULT_COMPUTE_DTYPE = "uint8"
COMPUTE_DTYPES = {"uint8": np.uint8, "float32": np.float32}

# The OpenCV call of each method that resizes the image, and the centre of pixel i (i + offset).
RESIZE_CALLS = {
    "letterbox": "cv2.resize",
    "stretch": "cv2.resize",
    "fit": "cv2.warpAffine",
    "affine_crop": "cv2.warpAffine",
}
PIXEL_CENTRE_OFFSETS = {"cv2.resize": 0.5, "cv2.warpAffine": 0.0}

# The resize limit of each compute dtype: the largest absolute difference of one value, 0-255 scale.
RESIZE_LIMITS = {"uint8": 1, "float32": 0.05}


def interpolation_flag(resize: Mapping[str, Any]) -> int:
    """Return the OpenCV filter constant of ``input.resize.interpolation``.

    Section pre.resize.interpolation, table "Interpolation values". The default is ``linear``.
    The filter has no antialias. A value that is not in the table gives a ValueError.
    Source: OpenMMLab-Exporter onnx_runtime/preprocess.py::letterbox at
    5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
    """
    name = resize.get("interpolation", DEFAULT_INTERPOLATION)
    if not isinstance(name, str) or name not in INTERPOLATION_FLAGS:
        raise ValueError(f"unsupported interpolation: {name!r}")
    return INTERPOLATION_FLAGS[name]


def compute_dtype(resize: Mapping[str, Any]) -> type:
    """Return the NumPy dtype of ``input.resize.compute_dtype``.

    Section pre.resize.interpolation, heading "Compute dtype". The default is ``uint8``. A value
    other than ``uint8`` or ``float32`` gives a ValueError with the rule ID
    V-pre.resize.interpolation-1.
    Source: OpenMMLab-Exporter onnx_runtime/preprocess.py::affine_person_crop at
    5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
    """
    name = resize.get("compute_dtype", DEFAULT_COMPUTE_DTYPE)
    if not isinstance(name, str) or name not in COMPUTE_DTYPES:
        raise ValueError(f"{RULE_COMPUTE_DTYPE}: unsupported compute_dtype: {name!r}")
    return COMPUTE_DTYPES[name]


def to_compute_dtype(image: np.ndarray, resize: Mapping[str, Any]) -> np.ndarray:
    """Return the 8-bit image in the compute dtype, before the resize and the pad.

    Section pre.resize.interpolation, heading "Compute dtype". With ``uint8``, the image does not
    change. With ``float32``, the cast keeps the 0-255 scale. The resize and the pad then run in
    this dtype, with no round and no clamp. The pad value and the border of the warp have this
    dtype too.
    Source: OpenMMLab-Exporter onnx_runtime/preprocess.py::affine_person_crop at
    5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
    """
    return np.ascontiguousarray(image, dtype=compute_dtype(resize))


def pixel_centre(method: str, index: float) -> float:
    """Return the coordinate of the centre of pixel ``index`` for a resize method.

    Section pre.resize.interpolation, heading "Pixel centres" (decision G79P). ``letterbox`` and
    ``stretch`` call ``cv2.resize``: pixel i covers [i, i + 1) and its centre is i + 0.5.
    ``fit`` and ``affine_crop`` call ``cv2.warpAffine``: the coordinate is the pixel index
    and the centre of pixel i is i. ``none`` makes no resize call, so it gives a ValueError.
    No step adds or removes a 0.5 offset between the forward step and the Inverse.
    Source: the OpenCV calls of OpenMMLab-Exporter onnx_runtime/preprocess.py::letterbox
    (cv2.resize) and onnx_runtime/preprocess.py::affine_person_crop (cv2.warpAffine) at
    5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278. The host has no stretch or fit. Their rows come
    from the table of the section.
    """
    if method not in RESIZE_CALLS:
        raise ValueError(f"the resize method {method!r} has no resize call")
    return index + PIXEL_CENTRE_OFFSETS[RESIZE_CALLS[method]]


def resize_limit(resize: Mapping[str, Any]) -> float:
    """Return the resize limit of ``input.resize.compute_dtype``, on the 0-255 scale.

    Section pre.resize.interpolation, heading "Resize limit" (proposal resize-pixel-tolerance).
    The limit is 1 for ``uint8`` (1 step of uint8) and 0.05 for ``float32``. A compute dtype that
    V-pre.resize.interpolation-1 refuses gives a ValueError with that rule ID.
    Source: none (no host code).
    """
    compute_dtype(resize)
    return RESIZE_LIMITS[resize.get("compute_dtype", DEFAULT_COMPUTE_DTYPE)]


def resize_difference(reference: Any, result: Any, resize: Mapping[str, Any]) -> tuple[float, bool]:
    """Return ``(max_difference, within_limit)`` of the resize result of a host.

    Section pre.resize.interpolation, heading "Resize limit" (proposal resize-pixel-tolerance).
    ``reference`` is the output of the OpenCV call of the method, in the compute dtype.
    ``result`` is the result of the host for the same host frame and the same geometry. The
    whole result counts, also the pad and the border. The check converts both results to
    float64. Then it compares the absolute difference of each value with the limit, so a
    float32 result is measured on its float64 value (float32(0.05) against 0 is over 0.05).
    ``max_difference`` is the largest absolute difference of one value. ``within_limit`` is
    True when the result has the shape of the reference result and each value is in the limit:
    with ``uint8``, each value is an integer from 0 to 255 and differs by at most 1; with
    ``float32``, each value is finite and differs by at most 0.05. A difference equal to the
    limit is in the limit. A NaN or an infinite value is not in the limit. A shape that is not
    the shape of the reference result, and an empty result, give a ValueError (no rule: the
    inputs are images, not sidecar values).
    Source: none (no host code).
    """
    limit = resize_limit(resize)
    dtype = compute_dtype(resize)
    expected = np.asarray(reference, dtype=dtype).astype(np.float64)
    # A uint8 result of a host can be a float tensor, so its values are checked before a cast.
    given = np.asarray(result, dtype=np.float64 if dtype is np.uint8 else np.float32).astype(np.float64)
    if given.shape != expected.shape:
        raise ValueError(f"the result has the shape {given.shape}, not {expected.shape}")
    if given.size == 0:
        raise ValueError("an empty image has no resize result")
    difference = float(np.max(np.abs(given - expected)))
    if dtype is np.uint8:
        in_range = bool(np.all((given == np.floor(given)) & (given >= 0) & (given <= 255)))
    else:
        in_range = bool(np.all(np.isfinite(given)))
    return difference, in_range and difference <= limit


def check_resize(params: Mapping[str, Any], input: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``{"max_difference": ..., "within_limit": ...}`` for one resize result of a host.

    Section pre.resize.interpolation, heading "Resize limit" (proposal resize-pixel-tolerance).
    ``params["resize"]`` is the ``input.resize`` block. Only its ``compute_dtype`` is read.
    ``input`` holds ``reference`` and ``result``, two HWC images as nested lists.
    Source: none (no host code).
    """
    difference, within = resize_difference(input["reference"], input["result"], params["resize"])
    return {"max_difference": difference, "within_limit": within}


def failed_rules(resize: Mapping[str, Any]) -> list[str]:
    """Return the rules of this section that the ``input.resize`` block fails.

    Section pre.resize.interpolation, rule V-pre.resize.interpolation-1: if
    ``compute_dtype`` is present, it must be ``uint8`` or ``float32``. Rule
    V-pre.resize.interpolation-3: a method that calls ``cv2.warpAffine`` has no ``area``.
    Source: the compute_dtype check of OpenMMLab-Exporter
    onnx_runtime/preprocess.py::affine_person_crop at 5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
    """
    failed = []
    if resize.get("compute_dtype", DEFAULT_COMPUTE_DTYPE) not in COMPUTE_DTYPES:
        failed.append(RULE_COMPUTE_DTYPE)
    if RESIZE_CALLS.get(resize.get("method")) == "cv2.warpAffine" and resize.get("interpolation") == "area":
        failed.append(RULE_NO_AREA_WARP)
    return failed


def run(params: Mapping[str, Any], input: Mapping[str, Any]) -> dict[str, Any]:
    """Return ``{"failed": [...]}``: the rules of this section that ``input["sidecar"]`` fails.

    Section pre.resize.interpolation, heading "Validation rules". The rule reads only the
    shared block ``input.resize`` of the sidecar. A sidecar with no ``input.resize`` fails no
    rule of this section. ``params`` is not used.
    Source: the compute_dtype check of OpenMMLab-Exporter
    onnx_runtime/preprocess.py::affine_person_crop at 5dd5c93ac6555ac907ae2ebfbc27dc6de5e3c278.
    """
    sidecar = input.get("sidecar") or {}
    resize = (sidecar.get("input") or {}).get("resize") or {}
    return {"failed": failed_rules(resize)}
