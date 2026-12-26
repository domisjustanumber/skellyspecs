# W7YW — The tracked hand pipeline is form A, and the untracked one joins its palm boxes

**Status:** superseded by [PF3N](PF3N-the-hand-pipeline-follows-the-hand-landmarker-of-mediapipe-1-2-2.md), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: items 1 to 3; a session chose items 4 to 6; items 4 and 5 are to confirm; item 3 is to confirm: the owner answered the question in the word "merge"; asked again).

## Decision

On 2026-12-25 the user answered yes to three questions.

1. "Should the tracked pipeline be form A: maximum 2 hands, new palm wins, exactly as the 2020
   graph?" The palm detector runs while fewer than 2 hands are tracked, it gives 2 palms at
   most, and a new palm box replaces the tracked box that it overlaps.
2. "Should the tracked pipeline let its merged list hold 3 hands, as the 2020 graph does, so it
   can report a third hand in a few frames?" The union has `max_instances: 3`. The detector
   runs only with 0 or 1 tracked boxes, so the list of that graph holds 3 boxes at most.
   The cost, told to the owner: the hand batch has 3 slots for each camera on each frame
   ([Running](../../running.md#behaviour) item 4), the third row holds a box in 74 / 64 / 74
   of 1,108 frames, and "maximum 2 hands" delivers up to 3 rows.
3. "Should the four-hand untracked pipeline merge overlapping palm boxes, as the 2020 graph
   does on its first frame?" That pipeline applies `union_boxes` to its one list of palm
   boxes, with the limit 4. Of two ROI boxes with an IoU above the threshold, the node
   removes the earlier row. The palms are in descending score, so the palm with the higher
   score goes and the palm with the lower score stays. This is the association of that
   graph ([`association_calculator.h:141-156`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/association_calculator.h#L141-L156)).
   The cost in the measurement: frames with 0 hands 132 / 58 / 113 -> 153 / 58 / 118, and
   hands of the first view 1974 -> 1682.
4. The nodes of the tracked pipeline. No test loads this file: its two sidecars are not
   examples yet. The reference model accepts its structure. The model keys and the point
   names are placeholders. The exporter session reports the values that the sidecar
   of the hand model needs: `min_crop_score: 0.1`, no `clamp_keypoints`, the crop
   `expand_ratio` 1.0 and the border `replicate`.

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

5. These differences from that graph stay. The first three are of the loop:
   - The zero rectangle is not copied. When the detector finds no palm, that graph adds a
     rectangle of size 0
     ([`detections_to_rects_calculator.cc:156-173`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/util/detections_to_rects_calculator.cc#L156-L173)).
   - `associate` gives the track ids. That graph has none.
   - The IoU is in float64. That graph uses float32.
   - A palm with a score equal to the threshold: the sidecar test is strict (`>`), and that
     graph keeps the palm (`>=`).
   - Three differences of the sidecars that the owner accepted: the sampling of the crop,
     the corner convention of the ROI and the mapping of the resize
     ([open work](../../../model-sidecars/decisions/open-work.md)).
6. The spec changes that these pipelines need are proposals:
   [ADR-1T1X](1T1X-flag-when-count-below.md),
   [ADR-2MYG](2MYG-boxes-from-points-axis-aligned-bounds.md) and
   [ADR-2JKJ](2JKJ-union-boxes-and-prev-with-more-than-one-row.md).

## Evidence

Secondary: a Qualcomm-Exporter session reported the numbers on 2026-12-25
([measurements](../evidence/hand-loop-measurements.md)), and this session did not read that
repository. One recording, 3 views of 1,108 frames, no labels: a count does not show correct
hands.

- The counts of the questions and the costs of items 2 and 3 come from the hard NMS and the
  border 0. Frames with more than 2 hands: 19 / 26 / 36 tracked, 98 / 56 / 12 untracked with
  the union and 254 / 67 / 47 without it.
- With the weighted merge and the replicate border, which the sidecars have: 47 / 30 / 32
  tracked, 105 / 56 / 12 untracked with the union and 255 / 67 / 46 without it. The jitter is
  2.46 / 3.29 / 2.77 px tracked against 3.55 / 4.29 / 3.83 px untracked.
- With its zero rectangle, that graph also has other real hands, in 97 of 6,400 frames.

## Consequences

- The two pipeline files land after the two sidecars and the three proposals.
- A tracked pipeline for 4 hands has no decision.

## Open work

[open-work.md](../open-work.md)
