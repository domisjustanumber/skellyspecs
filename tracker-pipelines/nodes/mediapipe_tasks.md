---
id: node.mediapipe_tasks
title: MediaPipe Tasks node
kind: node
vectors: null
status: {spec: draft}
---

# MediaPipe Tasks node

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

A `mediapipe_tasks` node wraps one MediaPipe Tasks landmarker: pose, hand, face or holistic. It calls the Tasks landmarker directly and uses the MediaPipe assets of skellytracker ADR-0XW9 (skellytracker ADR-V7GZ item 4). The landmarker does its own detection, crops and tracking. The pipeline spec does not define them (skellytracker ADR-7NY2 item 7). The node has no reset and no back-off ([ADR-6JWJ](../decisions/entries/6JWJ-mediapipe-video-landmarker-does-not-stick.md)).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `variant` | `Literal['body', 'hand', 'face', 'holistic']` |  | required | no | The Tasks landmarker: pose (`body`), hand, face or holistic. | ADR-V7GZ item 4; ADR-88WQ item 4 |
| `max_instances` | `int` | >= 1 | `1` | no | `num_poses`, `num_hands` or `num_faces`. Holistic is single person: 1. | MediaPipe `num_poses`, `num_hands`, `num_faces` (Tasks default 1); ADR-V7GZ item 4 |
| `size` | `Literal['lite', 'full', 'heavy']` |  | `"heavy"` | no | The model size of the pose landmarker. Only the variant `body` takes it (V-node.mediapipe_tasks-2). | MediaPipe asset `pose_landmarker_<size>`; MediapipePoseDetectorConfig.model_complexity |
| `min_detection_score` | `float` | >= 0.0, <= 1.0 | `0.5` | no | The minimum detection score (Holistic: the pose and the face detection). | MediaPipe `min_*_detection_confidence` (Tasks default 0.5) |
| `min_presence_score` | `float` | >= 0.0, <= 1.0 | `0.5` | no | The minimum presence score (Holistic: the landmark score of each part). | MediaPipe `min_*_presence_confidence`, Holistic `min_*_landmarks_confidence` (Tasks default 0.5) |
| `min_tracking_score` | `float` | >= 0.0, <= 1.0 | `0.5` | no | The minimum tracking score in VIDEO mode. Holistic has no tracking option. | MediaPipe `min_tracking_confidence` (Tasks default 0.5) |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `image` | input | `image` |
| `run_if` | input | `flag` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

The params use the shared names of the pipeline spec, not the MediaPipe option names, so a node swap is simple (skellytracker ADR-88WQ item 7). The Source column of the params table names the MediaPipe option of each param. The node gives the three thresholds to the options of the landmarker of its `variant`. The option names are those of MediaPipe 1.2.2 (`mediapipe/tasks/python/vision/*_landmarker.py`):

| `variant` | MediaPipe landmarker | `min_detection_score` | `min_presence_score` | `min_tracking_score` |
|---|---|---|---|---|
| `body` | `PoseLandmarker` | `min_pose_detection_confidence` | `min_pose_presence_confidence` | `min_tracking_confidence` |
| `hand` | `HandLandmarker` | `min_hand_detection_confidence` | `min_hand_presence_confidence` | `min_tracking_confidence` |
| `face` | `FaceLandmarker` | `min_face_detection_confidence` | `min_face_presence_confidence` | `min_tracking_confidence` |
| `holistic` | `HolisticLandmarker` | `min_face_detection_confidence`, `min_pose_detection_confidence` | `min_face_landmarks_confidence`, `min_pose_landmarks_confidence`, `min_hand_landmarks_confidence` | none |

- `run_if` is an optional `flag` input for the variants `body`, `hand` and `face`. When it is connected and false, the node does not run, and the output is empty. The variant `holistic` takes no `run_if` (`V-node.mediapipe_tasks-3`; skellytracker ADR-9HTX item 7).
- `max_instances` sets `num_poses`, `num_hands` or `num_faces`. `HolisticLandmarkerOptions` has no such option.
- `HolisticLandmarkerOptions` has no tracking option. The node ignores `min_tracking_score` for the variant `holistic`.
- The other options of a landmarker keep their Tasks defaults, for example `min_face_suppression_threshold` and `min_pose_suppression_threshold` of Holistic.
- `size` selects the asset `pose_landmarker_lite`, `pose_landmarker_full` or `pose_landmarker_heavy` (`skellytracker/core/detectors/keypoint_detectors/mediapipe/mediapipe_model_manager.py`). It applies only to the variant `body` (`V-node.mediapipe_tasks-2`).

