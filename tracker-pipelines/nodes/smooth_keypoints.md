---
id: node.smooth_keypoints
title: Smooth keypoints
kind: node
vectors: vectors/node.smooth_keypoints.yaml
status: {spec: draft}
---

# Smooth keypoints

> This section is a draft. Its fields and rules can change before the section becomes `stable`.

The node `smooth_keypoints` filters the points of each instance row over time. It uses a one-euro
filter or a constant-velocity Kalman filter. It can hold a missing point for some time, refuse a
point that moves too fast, and reset the filter state of a row after a time with no point
(skellytracker ADR-7NY2 item 6). The node
uses time units: the time step comes from `timestamp_ms`, a rate is per second and a duration is in
milliseconds. A `smooth_keypoints` node with no `onnx_model` node downstream does not make a pipeline
stateful (skellytracker ADR-ZYS9 item 5).

## Fields

<!-- node-table:params -->
| Param | Type | Range | Default | Set during run | Description | Source |
|---|---|---|---|---|---|---|
| `filter` | `OneEuroKeypointFilter \| KalmanKeypointFilter` |  | `{"method": "one_euro", "min_cutoff": 1.0, "beta": 0.0, "d_cutoff": 1.0}` | yes | The filter: its `method` and the params of that method. | ADR-HB6X |
| `filter.method` | `Literal['one_euro'] \| Literal['kalman']` |  | required | no | The filter method. | KeypointSmoothingConfig.kind; ADR-HB6X |
| `filter.min_cutoff` | `float` | > 0.0 | `1.0` | yes | one_euro: the minimum cutoff frequency, in Hz. | KeypointSmoothingConfig |
| `filter.beta` | `float` | >= 0.0 | `0.0` | yes | one_euro: the speed coefficient, in Hz per px/s, or in Hz per box size per second with `speed_unit: box`. | KeypointSmoothingConfig |
| `filter.d_cutoff` | `float` | > 0.0 | `1.0` | yes | one_euro: the cutoff frequency of the derivative, in Hz. | KeypointSmoothingConfig |
| `filter.derivative_from` | `Literal['estimate', 'input']` |  | `"estimate"` | no | one_euro: the previous value of the speed. `estimate`: the filtered estimate. `input`: the input position of the last detection. | ADR-Z1QA |
| `filter.speed_unit` | `Literal['px', 'box']` |  | `"px"` | no | one_euro: the unit of the speed. `px`: pixels per second. `box`: box sizes per second, with the size of the row of the input `boxes`. | ADR-Z1QA |
| `filter.process_noise_pos` | `float` | > 0.0 | `30.0` | yes | kalman: the process noise of the position, in px² per second. | KalmanKeypointSmoothingConfig (1 px² per frame at 30 fps) |
| `filter.process_noise_vel` | `float` | > 0.0 | `2700.0` | yes | kalman: the process noise of the velocity, in (px/s)² per second. | KalmanKeypointSmoothingConfig (0.1 (px/frame)² per frame at 30 fps) |
| `filter.measurement_noise` | `float` | > 0.0 | `10.0` | yes | kalman: the measurement noise, in px². | KalmanKeypointSmoothingConfig |
| `max_gap_ms` | `float \| None` | > 0.0 | `null` | no | Hold the last value of a missing point for this many milliseconds after its last detection. Empty: no hold. | KeypointSmoothingConfig.max_gap_frames |
| `max_velocity` | `float \| None` | > 0.0 | `null` | yes | Refuse a point that moves faster than this many pixels per second since its last detection. Empty: accept each point. | KeypointSmoothingConfig |
| `reset_after_ms` | `float \| None` | > 0.0 | `null` | no | Clear the filter state of a row after this many milliseconds with no valid point. Empty: no reset. | KeypointResetPolicyConfig |
| `filter_z` | `bool` |  | `false` | no | Filter the z of each point as a third axis. `false`: the node does not filter z. | ADR-Z1QA |
<!-- /node-table:params -->

<!-- node-table:ports -->
| Port | Direction | Type |
|---|---|---|
| `keypoints` | input | `keypoints` |
| `boxes` | input | `boxes` |
| `keypoints` | output | `keypoints` |
<!-- /node-table:ports -->

