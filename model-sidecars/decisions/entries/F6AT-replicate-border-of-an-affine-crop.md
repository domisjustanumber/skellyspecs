# F6AT — Spec change: the border mode `replicate` of an affine crop

**Status:** absorbed into [`resize-affine-crop.md#border`](../../pre/resize-affine-crop.md#border), [`resize-affine-crop.md#fields`](../../pre/resize-affine-crop.md#fields), 2026-12-25 (user; PR: pending). It was accepted on 2026-12-25 (user: item 1; a session chose the field and its values of item 2, the exact rule of item 3 and items 4 and 5). On 2026-12-26 the user accepted these parts (user: "Otherwise yes to R1-6", to the question "R3 - New things a model file can say. You asked for these to be generic, so they're now described by what they do, not by the hand model that first needed them: […] Do you accept these?", whose table has the row "Fill the area outside the image by repeating the edge"; the question lists this entry; PR: pending).

## Decision

1. On 2026-12-25 the user answered yes to this question: "Should the spec gain two optional
   features, so the hand pipeline can match the 2020 graph more closely? Weighted merging of
   overlapping boxes. The 2020 graph averages overlapping palm boxes; ours keeps the best one.
   Measured effect: hand points move a median of 4.2 px in the 256 px model input.
   Repeated-edge padding for a crop. The 2020 graph repeats the edge pixels where a crop runs
   over the image edge; ours fills with a constant. Measured effect: none for most hands, a
   median of 2.4 px for crops over the edge. Three other differences would stay recorded as
   known differences and not be added: nearest-pixel crop sampling, the corner convention, and
   the resize mapping." This entry is the second feature.
2. [Affine crop](../../pre/resize-affine-crop.md#fields) gets the optional field
   `input.resize.crop_policy.border_mode` with the values `constant` and `replicate`. The
   default `constant` is the border before this change.
3. [Border](../../pre/resize-affine-crop.md#border): with `replicate`, a pixel `(x, y)` outside
   the source image has the value of the nearest pixel of the image,
   `(min(max(x, 0), W - 1), min(max(y, 0), H - 1))`. The interpolation filter reads these
   values, so the border applies before the interpolation. The host does not move the sample
   position into the image. The rule is `cv2.BORDER_REPLICATE` of `cv2.warpAffine`, and the
   output of that call is the reference result.
4. New rule `V-pre.resize.affine_crop-4`: `border_mode` must be `constant` or `replicate`, and
   `crop_policy.pad_value` must be absent with `replicate`.
5. Only the affine crop gets the field. The row `crop_policy.border_mode` of
   [Considered and deliberately not added](../../changelog.md#considered-and-deliberately-not-added)
   becomes two rows: the other border modes, and a border mode for `letterbox` or `fit`.
6. The value stays `"2.0.0-alpha.2"`: no program release wrote it
   ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- The hand graph of MediaPipe of 2020 repeats the edge pixels in the crop of the hand model
  ([`hand_landmark_cpu.pbtxt:21`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/hand_landmark_cpu.pbtxt#L21)).
  Its calculator gives the value to OpenCV as `cv::BORDER_REPLICATE`
  ([`image_cropping_calculator.cc:529-530`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/image/image_cropping_calculator.cc#L529-L530)).
  The letterbox of its palm detector has a constant pad.
- Item 3 names the pixels that the filter reads, because the two readings differ for the
  `cubic` filter. The vector case `replicate-border-is-before-the-interpolation` gives 16 for
  the rule and 20 for a sample position that moves into the image.
- Item 4: `cv2.warpAffine` reads no border value with `replicate`. A value with no effect in a
  file hides an error of its author.

## Evidence

Secondary, entry 1Z5W of Qualcomm-Exporter (`1z5w_geometry.py`, all 5,000 images of COCO
val2017; branch `v2`, local), against a Python port of the 2020 graph. A distance is the mean
over the 21 points of one hand, in pixels of the 256 px model input, as median / 95 % /
maximum.

- A constant border 0 in place of the replicate border moves the points by 0.0 / 2.7 / 49.6
  for 3,507 hands, and by 0.0 / 11.7 / 49.6 for 334 clear hands.
- Only a crop that reaches over the edge of the image moves: 389 of 3,505 hands, and 160 of
  the 334 clear hands. For these 160 hands, the points move by 2.4 / 18.1 / 49.6. The question
  gives the median of 2.4 px for the crops over the edge: the source has it only for these
  160 clear hands, not for the 389 hands.
- The measurement has no true positions.

The order of item 3. That graph does not decide it: its crop samples the nearest pixel
([`image_cropping_calculator.cc:249-252`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/image/image_cropping_calculator.cc#L249-L252)),
and with that filter the two orders give the same pixels. The order is the one of
`cv2.BORDER_REPLICATE`. Secondary, a message of a Qualcomm-Exporter session of 2026-12-25 (its
script is not committed), OpenCV 5.1.0:

- 400 random crops to 64 x 64, `cv2.warpAffine` against a filter that takes the nearest pixel
  of the image for each pixel that it reads: `nearest` 0, `linear` 1 grey level in `uint8`
  and 0.000 in `float32`, `cubic` 1 grey level and 0.005.
- A sample position that moves into the image differs by up to 36 grey levels for `cubic`,
  and by 0 for `nearest` and `linear`.
- The case `replicate-border-is-before-the-interpolation`: 16.25 before the rounding, 16 from
  OpenCV, and 20 for the moved sample position.
- The reference module against a port with the steps of the section, on 200 images with an
  ROI over the edge: 1 grey level at most.

## Consequences

- A sidecar of the hand model can declare `border_mode: replicate`. The pixels inside the
  image still differ from that graph, which samples a crop in whole pixels with the nearest
  pixel and then resizes it. That difference stays in the list of
  [open work](../open-work.md#choices-to-revisit).
- The vector cases of the new mode come from `cv2.warpAffine` of OpenCV 5.1.0 in the reference
  module. No host ran them: the cases are not verified.
- skellytracker does not implement `replicate` yet.

## Alternatives rejected

- A host that ignores `pad_value` with `replicate`: item 4.
- A sample position that moves into the image: it is not the OpenCV rule for `cubic`.
- A border mode for each resize method: the measured graph needs it only for the crop.

## Open work

[open-work.md](../open-work.md)
