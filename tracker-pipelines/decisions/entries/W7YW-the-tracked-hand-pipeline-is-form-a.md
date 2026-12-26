# W7YW — The tracked hand pipeline is form A, and the untracked one joins its palm boxes

**Status:** accepted, 2026-12-25 (user: items 1 to 3; a session chose items 4 to 6; items 4 and 5 are to confirm).

## Decision

On 2026-12-25 the user answered yes to three questions.

1. "Should the tracked pipeline be form A: maximum 2 hands, new palm wins, exactly as the 2020
   graph?" The palm detector runs while fewer than 2 hands are tracked, it gives 2 palms at
   most, and a new palm box replaces the tracked box that it overlaps.
2. "Should the tracked pipeline let its merged list hold 3 hands, as the 2020 graph does, so it
   can report a third hand in a few frames?" The union has `max_instances: 3`. The detector
   runs only with 0 or 1 tracked boxes, so the list of that graph holds 3 boxes at most.
3. "Should the four-hand untracked pipeline merge overlapping palm boxes, as the 2020 graph
   does on its first frame?" That pipeline applies `union_boxes` to its one list of palm
   boxes, with the limit 4.
4. The nodes of the tracked pipeline. No test loads this file: the sidecars of its two models
   are not examples yet. The reference model accepts its structure. The model keys and the
   point names are placeholders.

   ```yaml
   nodes:
     - id: next_roi
       type: boxes_from_points
       inputs: {keypoints: hands.keypoints@prev}
       params:
         points: [hands/wrist, hands/thumb_cmc, hands/thumb_mcp, hands/thumb_ip,
                  hands/index_finger_mcp, hands/index_finger_pip, hands/middle_finger_mcp,
                  hands/middle_finger_pip, hands/ring_finger_mcp, hands/ring_finger_pip,
                  hands/pinky_mcp, hands/pinky_pip]
         derived_points:
           mcp: {hands/index_finger_mcp: 0.25, hands/middle_finger_mcp: 0.5, hands/ring_finger_mcp: 0.25}
         size_rule: axis_aligned_bounds
         alignment_start: hands/wrist
         alignment_end: mcp
         target_rotation_deg: 90
         shift_y: -0.1
         square_long: true
         expand_ratio: 2.1
     - id: need_palm
       type: flag_when
       inputs: {value: next_roi.boxes}
       params: {mode: count_below, count: 2}
     - id: palm
       type: onnx_model
       inputs: {image: frame.image, run_if: need_palm.flag}
       params: {key: <palm detector>, size: default, max_instances: 2}
     - id: palm_roi
       type: boxes_from_points
       inputs: {keypoints: palm.keypoints, boxes: palm.boxes}
       params: {size_rule: box, alignment_start: palm/wrist_center, alignment_end: palm/middle_finger_mcp,
                target_rotation_deg: 90, shift_y: -0.5, square_long: true, expand_ratio: 2.6}
     - id: roi
       type: union_boxes
       inputs: [next_roi.boxes, palm_roi.boxes]
       params: {keep: last, iou_threshold: 0.5, max_instances: 3}
     - id: hands
       type: onnx_model
       inputs: {image: frame.image, boxes: roi.boxes}
       params: {key: <hand model>, size: default, side_from_class: {left: left, right: right}}
     - id: tracked
       type: associate
       inputs: {keypoints: hands.keypoints}
   outputs:
     hands: tracked.keypoints
   ```

   The untracked pipeline has the nodes `palm` (no `run_if`, `max_instances: 4`), `palm_roi`,
   `hands` and `tracked` of this file, and this node, with the same limits:

   ```yaml
     - id: roi
       type: union_boxes
       inputs: [palm_roi.boxes]
       params: {keep: last, iou_threshold: 0.5, max_instances: 4}
   ```

5. Three differences from that graph stay:
   - The zero rectangle is not copied. When the detector runs and finds no palm, that graph
     adds one rectangle of size 0 to its list
     ([`detections_to_rects_calculator.cc:156-173`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/detections_to_rects_calculator.cc#L156-L173);
     [`multi_hand_detection_cpu.pbtxt:172`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/multi_hand_detection_cpu.pbtxt#L172)).
   - `associate` gives the track ids. That graph has none.
   - The IoU is in float64. That graph uses float32.
6. The spec changes that these pipelines need are proposals:
   [ADR-1T1X](1T1X-flag-when-count-below.md),
   [ADR-2MYG](2MYG-boxes-from-points-axis-aligned-bounds.md) and
   [ADR-2JKJ](2JKJ-union-boxes-and-prev-with-more-than-one-row.md).

## Evidence

Secondary, entries GHE4 and GFA1 of Qualcomm-Exporter (`ghe4_loop_variants.py`; from messages
of its session of 2026-12-25, and this session did not read that repository). A port of the
loop with the ONNX files, on 3 views of 1,108 frames with one main person. The values are for
the three views. The recording has no labels, so a count does not show correct hands.

- Item 1, form A against the untracked pipeline: 19 / 26 / 36 frames with more than 2 hands
  against 254 / 67 / 47. The median wrist jitter on the same hands is 2.33 / 3.38 / 2.69 px
  against 3.70 / 4.33 / 4.46 px. The detector runs on 42 / 41 / 41 % of the frames.
- Item 2, the limit 3 against 2: 19 / 26 / 36 frames with 3 hands against none, and
  626 / 624 / 623 frames with 2 hands against 616 / 636 / 627.
- Item 3, with the union against without: 98 / 56 / 12 frames with more than 2 hands against
  254 / 67 / 47, and 528 / 595 / 627 frames with 2 hands against 443 / 600 / 616.
- Item 5, the zero rectangle (entry 6NR1, 800 images of COCO val2017 with 8 frames each, 2
  hands): 432 of 6,400 frames have such a hand, and in 173 frames the detector is off while
  one is in the list. Its 21 points are all at (0, 0).
- That port used a constant crop border and the hard NMS. skellytracker did not run.

## Consequences

- The two pipeline files land after the sidecars of the palm detector and of the hand model,
  and after the three proposals.
- A tracked pipeline for 4 hands has no decision. With `keep: last` it has the jitter of the
  untracked pipeline in that measurement.

## Open work

[open-work.md](../open-work.md)
