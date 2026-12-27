# 2XB7 — Workflow change: the final check of a coordinate has a rounding allowance

**Status:** absorbed into [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), [`parity.md#manifest`](../../model-addition-workflow/parity.md#manifest), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: yes, on one condition; a session found the fact for that condition and chose the IoU case). On 2026-12-26 the user accepted the IoU case (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry and ADR-2GS8; PR: pending). [ADR-2GS8](2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) gives the fact for the condition.

## Decision

The text is in
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files).

1. The final check of a coordinate permits one float32 step at the model input size more than
   the limit. The rounding allowance is `spacing(float32(max(T_w, T_h)))` in model-input pixels,
   with `T_w` and `T_h` the width and the height of the model input. NumPy gives
   `0.00006103515625` for 640.
2. It applies to each box coordinate of an `object_detector` and to each keypoint coordinate of
   a model with both roles and packed keypoints: the coordinate must be within the limit plus
   the rounding allowance, times the resize scale of the image.
3. It is a fixed value. It is not a field of `parity.yaml`.
4. `final_limit` stays the measured export error, with no margin
   ([ADR-MJ9R](MJ9R-final-limit-in-the-final-quantity.md) item 2 does not change). The
   contributor does not add the rounding allowance to it.
5. A score has no rounding allowance. The two cases of a row that only one side keeps do not
   change.
6. The sentence "There is no other margin" of the gate now excepts the rounding allowance.
7. No tool of `tools/` changes: `tools/parity_check.py` reads no key of `final_limit`, and the
   final check is in skellytracker and in the scripts of the exporters.

## Reason

- The upstream library computes the final coordinates in float32. The package computes them in
  float64, as [Precision](../../pre/interpolation.md#precision) requires for the inverse of each
  resize method. With raw outputs that are bit-equal, the two results differ by a float32
  rounding, and a limit that is the measured export error has no room for it.
- The user accepted the allowance with one condition: the behaviour is the same for each model
  that is in use. The condition holds. The package maps boxes and points to the source image
  with one function for each model, in float64 (`unproject_points` and `unproject_boxes` of
  `skellytracker/core/detectors/processing/post/unprojection.py`; secondary: skellytracker
  `35446387391f817df7ca402c70803f2d6d45000b`, branch `dom/sidecars-pipelines`). The arithmetic
  of the package does not change.

## Evidence

- Secondary, from the trial record of an Ultralytics-Exporter session, which is not tracked
  yet: YOLO26 detect, fp32, input 640 by 640, raw outputs bit-equal. Size m: a box coordinate
  differs by 0.000366 against the limit 0.000351. Size l: 0.000185 against 0.000183. The
  float64 mapping and the float32 `scale_boxes` of the upstream differ by at most 0.0000574
  model-input pixels over the sizes.
- With the allowance, the two rows pass: 0.000351 + 0.000061 = 0.000412, which is not less
  than 0.000366. 0.000183 + 0.000061 = 0.000244, which is not less than 0.000185.

## Consequences

- skellytracker, to do: the allowance in the final check of its model gate.
- An exporter does not change its `final_limit`.
- Session choice, not asked: the allowance does not apply to the IoU case of a row that only
  one side keeps.

## Alternatives rejected

- A float32 unprojection in the package: it changes the results of each model that is in use,
  and it copies the rounding of one library.
- The allowance in `final_limit`: the field would no longer be the measured export error.
- A field of `parity.yaml` for the allowance: an author could set a large value.
