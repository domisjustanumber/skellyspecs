# Open work

This file holds the open work of the [decision log](README.md) of the pipeline spec. The
implementation-stage work is in the
implementation plan (`specs/sidecar-implementation-plan.md` of skellytracker). The other repository state is in the
root [open-work.md](../../decisions/open-work.md).

## Draft spec

- **Crop border.** An `onnx_model` node crops a rotated box with `affine_crop`
  ([ADR-G3FA](../../model-sidecars/decisions/entries/G3FA-affine-crop-rotated-roi.md)). Its border is
  constant. The MediaPipe hand chain fills the border with the edge pixels. That border mode waits
  for a sidecar proposal (the spec defects of the
  [sidecar open work](../../model-sidecars/decisions/open-work.md#spec-defects)). The decomposed
  MediaPipe example needs it.
- **Multi-person identity.** v2.0.0 tracks one person (`V-pipeline.graph-11`;
  skellytracker ADR-TH8E). Each `track_ids` value is -1
  ([Graph](../graph.md#behaviour) item 8). A later `associate` node type gives the rows an identity
  and removes the limit.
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
- **Side label in `assign_keypoints`.** MediaPipe gives a handedness label for each hand: the side
  of the hand of the subject. A mirrored input image inverts the label. `assign_keypoints` uses only
  the anchor distance. A later change can use a side label of the source in `assign_keypoints`, for
  example to put a left hand only
  in the slot `left_hand`
  (skellytracker ADR-KW76 item 8).
- **Form of the JPEG buffer.** A caller gives a JPEG frame as "the bytes of one JPEG image"
  ([Running](../running.md#fields)). The concrete type of the buffer from the camera ring buffer
  is not decided. The camera layer proposes `bytes`. The name of the rotation field
  `rotation_deg` is also not decided ([ADR-P245](entries/P245-jpeg-frame-input.md)).

## Ideas

These ideas are optional. They have no stage.

- **OpenPose export.** An adapter can write a `keypoints` output in the OpenPose `POSE_KEYPOINT`
  form, so that ComfyUI nodes can read it
  (skellytracker ADR-KW76 item 8).
