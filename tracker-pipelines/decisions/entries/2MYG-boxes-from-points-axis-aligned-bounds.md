# 2MYG — Spec change: boxes-from-points-axis-aligned-bounds

**Status:** rejected, 2026-12-26 (user: "71 agree.", to the question "Q71: remove the spec features that only the 2020 hand models needed."; PR: pending). It was proposed on 2026-12-25 (skellyspecs session; facts of a Qualcomm-Exporter session). Its text was in the spec before the decision: row 80 of the [changelog](../../changelog.md#summary-of-changes) removes it. The known user of the size rule is the hand graph of MediaPipe of 2020, which Qualcomm-Exporter converts.

## Decision

- Section: `node.boxes_from_points`.
- Change: the node can make the box around its points along the image axes and then give that
  box a rotation.
  1. New value `axis_aligned_bounds` of `size_rule`: the centre and the size are those of the
     axis-aligned box around the resolved points of `points`, also when the rotation is not 0.
  2. The rotation is the result of step 6, and the transform of step 9 uses it. The floors do
     not change.
  3. Without `target_rotation_deg`, the box is that of the size rule `bounds`. No rule refuses
     this.
  4. `V-node.boxes_from_points-4` also applies to `axis_aligned_bounds`.
  5. Vectors: four cases. The reference module and the reference config have the rule.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"`
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- The hand graph of MediaPipe of 2020 makes the box of the next frame in this way. The size
  rule `bounds` measures in the rotated frame, as the newer calculator does, so it does not
  give that box. [ADR-NG47](NG47-boxes-from-points-takes-the-box-of-the-instance-source.md)
  recorded this as a known difference.
- One new value of `size_rule` uses the steps that the node has.

## Evidence

- That graph takes 12 of the 21 landmarks
  ([`hand_landmark_cpu.pbtxt:179-193`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/hand_landmark_cpu.pbtxt#L179-L193)),
  makes a detection with their minimum and maximum x and y
  ([`landmarks_to_detection_calculator.cc:35-58`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/landmarks_to_detection_calculator.cc#L35-L58)),
  and makes a rectangle with the centre and the size of that detection
  ([`detections_to_rects_calculator.cc:55-69`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/detections_to_rects_calculator.cc#L55-L69)).
- The rotation is from the wrist to a point between three finger joints, with the target 90
  degrees
  ([`hand_detections_to_rects_calculator.cc:77-93`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/calculators/hand_detections_to_rects_calculator.cc#L77-L93)).
  The joints are the items 4, 6 and 8 of the 12 landmarks: the MCP joints of the index, middle
  and ring fingers, with the weights 0.25, 0.5 and 0.25 (`:33-36`).
- Then `shift_y` -0.1, `square_long` and the scale 2.1
  ([`hand_landmark_cpu.pbtxt:217-230`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/hand_landmark_cpu.pbtxt#L217-L230)).
- Secondary, entry 6NR1 of Qualcomm-Exporter (`6nr1_hand_loop.py`, 800 images of COCO
  val2017 with 8 frames each; from a message of its session of 2026-12-25, and this session
  did not read that repository): for 6,546 hands, the box of this rule with these params is
  equal to a float32 copy of the 2020 calculators within 2.3e-4 px in the centre and the size,
  and within 9.2e-5 rad in the angle. The size rule `bounds` differs: the centre by 1.1 px in
  the median and 5.4 px at 95 %, and the size by a ratio of 0.93 to 1.25 (5 % to 95 %).
- No MediaPipe run exists. The vector cases come from the section text.

## Consequences

- skellytracker, to do: the size rule in its node.
- The guidance of the node gives the params of the box of the next frame of that graph.

## Alternatives rejected

- A rule that refuses `axis_aligned_bounds` without `target_rotation_deg`: the config has a
  meaning, and it is the box of `bounds`.
- A param that changes the frame of the size rule `bounds`: two params for one selection.

## Not verified

- A second user. The face ROI of MediaPipe can be one. No session read its source for this.

## Before acceptance

- The user must accept or refuse the change.
