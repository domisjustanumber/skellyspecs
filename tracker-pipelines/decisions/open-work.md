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
- **A whole number in an `int` param.** The reference model accepts `9.0`, `true` and `"9"` for
  each `int` param, for example `period_frames` of `smooth_keypoint_scores` and `max_age` of
  `associate`. `V-pipeline.graph-7` does not say if such a value has the type of the param. The
  reference module of `smooth_keypoint_scores` refuses the three values, and no vector case has
  one. No change now.
- **The rule ID of a refusal case of params.** In the vector files, a case that refuses the
  params of `union_boxes` names `V-pipeline.graph-7` in `expect.error`. A case that refuses the
  params of `redetect_trigger`, `smooth_boxes` or `smooth_keypoints` has `no-rule` there. No
  change now.

## Points that wait for the user

Each point below is text of a session that no answer of the user covers, or a question of the
user that is open. The user confirms a text or changes it. On 2026-12-26 the user accepted the
points of two review questions: the status of each entry gives the question and the answer.

- **The options of `smooth_keypoints`**
  ([ADR-Z1QA](entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)). The user accepted a
  setting for the speed from the raw positions, an optional box input with a setting for the
  unit of the speed, and a yes/no setting to smooth depth. Each default keeps the result of
  before. On 2026-12-29 the user also accepted these: the names and the values of the three
  params; that the load refuses `filter.speed_unit: box` with no connected `boxes` input, and a
  connected `boxes` input with `px`; that the load refuses `filter_z: true` on a `2d` input, and
  on a depth unit that is not `pixel`; that a NaN box size is no box size, and that the output
  of the point is then its input. The status of
  [ADR-3TM0](entries/3TM0-smooth-keypoints-nan-box-size-and-depth-units-of-the-input.md) gives
  the question and the answer. Not confirmed: that a run cannot set the three params; that the
  raw position is the input of the last detection of the point, as it was before
  step 6.3 (item 1); that `max_velocity` stays in pixels per second (item 2); of item 3, the
  three other cases of a row with no box size, that `est` and `d` keep their values, and that
  no other step changes; that `V-node.smooth_keypoints-4` refuses the input with the method
  `kalman`; `V-node.smooth_keypoints-5`; the
  words of each rule; that z has the params and the box size of x and y, that a point stays
  valid from x and y only, and that `filter_z` applies to the method `kalman` (item 5); items 6,
  7 and 9; of item 2 of ADR-3TM0, for an input whose z comes from two or more models: that the
  load checks each depth unit, that a z has the depth unit of the inference node that gave it,
  and that a glue node does not change it. Not compared with a source: on the frame after a frame with no box size,
  `derivative_from: input` reads the input of that frame. The user decided Q107, the smoothing
  of the score of a point, with the node of the next point. The node `smooth_keypoints` has no
  filter of a score (item 11).
- **The node `smooth_keypoint_scores`**
  ([ADR-PZ7S](entries/PZ7S-smooth-keypoint-scores-node.md)). On 2026-12-29 the user accepted the
  node: the ports `keypoints` in and out, the one setting `period_frames` as a whole number of 1
  or more, a blend per frame and not per second, and that the node changes only the score.
  skellytracker implements it on its branch `dom/more-models` (commit `db6483ca`,
  `skellytracker/core/pipelines/nodes/keypoints/smooth_keypoint_scores.py`). Not confirmed:
  that `period_frames` is required, that a run can set it,
  and that a new value keeps the state (items 2 and 10); that a measurement is a present row
  with x and y not NaN, that the first score passes, and that the node blends the score 0 of a
  point with a measurement (item 3); that a frame counts for a point only when the point has a
  measurement (item 5); that no param and no frame clears the state, so that the first scores
  of another instance in a row blend with the scores of the instance before (item 6); that a
  point with no measurement passes with the score 0 and keeps its state, and that a row that is
  not present keeps its state (item 8); that the output is the input in the running mode
  `image` (item 9); that the input has `I` = 1 (`V-pipeline.graph-11`, item 11); that the node
  is a temporal node, and the words of the sentence in Outputs item 9 and of the two cells of
  Outputs Fields (item 12);
  that the example `mediapipe-holistic-decomposed` does not get the node (item 13); that
  `period_frames: 1` is the lightest blend; the words of each step; the guidance to put the node
  before `smooth_keypoints`. Compared with a source after the entry: the state stays on an
  empty input (item 7). The Holistic graph of MediaPipe 1.2.2 keeps its score filter over two
  frames with no body: the guidance of
  [the node](../nodes/smooth_keypoint_scores.md#implementer-guidance) gives the numbers
  (MediaPipe-Exporter ADR-80ST, branch `v2`, commit `303528f`,
  [`decisions/entries/80ST-holistic-models-against-mediapipe.md`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/303528fab444db9518ea566750f34f7f15806081/decisions/entries/80ST-holistic-models-against-mediapipe.md),
  paragraph "The score filter over a gap"; a measurement of the exporter session
  (secondary)). Not compared: a longer gap.
  Not measured: the difference between the node in float64 and the source in 32-bit floats.

## Ideas

These ideas are optional. They have no stage.

- **OpenPose export.** An adapter can write a `keypoints` output in the OpenPose `POSE_KEYPOINT`
  form, so that ComfyUI nodes can read it
  (skellytracker ADR-KW76 item 8).
