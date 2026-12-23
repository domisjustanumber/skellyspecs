# GAE1 — Seven corrections of the sidecar spec

**Status:** absorbed into [`outputs.md#validation-rules`](../../post/object/outputs.md#validation-rules), [`interpolation.md#behaviour`](../../pre/interpolation.md#behaviour), [`interpolation.md#pixel-centres`](../../pre/interpolation.md#pixel-centres), [`interpolation.md#resize-limit`](../../pre/interpolation.md#resize-limit), [`normalization.md#validation-rules`](../../pre/normalization.md#validation-rules), [`bottom-up.md#validation-rules`](../../post/keypoint/bottom-up.md#validation-rules), [`selection-nms.md#iou`](../../post/object/selection-nms.md#iou), [`resize-letterbox.md#behaviour`](../../pre/resize-letterbox.md#behaviour), 2026-12-23 (was accepted, 2026-12-23 (user)).

## Decision

The user approved the changes of the repository review on 2026-12-23. The exact text is the choice of
the agent that wrote this entry.

1. `V-post.object.outputs-2`: with `packed_keypoints`, `len(fields)` equals its `offset`. Otherwise,
   `len(fields)` equals a concrete `shape[-1]`. Otherwise, there is no length check.
2. `area` adapts to a downscale, and it does not sample at half-pixel centres.
3. The reference result of the resize limit is the output of OpenCV 5.0.0.
4. `V-pre.normalize-1`: the numbers of a `custom` object are finite, and `scale` and each `std` are
   above 0.
5. `V-post.keypoint.bottom_up-3`: a bottom-up model does not use `selection: top_k`.
6. The section of `selection: nms` gives the IoU: sorted corners, no added `1`, float64.
7. The `letterbox` settings of mmdet match mmdet only for a square target.
8. The spec version stays `2.0.0-alpha.1`: no program release wrote it yet
   ([Semantics](../../format/versioning.md#semantics)).

## Reason

- Item 1: the old text compared `len(fields)` with the `offset` of an absent `packed_keypoints` when
  the last dimension was `-1`. An RTMO graph can have such a dimension.
- Item 2: the old text gave `area` the properties of `linear` and `cubic`.
- Item 3: the output of `cv2.warpAffine` changes between OpenCV versions. The evidence of
  [ADR-J1HK](J1HK-resize-pixel-tolerance.md) used OpenCV 5.0.0.
- Item 4: a `std` of 0 gives infinite or NaN pixels, and no error.
- Item 5: `top_k` can select one row for more than one class. A bottom-up model has one keypoint row
  for each detection row.
- Item 6: the reference module already does this. The text did not say it.
- Item 7: mmcv compares the long edge of the image with the long edge of the target
  ([`rescale_size`](https://github.com/open-mmlab/mmcv/blob/57c4e25e06e2d4f8a9357c84bcd24089a284dc88/mmcv/image/geometric.py#L241-L245)).

## Evidence

- `scripts/gae1_opencv_versions.py` of this log, one run for each version, OpenCV 5.0.0 against 5.1.0,
  NumPy 2.5.5: a gradient image and a noise image, 640x480, 1280x720 and 1920x1080, each to 416x416 and
  to a turned crop of 192x256. `cv2.resize` gives equal arrays with each filter. `cv2.warpAffine` gives
  equal arrays with `cubic` and `nearest`. With `linear`, it differs by at most 1 step (`uint8`, at most
  0.13% of the values) and by at most 0.021 (`float32`).

## Consequences

- No sidecar of this repository changes. No model of this repository uses `custom` or both roles.
- skellytracker gets the checks of items 4 and 5 when it moves its pin. Its validator already does
  item 1, and its function `decode_nms` already does item 6.

## Open work

The tests of this repository install OpenCV 5.1.0. One OpenCV version for this repository and skellytracker
is not chosen yet.