- `filter` is a param group: it holds the `method` and the params of that method only
  ([ADR-HB6X](../decisions/entries/HB6X-param-forms-of-the-glue-nodes.md)). The method `one_euro` has
  `min_cutoff`, `beta`, `d_cutoff`, `derivative_from` and `speed_unit`. The method `kalman` has `process_noise_pos`,
  `process_noise_vel` and `measurement_noise`. A load refuses a param of the other method
  ([`V-pipeline.graph-7`](../graph.md#validation-rules)). A file that writes `filter` must write its
  `method`. Without `filter`, the method is `one_euro` with its defaults.
- `max_gap_ms`, `max_velocity`, `reset_after_ms` and `filter_z` are params of the node. They apply
  to each method.
- `filter.derivative_from` gives the previous value that the speed of step 7 reads. With `estimate`,
  the default, it is the filtered estimate. With `input`, it is the input position of the last
  detection of the point ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).
- `filter.speed_unit` gives the unit of the speed of step 7. With `px`, the default, the speed is in
  pixels per second, and `beta` is in Hz per px/s. With `box`, the speed is in box sizes per second,
  and `beta` is in Hz per box size per second. The box size comes from the input `boxes`. The same
  `beta` then gives the same filter for a large and for a small instance. `max_velocity` stays in
  pixels per second with each value.
- The input `boxes` is optional. The node always has this port. A file connects it only with
  `filter.speed_unit: box`, and that value needs it (`V-node.smooth_keypoints-4`). Row `i` of `boxes` goes with row `i` of `keypoints`
  (`V-node.smooth_keypoints-5`). The node reads only the width and the height of a box.
- `filter_z: true` makes z a third axis of the filter. It needs a `3d` input with the depth unit
  `pixel` (`V-node.smooth_keypoints-6`). With `false`, the default, the node does not filter z.
- The units: `min_cutoff` and `d_cutoff` are in Hz. `max_velocity` is in pixels per second.
  `process_noise_pos` is in px² per second, `process_noise_vel` in (px/s)² per second and
  `measurement_noise` in px². `max_gap_ms` and `reset_after_ms` are in milliseconds.
- The defaults of the method `kalman` are the frame-unit defaults of today at 30 fps: 1 px² and
  0.1 (px/frame)² per frame give 30 px²/s and 2700 (px/s)²/s.
- The output `keypoints` has the names, the rows and the shapes of the input. The node filters x
  and y, and z with `filter_z`. An output row is present when it has a point whose x and y are not NaN. Step 10 gives the
  `instance_score`, the `track_ids` and the `side` of each row. Step 11 gives the score, the
  `raw_score` and the z of each point.

## Behaviour

1. **Running mode.** In the running mode `image`, the output is the input, and the node keeps no
   state (skellytracker ADR-ZYS9 item 2). The
   steps that follow apply to `video` and `live`.
2. **Empty input.** Before the first input that is not empty, the node does not run, and its output
   is empty. After it, an empty `keypoints` input does not stop the node. The node runs on rows in
   which each point is missing, with the shapes of the last input. This is a rule of the node, as
   [Graph](../graph.md#behaviour) item 6 allows: an empty input is a miss for the gap hold and for
   the reset.
3. **Time.** `t` is the `timestamp_ms` of the frame ([Running](../running.md#behaviour)). The time
   step, in seconds, is:

   ```text
   dt = (t - previous t) / 1000
   ```

   The previous `t` is that of the last frame that the node ran on. `timestamp_ms` must increase
   from frame to frame, in `video` and in `live` (`V-node.smooth_keypoints-3`).
4. **State.** The state of one camera has a state for each row `i`, with one state for each point
   `j` ([Running](../running.md#behaviour) item 5). A point is valid when its x and its y are not
   NaN. The state of a row is empty at the start and after a reset (step 9).
5. **First frame of a row.** When the state of row `i` is empty, row `i` of the output is row `i` of
   the input. The state of each point is then:
   - `est = (x, y)` when the point is valid, else NaN;
   - the one-euro derivative `d = 0` and the Kalman velocity `v = 0`, for each axis;
   - `cov = cov_init = diag(10 · measurement_noise, 9000)` for each axis. The velocity variance
     9000 (px/s)² is a constant: 10 (px/frame)² at 30 fps;
   - `t_detected = t` and `(x_detected, y_detected) = (x, y)` when the point is valid, else empty.
     `t_detected` is the time of the last detection of the point. `(x_detected, y_detected)` is the
     input position of that detection, before the filter.
   - With `filter_z: true`, the z axis has an `est`, a `d`, a `v` and a `cov` of its own.
     Its `est` is the z of the input when the point is valid, else NaN. `z_detected` is the z of the
     input when the point is valid and that z is not NaN, else empty (step 6.6).

   The row also keeps `t_valid = t`, the time of the last frame on which the input row had a valid
   point, or the time of the frame that made the state.
6. **Next frames.** For each point of a row with a state:
   1. `has_est` is true when `est` is not NaN.
   2. `detected` is true when the point is valid. When `detected` and `has_est` are true and
      `max_velocity` is set, the node refuses a point that moves too far since its last detection
      ([ADR-C8W9](../decisions/entries/C8W9-smooth-keypoints-speed-limit-from-the-last-accepted-position.md)):

      ```text
      distance = sqrt((x - x_detected)² + (y - y_detected)²)
      detected = distance <= max_velocity · (t - t_detected) / 1000
      ```

   3. When `detected`, `t_detected = t` and `(x_detected, y_detected) = (x, y)`. A refused point
      changes none of these values.
   4. `hold` is true when the point is not `detected`, `has_est` is true, `max_gap_ms` is set and
      `t - t_detected <= max_gap_ms`.
   5. The filter of step 7 or step 8 gives the output point and the new state.
   6. With `filter_z: true`, z is a third axis of step 7 or step 8. It has the params of
      x and y. A point stays valid from its x and its y only, and step 6.2 reads only x and y. The
      z axis has a measurement when the point is `detected` and its z is not NaN. The z axis has
      an estimate when its `est` is not NaN. In step 7 and step 8, the z axis reads these two
      values in place of `detected` and `has_est`. `hold` is that of the point. Thus a `detected`
      point with z NaN has the output z NaN, and its z axis has no estimate. The next z of the
      input then starts the axis again. When the z axis has a measurement, `z_detected` becomes
      the z of the input, after the filter of this frame ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).
7. **Method `one_euro`.** Each axis has its own values. `z` is the measurement of the axis (x or y,
   or the z of the point with step 6.6), `est` its estimate and `d` its derivative. `d` is in pixels
   per second, or in box sizes per second with `speed_unit: box`.

   ```text
   alpha(f, dt) = 1 / (1 + 1 / (2π · f · dt))
   ```

   - `detected` and `has_est`:

     ```text
     a_d = alpha(d_cutoff, dt)
     d   = a_d · (z - previous) / (size · dt) + (1 - a_d) · d
     a   = alpha(min_cutoff + beta · |d|, dt)
     est = a · z + (1 - a) · est
     ```

     The output is `est`.
     - `previous`: with `derivative_from: estimate`, `previous = est`. With `input`, `previous` is
       the value of the axis in `(x_detected, y_detected)`, or `z_detected`, as it was before
       step 6.3 and step 6.6 of this frame. It is thus the input of the last detection before
       this frame, and not the input of this frame. The line of `est` reads `est` with each value.
     - `size`: with `speed_unit: px`, `size = 1`. With `box`, `size = (w + h) / 2` of row `i` of
       the input `boxes`, in pixels. Each axis of the row reads this one size, also z.
     - With `speed_unit: box`, a row has no box size on a frame in four cases: the input `boxes` is
       empty, row `i` of `boxes` is not present, `size < 1e-6`, or `size` is NaN. The `size` of a
       present row is NaN when its `w` or its `h` is NaN. On such a frame, an axis that is
       `detected` and `has_est` does not do the four lines above. Its output is `z`. Its `est` and its
       `d` keep their values. No other step changes: the frame is a detection for step 6.3 and
       step 6.6, and it is not a miss for step 9. The three cases below read no size ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md); [ADR-3TM0](../decisions/entries/3TM0-smooth-keypoints-nan-box-size-and-depth-units-of-the-input.md)).
   - `detected` and not `has_est`: `est = z`. The output is `z`. `d` does not change.
   - `hold`: the output is `est`. The state does not change.
   - Else: the output is NaN, and `est = NaN`. `d` does not change.
8. **Method `kalman`.** Each axis has its own state `[position, velocity]` = `[est, v]`, with `v` in
   pixels per second, and its own covariance `cov` (2 × 2). The process noise grows with `dt`:

   ```text
   F     = [[1, dt], [0, 1]]
   noise = diag(process_noise_pos, process_noise_vel) · dt
   H     = [1, 0]
   ```

   - Not `has_est`: `v = 0` and `cov = cov_init`. When `detected`, `est = z` and the output is `z`.
     Else `est = NaN` and the output is NaN.
   - `has_est`: first the prediction:

     ```text
     est⁻ = est + v · dt
     cov⁻ = F · cov · Fᵀ + noise
     ```

     - `detected`:

       ```text
       s    = cov⁻[0][0] + measurement_noise
       gain = (cov⁻[0][0] / s, cov⁻[1][0] / s)
       est  = est⁻ + gain[0] · (z - est⁻)
       v    = v + gain[1] · (z - est⁻)
       cov  = (I₂ - gain · H) · cov⁻
       ```

       `I₂` is the 2 × 2 identity matrix. The output is `est`.
     - `hold`: `est = est⁻` and `cov = cov⁻`. `v` does not change. The output is `est⁻`.
     - Else: `est = NaN`, `v = 0` and `cov = cov⁻`. The output is NaN.
9. **Reset.** After the filter step of each frame, the node examines each row with a state. When
   the input row has a valid point, `t_valid = t`. Else, when `reset_after_ms` is set and
   `t - t_valid >= reset_after_ms`, the state of the row becomes empty. The next frame of the row is
   a first frame (step 5). A miss is a frame where the input row has no valid point, before
   step 6.2.
10. **Rows.** Row `i` of the input gives row `i` of the output. Without an `associate` node, the
    rows have no track identity, so row `i` of two frames can be two persons
    (skellytracker ADR-ZYS9 item 1).
    When output row `i` is not present, it has the padding values of
    [Outputs](../outputs.md#fields). When output row `i` is present and input row `i` is present,
    the `instance_score`, the `track_ids` and the `side` of output row `i` come from input row `i`. A held point
    (step 6.4) can make output row `i` present when input row `i` is not present. The node then
    holds the row: it keeps the `instance_score`, the `track_ids` and the `side` of the last frame on
    which input row `i` was present, or the padding values when input row `i` was never present. The
    values do not decay
    (skellytracker ADR-97X9 item 2; [ADR-C8W9](../decisions/entries/C8W9-smooth-keypoints-speed-limit-from-the-last-accepted-position.md)).
11. **Points.** The node does not filter the score or the `raw_score` of a point. It filters the z of a point only with `filter_z` ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md); [ADR-C8W9](../decisions/entries/C8W9-smooth-keypoints-speed-limit-from-the-last-accepted-position.md)):
    - The score and the `raw_score` of an output point whose x and y are not NaN are those of the
      input point. A held point thus has the score 0 when the input point is missing, and the score
      of the refused point when step 6.2 refused it.
    - An output point with x and y NaN has the score 0 and the `raw_score` 0.
    - For a `3d` input with `filter_z: false`, the z of a `detected` point, and of a valid point on the first frame of a row
      (step 5), is the z of the input. Each other point has z NaN, also a held point.
    - With `filter_z: true`, the z of a valid point on the first frame of a row
      (step 5) is the z of the input, and the z of each other point of that frame is NaN. On each
      next frame, the z of a point is the output of the z axis (step 6.6). A held point thus has
      the estimate of z with the method `one_euro` and the prediction of z with the method
      `kalman`, or NaN when the z axis has no estimate. An output point with x and y NaN has z NaN
      ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).

## Validation rules

- [ ] `V-node.smooth_keypoints-3` In the running modes `video` and `live`, the `timestamp_ms` of each frame must be greater than the `timestamp_ms` of the frame before. The rule compares the frames of one camera. [Running](../running.md#behaviour) item 2 gives the refusal of a call that breaks it (skellytracker ADR-97X9 item 9).
- [ ] `V-node.smooth_keypoints-4` `filter.speed_unit: box` needs a connected `boxes` input. The input `boxes` must not be connected with another value of `filter.speed_unit`, or with the method `kalman`. The load checks this rule ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).
- [ ] `V-node.smooth_keypoints-5` `boxes` must have the instance source and the number of rows `I` of `keypoints`. The host checks this at load, from the instance sources of the connected outputs ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md)).
- [ ] `V-node.smooth_keypoints-6` When `filter_z` is `true`, the input `keypoints` must have the `geometry` `3d`, and each depth unit of the z of the input must be `pixel` ([Outputs](../outputs.md#fields)). The host checks this at load. The sidecar of an `onnx_model` node gives the two values. A `mediapipe_tasks` node gives `3d` and `pixel`. The z of a point has the depth unit of the inference node that gave it. A glue node that copies a z does not change its unit. Thus the z of the output of a `merge`, an `assign_keypoints` or a `first_of` node can have two or more depth units ([ADR-Z1QA](../decisions/entries/Z1QA-smooth-keypoints-speed-options-and-depth.md); [ADR-3TM0](../decisions/entries/3TM0-smooth-keypoints-nan-box-size-and-depth-units-of-the-input.md)).

## Implementer guidance

- The Behaviour follows skellytracker/core/temporal_processing/keypoint_filtering.py
  (`apply_one_euro_filter`, `apply_kalman_filter`) and
  skellytracker/core/temporal_processing/keypoint_reset_policy.py (`KeypointResetPolicy.should_reset`).
  Today's code uses frame units: skellytracker/core/tracker/detection_stage.py
  (`_dt_from_context`) always gives `dt = 1.0`. At 1000 ms per frame, the time-unit params have the
  numbers of the frame-unit params, and most cases of the vector file use this rate. The notes of
  the vector file give the comparison.
- Today the velocity test compares the distance from the filtered estimate with `max_velocity` for
  each frame. This section compares the distance from the last accepted input position with
  `max_velocity` times the time since the last detection. The filtered estimate is behind a point that
  moves. A test from the estimate thus refuses a point that moves at a constant speed below the limit.
- Today's reset policy counts misses, with a back-off (`max_consecutive_misses`,
  `backoff_multiplier`, `max_backoff_misses`), and calls `reset_temporal_state()` of a detector
  (skellytracker/core/tracker/detection_stage.py (`DetectionStage._apply_reset_policy`)), to free a
  stuck MediaPipe VIDEO-mode tracker. In this section, the reset clears the filter state of the node
  after a time with no valid point, with no back-off. A pipeline file cannot call a detector. The
  node `mediapipe_tasks` has no reset: a VIDEO-mode landmarker finds a person again after a gap
  ([ADR-6JWJ](../decisions/entries/6JWJ-mediapipe-video-landmarker-does-not-stick.md)).
- The one-euro derivative `d` keeps its value while a point is missing, and also when the point
  starts again without a reset. Today's code does the same.
- The score and the `raw_score` of a missing input point are 0
  ([Decoded keypoints](../../model-sidecars/post/keypoint/schema.md#decoded-keypoints)). A node that
  filters on the score thus drops a point that is held because its input is missing.
- On the first frame of a row, the output is the input. The velocity test does not apply.
- The reference model checks `V-node.smooth_keypoints-4`, and `check_structure` checks the instance
  sources of `V-node.smooth_keypoints-5`. The reference model reads no sidecar, so it does not
  check `V-node.smooth_keypoints-6`. The reference module checks that rule: a vector case gives a
  `2d` input as an input with no `z`, and the depth units of the z of the input in `depth_units`.
- `V-node.smooth_keypoints-6` has this reason: `beta`, the noise params of the method `kalman` and
  the box size are in pixels, so the filter of a z in `m` or `mm` has params of another unit.
- The resolved form of a config leaves out `filter.derivative_from: estimate`,
  `filter.speed_unit: px` and `filter_z: false` ([File](../file.md#behaviour) item 8). A host that
  writes them changes the `pipeline_sha256` of each file with this node.

## Authoring guidance

- At 30 fps with the default cutoff of 1 Hz, `alpha(1, 1/30) ≈ 0.17`, so the smoothing is strong.
  A smaller `min_cutoff` gives more smoothing and more lag. A larger `beta` gives less lag when a
  point moves fast.
- The params do not depend on the frame rate. The same file gives nearly the same filter at 30 fps
  and at 60 fps, and in `live` with dropped frames. The first detected point after a hold is an
  exception for the method `one_euro`: step 7 uses the `dt` of one frame, not the time of the gap. At
  a higher frame rate, that output point is thus nearer to the held point. With
  `derivative_from: input`, the speed of that frame also reads an input that is older than one
  frame. After a frame on which a row had no box size, step 7 reads an estimate that is older than
  one frame.
- Use `speed_unit: box` when the size of the instance in the image changes: one `beta` then fits a
  near and a far instance, and each image resolution. A `boxes_from_points` node can make the box
  from points of the same `keypoints` value. Give it a box whose size follows the instance and
  not its pose.
- Use `filter_z` only when a consumer reads z.
- Use `max_velocity` together with `max_gap_ms`. Then a refused point holds its last estimate and
  does not become NaN.
- With the method `kalman`, a held point moves on with its velocity. With `one_euro`, it stays at
  its last estimate.
- Use `reset_after_ms` to stop a long hold, and to clear the old derivative or covariance of a row
  after the person leaves the image.
- To smooth the final keypoints, put the node after the last inference node. Then it does not limit the
  batch (skellytracker ADR-ZYS9 item 5).

## Examples

The vector file [`node.smooth_keypoints.yaml`](../vectors/node.smooth_keypoints.yaml) holds the
worked cases.

The frame-unit params `min_cutoff: 0.5`, `beta: 0.05`, `max_gap_frames: 3` and
`max_velocity: 80.0` at 30 fps become these time-unit params:

```yaml
- id: smooth
  type: smooth_keypoints
  inputs: {keypoints: body.keypoints}
  params:
    filter: {method: one_euro, min_cutoff: 15.0, beta: 0.05}
    max_gap_ms: 100
    max_velocity: 2400.0
```
