# Open work

This file holds the open work of the [decision log](README.md) of the pipeline spec. The
implementation-stage work is in the
implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker). The other repository state is in the
root [open-work.md](../../decisions/open-work.md).

## Draft spec

- **Multi-person identity.** An `associate` node gives the rows of a `keypoints` value a track id
  for each camera ([Node: associate](../nodes/associate.md#behaviour)). The smoothers and
  `redetect_trigger` still need `I` = 1 (`V-pipeline.graph-11`). An `@prev` value at `I` > 1 has
  its own instance source, so no node uses it row for row with a value of the current frame
  ([ADR-2JKJ](entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md)). A later change can give the rows an index that they keep, and
  then remove these limits. No value links a track of one camera to a track of another camera.
- **Default of `keypoint_distance_px`.** The default is in pixels, and it gives many tracks for a
  small hand ([Node: associate](../nodes/associate.md#authoring-guidance)). A default relative to
  the box size needs a new proposal.
- **Video replay.** A replay refuses a tap with no image list hash, so only the COCO input form can
  be replayed ([Taps](../taps.md#behaviour) item 5). A video replay needs an image list hash for
  video.
- **Box input of `mediapipe_tasks`.** The node has no `boxes` input in v1
  (skellytracker ADR-V7GZ item 4).
- **Face blendshapes.** The `mediapipe_tasks` node gives no face blendshapes. They are planned
  work after the development-streaming merge.
- **MediaPipe landmark schemas.** The groups of a `mediapipe_tasks` node have a null
  `landmark_schema`, so they pass through in the canonical form. Stage 2.2 of the
  implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker) registers the MediaPipe schemas. Then
  the spec gives them to these groups
  (skellytracker ADR-4MP6 item 2).
- **Side label in `assign_keypoints`.** MediaPipe gives a handedness label for each hand. On an
  image that is not mirrored, it is the side of the hand of the subject. A mirrored input image
  inverts the label ([ADR-Q230](entries/Q230-the-hand-side-label-follows-the-image.md)). `assign_keypoints` uses only
  the anchor distance. A later change can use a side label of the source in `assign_keypoints`, for
  example to put a left hand only
  in the slot `left_hand`
  (skellytracker ADR-KW76 item 8). A `keypoints` row of the variant `hand` of `mediapipe_tasks` now has
  the field `side`. `assign_keypoints` does not read it yet.
- **Form of the JPEG buffer.** A caller gives a JPEG frame as "the bytes of one JPEG image"
  ([Running](../running.md#fields)). The concrete type of the buffer from the camera ring buffer
  is not decided. The camera layer proposes `bytes`. The name of the rotation field
  `rotation_deg` is also not decided ([ADR-P245](entries/P245-jpeg-frame-input.md)).

## Points that wait for the user

- **The hand pipelines** ([ADR-W7YW](entries/W7YW-the-tracked-hand-pipeline-is-form-a.md)). The user accepted three questions on
  2026-12-25. Not confirmed, as text of a session: the nodes and the params of the two files
  (item 4), and the zero rectangle of the 2020 graph, which is not copied (item 5). The
  exporter session asks the user about the zero rectangle.
  - Item 3 is confirmed. The status of the entry says "asked again". On 2026-12-25 the user
    answered "Q48 yes" to the corrected question "Should the untracked pipeline use the
    overlap step as the 2020 graph has it, keeping the weaker palm?", with the table of
    [Which palm stays](evidence/hand-loop-measurements.md#which-palm-stays-in-the-untracked-pipeline)
    in view. Thus `keep: first` stays not added, by the decision of the user
    ([ADR-2JKJ](entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md)).
  - The source of "The cost, told to the owner" of item 2: messages of the coordinating
    session to the user of 2026-12-25 and 2026-12-26. They gave the cost of 3 slots of the
    limit 3 and the new counts 47 / 30 / 32. The user did not change the answer "Q51 yes".
- **The precision of a node with no `precision`**
  ([ADR-ZDT1](entries/ZDT1-the-host-chooses-the-precision-of-a-node-with-no-precision.md)). The user accepted item 1 on 2026-12-26. Not
  confirmed: the general rule with no EP name (item 2); a given `precision` is always used
  (item 3); no new version (item 4); `precision` of a node item of the timing header is the
  precision that the node used (item 5).

## Proposed entries that one host implements

Each of these entries is `proposed`, and each is implemented by one host. No answer of the user
exists for them: the user accepts each one or refuses it.

- [ADR-1T1X](entries/1T1X-flag-when-count-below.md): the mode `count_below` of `flag_when`
- [ADR-2JKJ](entries/2JKJ-union-boxes-and-prev-with-more-than-one-row.md): the node `union_boxes`, and `@prev` at `I` > 1
- [ADR-2MYG](entries/2MYG-boxes-from-points-axis-aligned-bounds.md): the size rule `axis_aligned_bounds`
- [ADR-7HRC](entries/7HRC-side-and-absent-instance-of-a-top-down-keypoint-model.md): the side and the padding row of a top-down keypoint model
- [ADR-D62T](entries/D62T-object-decode-cannot-change-the-nms-method.md): `object_decode` cannot hold `nms.method`
- [ADR-NG47](entries/NG47-boxes-from-points-takes-the-box-of-the-instance-source.md): the size rule `box` of `boxes_from_points`

## Ideas

These ideas are optional. They have no stage.

- **OpenPose export.** An adapter can write a `keypoints` output in the OpenPose `POSE_KEYPOINT`
  form, so that ComfyUI nodes can read it
  (skellytracker ADR-KW76 item 8).
