# KV0Q — Four corrections of the sidecar spec

**Status:** absorbed into [`interpolation.md#behaviour`](../../pre/interpolation.md#behaviour), [`interpolation.md#pixel-centres`](../../pre/interpolation.md#pixel-centres), [`interpolation.md#validation-rules`](../../pre/interpolation.md#validation-rules), [`schema.md#keypointderived_points`](../../post/keypoint/schema.md#keypointderived_points), [`selection-none.md#behaviour`](../../post/object/selection-none.md#behaviour), 2026-12-23 (on `main`; was accepted, 2026-12-23 (user)).

## Decision

1. `area` is not valid with `fit` or `affine_crop` (`V-pre.resize.interpolation-3`). `linear` stays the
   default of each method.
2. For `nearest`, the output of the OpenCV call gives the source pixel. The formula goes.
3. `prefixes` is a key of the `derived_points` map.
4. The final rows of `selection: none` keep the order of the primary output.
5. The spec version stays `2.0.0-alpha.1`: no program release wrote it yet
   ([Semantics](../../format/versioning.md#semantics)).

## Reason

- Item 1: a sidecar could name a filter that never runs. An error is better than a different filter.
- Items 2 to 4: skellytracker and Ultralytics already do this. The text was wrong or gave no rule.

## Evidence

- `scripts/kv0q_opencv_filters.py` of this log, one run, OpenCV 5.1.0, NumPy random image of 640 x 480 with a blur, scale 0.4 to 256 x 192:
  `cv2.warpAffine` with `INTER_AREA` and with `INTER_LINEAR` gives equal arrays.
- Same run, `cv2.resize` with `INTER_NEAREST` of an index ramp against `floor(x * src_n / dst_n)`: 16 of 416
  columns differ for 640 to 416 and 24 of 416 for 1920 to 416, each by one pixel. No column differs for 1280 to 640.
- ultralytics 8.4.184 keeps the row order with no sort (`utils/nms.py:74-77`).

## Consequences

- No sidecar of an exporter or of skellytracker on this date uses `area`, `nearest`, `prefixes` or
  `selection: none`. No model changes its result, and no sidecar needs a new export.
- skellytracker gets the check of item 1 when it moves its pin.
