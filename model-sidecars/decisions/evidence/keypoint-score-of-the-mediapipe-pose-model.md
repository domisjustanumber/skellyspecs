# The score of a point of the MediaPipe pose model

These facts are evidence for
[ADR-4DET](../entries/4DET-score-component-of-a-keypoint-coordinates-output.md).

- MediaPipe-Exporter, branch `v2`, commit `1a160313`:
  [`drafts/proposal-keypoint-scores/proposal.md`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/1a160313177e301266c6f951c491c9df6c826812/drafts/proposal-keypoint-scores/proposal.md).
  It gives two forms. The entry lands its form 1, with the changes of a review.
- The export code of the pose landmark model, read in this session
  ([`mediapipe_exporter/families/pose35/__init__.py:92-98`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/1a160313177e301266c6f951c491c9df6c826812/mediapipe_exporter/families/pose35/__init__.py#L92-L98)).
  The raw model gives one tensor with five values for each of 39 points. The export joins
  `x`, `y` and `z` with a `Concat` to the output `landmarks` `(B, 35, 3)`. It applies a
  `Sigmoid` to the fourth value and gives it as a second output `keypoint_scores` `(B, 35)`.
  With the change, the score is one more input of that `Concat`.
- The proposal says that the score of a body point was wrong by up to 0.98 on 300 frames.
  This session did not repeat the measurement. Before the change, a keypoint of a present
  instance had the score `1.0`, and not the crop score, as the proposal says.
- A review of the proposal read these lines of MediaPipe 1.2.2, commit
  `2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f`. This session did not read them again.
  - The source applies a sigmoid to the visibility and to the presence of each point
    ([`mediapipe/tasks/cc/vision/pose_landmarker/pose_landmarks_detector_graph.cc:156-160`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/pose_landmarker/pose_landmarks_detector_graph.cc#L156-L160)).
  - The holistic graph refuses a hand when the visibility of its wrist is not above 0.1
    ([`mediapipe/tasks/cc/vision/holistic_landmarker/holistic_hand_tracking.cc:81-93`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/holistic_landmarker/holistic_hand_tracking.cc#L81-L93)).
- The 18 new cases of `vectors/post.keypoint.decode.coordinate.yaml`: `tools/make_vectors.py`
  wrote `expect` of the 6 numeric cases with the formula module
  `tools/vector_formulas/post_keypoint_decode_coordinate.py`. The session wrote `expect` of
  the 12 validator cases. No implementation ran a case.
