# C8W9 — `smooth_keypoints` measures the speed limit from the last accepted input position, and a missing point has the score 0

**Status:** absorbed into [`smooth_keypoints.md#fields`](../../nodes/smooth_keypoints.md#fields), [`smooth_keypoints.md#behaviour`](../../nodes/smooth_keypoints.md#behaviour), [`smooth_keypoints.md#authoring-guidance`](../../nodes/smooth_keypoints.md#authoring-guidance), [`graph.md#behaviour`](../../graph.md#behaviour), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user: the owner approved the change of the review of 2026-12-23).

## Decision

1. **Speed limit.** The test of `max_velocity` compares the input point with
   `(x_detected, y_detected)`: the input position of the last detection of the point, before the
   filter. This is a new value of the state of each point. The time of the test stays the time since the last
   detection. A refused point changes neither the position nor the time.
2. **Missing point.** An output point with x and y NaN has the score 0 and the `raw_score` 0, also
   when the node refused an input point with a score.
3. **z.** The z of a `detected` point is the z of the input. Each other point has z NaN, also a held
   point.
4. **Side.** A row that the node holds keeps the `side` of the last frame on which its input row was
   present, as its `track_ids`.
5. **Frame rate.** The first detected point after a hold uses the `dt` of one frame in the method
   `one_euro`. The formula does not change. The guidance now says that this output point depends on the
   frame rate.

Items 1 and 2 are the change that the review describes. The detail of item 3 is a choice of the
session that landed the change.

## Reason

- The filtered estimate is behind a point that moves. The old test measured from the estimate, so the
  distance grew on each frame at a constant speed. In the vector case
  `a-steady-point-below-the-speed-limit-passes`, the point moves at half of the limit. The old test
  refused it.
- A point with NaN coordinates and a score greater than 0 broke the rule of
  [Graph](../../graph.md#behaviour) item 8: a missing point has the score 0.
- A held point is not a measurement of this frame, and the node does not filter z. The z of a refused
  point is not the depth of the held position.

## Consequences

- The results of a pipeline with `max_velocity` change. An implementation needs the new state value.

## Alternatives rejected

- **The z of the last detection for a held point.** It needs one more state value for a value that the
  node does not filter.
- **The score 0 for each held point.** The review does not ask for it. A held point whose input is
  missing already has the score 0.