## Behaviour

- The running mode of the landmarker follows the `running_mode` of the run: `IMAGE` for `image`, and `VIDEO` for `video` and `live` (skellytracker ADR-ZYS9 items 2 and 5).
- In `VIDEO` mode the node gives the `timestamp_ms` of each frame to the landmarker ([Running](../running.md#behaviour)).
- In `VIDEO` mode the node is stateful. In the running mode `video`, a pipeline with this node upstream of an `onnx_model` node thus runs at batch = camera count (skellytracker ADR-ZYS9 item 5).
- The `instance_score` of each present row is 1.0, because the Tasks results have no instance score ([Graph](../graph.md#behaviour) item 8). The rows keep the order of MediaPipe.
- The variant `hand` sets the `side` of each present row from the first category of the handedness result of that hand: `Left` gives 0 and `Right` gives 1. MediaPipe gives a label for each found hand, so each present row of the variant `hand` has the side 0 or 1, never -1. The node does not change the label, and it drops the score of the label. The label follows the anatomy as the image shows it. On an image that is not mirrored, it is the side of the subject. On a mirrored image, it is the opposite of the side of the subject. On the public freemocap sample recording, the side agreed with the nearer wrist of the body model of MediaPipe for 166 of 178 hands, and for 175 of 183 hands of the same frames mirrored left to right ([ADR-Q230](../decisions/entries/Q230-the-hand-side-label-follows-the-image.md)). The variants `body`, `face` and `holistic` give -1. The output of the variant `hand` is a sided port ([Graph](../graph.md#behaviour) item 8; [ADR-A562](../decisions/entries/A562-hand-side-associate-hands-output.md)).
- The output is one `keypoints` set with `max_instances` rows, in the instance format of [Graph](../graph.md#behaviour) item 8. The node is the instance source of its output. The score of a point is the landmark visibility of MediaPipe (skellytracker ADR-88WQ item 4). A found point with no visibility value has the score 1.0 ([ADR-Y7C3](../decisions/entries/Y7C3-mediapipe-score-without-visibility-and-holistic-present-row.md) item 1). The node makes the groups of this table ([Graph](../graph.md#behaviour) item 7; skellytracker ADR-4MP6). Each point name is `<group>/<name>`:

  | `variant` | Groups | Point names | Points |
  |---|---|---|---|
  | `body` | `<node id>` | `<node id>/<name>` | 33 |
  | `hand` | `<node id>` | `<node id>/<name>` | 21 |
  | `face` | `<node id>` | `<node id>/face_0000` to `<node id>/face_0477` | 478 |
  | `holistic` | `body`, `right_hand`, `left_hand`, `face` | `body/<name>`, then `right_hand/<name>`, then `left_hand/<name>`, then `face/face_0000` to `face/face_0477` | 33 + 21 + 21 + 478 |

  The `landmark_schema` of each group is null. The registry has no MediaPipe schema yet ([open work](../decisions/open-work.md)).

- The holistic order body, right hand, left hand, face is the order of freemocap.
- The output schema has `geometry: 3d` and `depth_unit: pixel` ([Outputs](../outputs.md#fields)). The node gives source-image pixels: it multiplies the normalised x and z of a landmark by the image width, and y by the image height. Thus z is the relative depth of MediaPipe, scaled by the image width: the unit `pixel` of [Depth](../../model-sidecars/post/keypoint/schema.md#depth). An `onnx_model` node whose sidecar has `depth_unit: input_pixel` gives another scale ([ADR-A3HW](../decisions/entries/A3HW-the-depth-unit-of-an-output-names-its-scale.md)).
- The body names are the point names of `body/mediapipe_body.yaml`. The hand names are the point names of `hands/mediapipe_hand.yaml`. A face name is `face_` and the four-digit index of the point, as in `face/mediapipe_face_contour.yaml`. These files are in `skellytracker/core/detectors/keypoint_detectors/mediapipe/`.
- The 478 face points include the 10 iris points. They hold each point of the 136-point face contour subset (skellytracker ADR-V7GZ Reason).
- The variant `holistic` is single person (skellytracker ADR-V7GZ item 4). Its row is present when MediaPipe finds one or more of its parts: the body, the right hand, the left hand or the face ([ADR-Y7C3](../decisions/entries/Y7C3-mediapipe-score-without-visibility-and-holistic-present-row.md) item 2).
- The node has no `boxes` input in v1. A `boxes` input is open work (skellytracker ADR-V7GZ item 4).
- The node never uses an execution provider. The EP of the run applies only to `onnx_model` nodes ([Running](../running.md#behaviour) item 7; skellytracker ADR-9PDQ item 4). `MediapipeTasksParams` in `tracker-pipelines/reference/pipeline_config.py` has no `execution_provider`.
- The timing span is `run`. Its time counts as model time in the skellybench timing record ([Timing](../timing.md#implementer-guidance); skellytracker ADR-Q59W items 1 and 4; skellytracker ADR-9PDQ item 3).

## Validation rules

- [ ] `V-node.mediapipe_tasks-1` The variant `holistic` is single person. When `variant` is `holistic`, `max_instances` must be 1.
- [ ] `V-node.mediapipe_tasks-2` Only the variant `body` takes `size`. When `variant` is not `body`, the params must not write `size`, also not the default value `heavy` (skellytracker ADR-97X9 item 10).
- [ ] `V-node.mediapipe_tasks-3` The variant `holistic` must have no `run_if` input. The `run_if` input of another variant must name a port of the type `flag` (skellytracker ADR-9HTX item 7).

## Implementer guidance

- The node converts the BGR frame to RGB for the landmarker: one copy of the frame for each node, camera and frame. The plumbing of the run makes no other copy ([Graph](../graph.md#behaviour) item 9; skellytracker ADR-9HTX item 4).
- In `VIDEO` mode, the landmarker needs strictly increasing integer timestamps. The node gives the `timestamp_ms` of the frame, which increases ([`V-node.smooth_keypoints-3`](smooth_keypoints.md#validation-rules) gives the same rule for the smoother). Today's code makes the timestamp from `int(time.monotonic() * 1000)`. Two frames less than 1 ms apart can get the same value, and MediaPipe then raises `ValueError: Input timestamp must be monotonically increasing`. No supported Python has the coarse Windows clock of Python 3.11 and 3.12, so the timestamp of the frame is a guard (skellytracker ADR-N6E8 item 8; skellytracker ADR-EM74 item 6).
- The node must close its landmarker safely, also when the garbage collector frees the node. The gate of the Python change is the full suite on Python 3.13.18 with no hang in the MediaPipe tests, so a hang at exit is a regression (skellytracker ADR-N6E8 item 7; skellytracker ADR-EM74 item 6; skellytracker ADR-V7GZ item 4).
- When `run_if` stops the node in `VIDEO` mode, the landmarker gets no frame and no timestamp for that frame. The measurement of [ADR-6JWJ](../decisions/entries/6JWJ-mediapipe-video-landmarker-does-not-stick.md) did not measure a landmarker that gets no frame for a time.
- Today's package closes and builds a VIDEO-mode landmarker again after frames with no keypoints. The node does not do this. The measurement found no stuck landmarker on MediaPipe 0.10.33. Its scripts ran again on MediaPipe 1.2.2 (Windows, CPU), in the commit that pins `mediapipe==1.2.2`, with the same result ([ADR-6JWJ](../decisions/entries/6JWJ-mediapipe-video-landmarker-does-not-stick.md)).
- In `live` mode, `frame_index` can skip, and a call can hold a subset of the cameras (skellytracker ADR-ZYS9 items 2 and 3).
- The cameras stay separate (skellytracker ADR-ZYS9 item 1). In `VIDEO` mode, each camera thus needs its own landmarker state ([Running](../running.md#behaviour) item 5) and its own timestamp sequence.
- The output edges come from the MediaPipe YAML files (skellytracker ADR-ZYS9 item 1).

## Authoring guidance

- The built-in `mediapipe-holistic-tasks` uses the variant `holistic`. It has no keypoint parity with the old MediaPipe builders (skellytracker ADR-V7GZ items 3 and 4).
- For a face on the full frame, prefer `holistic` to `face`. Holistic found a small face on the full frame where `FaceLandmarker` found none (skellytracker ADR-V7GZ Reason).

## Examples

```yaml
nodes:
  - id: holistic
    type: mediapipe_tasks
    inputs: {image: frame.image}
    params:
      variant: holistic
outputs:
  holistic: holistic.keypoints
```
