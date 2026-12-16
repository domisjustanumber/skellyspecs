# HB6X — Glue node params: a param group for each filter, one maximum for the redetect trigger, and `points` for a score test

**Status:** absorbed into [`redetect_trigger.md#fields`](../../nodes/redetect_trigger.md#fields), [`redetect_trigger.md#behaviour`](../../nodes/redetect_trigger.md#behaviour), [`gate.md#fields`](../../nodes/gate.md#fields), [`gate.md#validation-rules`](../../nodes/gate.md#validation-rules), [`flag_when.md#fields`](../../nodes/flag_when.md#fields), [`flag_when.md#validation-rules`](../../nodes/flag_when.md#validation-rules), [`smooth_keypoints.md#fields`](../../nodes/smooth_keypoints.md#fields), [`smooth_boxes.md#fields`](../../nodes/smooth_boxes.md#fields), [`smooth_boxes.md#behaviour`](../../nodes/smooth_boxes.md#behaviour), [`smooth_boxes.md#validation-rules`](../../nodes/smooth_boxes.md#validation-rules), [`running.md#behaviour`](../../running.md#behaviour), [`README.md#validation-index`](../../README.md#validation-index), 2026-12-16 (absorb at landing). It was accepted on 2026-12-16 (user).

## Decision

1. **`redetect_trigger`.** The param `max_frames_without_redetect` replaces `redetect_interval`. It is
   required. It is the maximum number of frames from one detection request to the next. The count and
   the comparison do not change. The fitness check `max_frames_without_redetect`, with its field
   `n_frames`, is removed.
2. **`gate` and `flag_when`.** The new optional param `points` names the points whose scores count in
   the mode `score_above` on a `keypoints` port. Without `points`, each point of the row counts, as
   before.
3. **Filter group.** In `smooth_keypoints` and `smooth_boxes`, `filter` is a mapping with the
   `method` and the params of that method only. A param that applies to each method stays outside the
   group: `max_gap_ms`, `max_velocity` and `reset_after_ms`. The defaults do not change. A later
   method is a new value of `method`, not a new node type. The rules `V-node.smooth_keypoints-1` and
   `V-node.smooth_boxes-1` are removed, because the group cannot hold a param of the other method.
4. **`smooth_boxes`.** The filter `ema` and its param `previous_weight` are removed. The only method
   is `one_euro`. It is also the default.
5. **`set_params`.** A value of a group gives only the params to change. The `method` cannot change
   during a run.

## Reason

- The old name `redetect_interval` did not say that it is a maximum. The user: "it should be
  max_frames_without_redetect so it's clear that it's a maximum, not a forced interval". The check
  with the same name did the same test. The old default 1 turned off the purpose of the node, so each
  file must now state its value.
- A mean over all points cannot test one point. The MediaPipe Holistic chain starts a hand from the
  score of its wrist only.
- With the flat form, a file could hold the params of two filters, and each node needed a rule to
  refuse that. Each new method would make the list longer.
- `ema` did not use the time between two frames. After a long gap, it blended a new box with the old
  position: a box at 200 px, then a gap of 60 s, then a box at 1000 px gave 600 px. `one_euro` gives
  1000 px. `ema` came from the first tracker. No built-in used it.

## Consequences

- A pipeline file with an old param does not load. There is no conversion: no release has written a
  pipeline file.
- The built-ins keep their numbers: `max_frames_without_redetect: 150`, and the same filter values.

## Alternatives rejected

- **One node type for each smoothing method.** The graph, the ports, the state and the shared params
  are the same for each method. A change of the method would change the node type in the file.
- **`redetect_interval` with the check as the only maximum.** Two names for one test stay in the spec.

## Open work

[open-work.md](../open-work.md)
