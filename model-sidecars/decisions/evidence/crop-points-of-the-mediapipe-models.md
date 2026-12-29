# Crop points of the MediaPipe models

These facts are evidence for
[ADR-3DQA](../entries/3DQA-crop-only-group-of-a-landmark-schema.md).

- MediaPipe-Exporter, branch `v2`, commit `1a160313`, read in this session. The schema
  [`MediaPipe_Pose35.yaml`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/1a160313177e301266c6f951c491c9df6c826812/exports/landmark_schemas/MediaPipe_Pose35.yaml)
  has the groups `body` and `pose_crop`. The schemas `MediaPipe_PoseCrop4`,
  `MediaPipe_HandCrop2` and `MediaPipe_FaceCrop6` have one group each, of crop points. Their
  sidecars have `skeletons: []`. No schema has the key `crop_only`.
- The removed open-work item gave the steps from the two points of the hand crop model to
  its ROI (MediaPipe-Exporter
  [`docs/mediapipe-whole-body.md:381-394`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/8f708a1ddecd8e035de15a5a9a7b652af035a58a/docs/mediapipe-whole-body.md#L381-L394)).
  This session did not read these lines again.
- No host reads `crop_only`. The check of `V-post.keypoint.schema-5` in skellytracker
  (`core/model_spec/rules/keypoint.py`) passes an empty list.
