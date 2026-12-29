# The options of `smooth_keypoints`

These facts are evidence for
[ADR-Z1QA](../entries/Z1QA-smooth-keypoints-speed-options-and-depth.md).

## The proposal

- MediaPipe-Exporter, branch `v2`, commit `1a160313`:
  [`drafts/proposal-smooth-keypoints/proposal.md`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/1a160313177e301266c6f951c491c9df6c826812/drafts/proposal-smooth-keypoints/proposal.md).
  It gives four options, B1 to B4. The entry lands B2 as `filter.derivative_from`, B1 as
  `filter.speed_unit` with the input `boxes`, and B3 as `filter_z`. It does not land B4, a
  filter of the score.
- The proposal gives measurements. The entry does not use them. A review of the proposal found
  that the text of one table does not describe the statistic that its script prints.

## The source

A review of the proposal read these lines of MediaPipe 1.2.2, commit
`2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f`. This session did not read them again.

- The speed of the one-euro filter is `(value - previous) * value_scale * frequency`. The
  previous value is the previous raw input when the switch `use_filtered_derivative` is false,
  else the previous estimate
  ([`mediapipe/util/filtering/one_euro_filter.cc:105-108`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/util/filtering/one_euro_filter.cc#L105-L108)).
- `value_scale` is `1 / object_scale`. With a ROI, the object scale is `(w + h) / 2` of the ROI
  in pixels. Below a lower limit with the default `1e-6`, the output is the input and no filter
  runs. z has the filter, with the params and the scale of x and y
  ([`mediapipe/calculators/util/landmarks_smoothing_calculator_utils.cc:232-257`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/landmarks_smoothing_calculator_utils.cc#L232-L257),
  [`:361-367`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/landmarks_smoothing_calculator_utils.cc#L361-L367)).
- With the ROI stream connected and no ROI on a frame, the source takes the scale from the
  points. The node gives the input in this case. This is a rule of the node, not of the source.

## The second calculation of the vector cases

- `scripts/z1qa_smooth_keypoints_options.py` computes the 16 new cases of
  `vectors/node.smooth_keypoints.yaml` from the Behaviour text. It does not import the
  reference module, and it holds no number of the proposal.
- Command, from the repository root, with Python 3.12 of the group `specs`:
  `uv run --group specs python tracker-pipelines/decisions/scripts/z1qa_smooth_keypoints_options.py <file>`,
  then `uv run --group specs python tools/make_vectors.py land <file> --replaces`.
- Result of one run on 2026-12-29: `land: no problems`. Each value of the script agreed with the
  reference module within the tolerance `1e-9` of the vector file, after the rounding to 6
  decimals. The calculation has no random part, so it has no spread.
- One session wrote the script and the change of the reference module. The script is a
  second calculation. It is not an independent implementation of a host, so the new cases have
  no `verified_against` entry.
- Before the change, the reference model gave the hash
  `85f4fd09c022b10d89238affa312c66d5740dbf99dffe44efbc735b09fa3d060` for the config of the test
  `test_a_smooth_keypoints_node_with_the_default_options_keeps_the_pipeline_hash`
  (`reference/pipeline_config.py` at `e94ca95`). After the change, it gives the same hash.
