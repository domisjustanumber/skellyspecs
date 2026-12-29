# The parity limits of a score component

These facts are evidence for
[ADR-P1QC](../entries/P1QC-score-limits-of-a-keypoint-coordinates-output.md).

## The questions and the answer

On 2026-12-29 the user answered "Q111. Yes, bring them back as more questions and do that." to
the question "Should I design a separate limit for the score column next, and bring the actual
numbers back to you as their own question?". A session then made the design and asked the
seven questions below. The answer of the user to them, on 2026-12-29: "Q112 to 118, yes."

- **Q112 - A separate limit for the score column:** "Today the check file gives one number to
  a point output, and that number is sized for positions. With the smaller model files it lets
  any score through. Should a point output that carries scores get two numbers, one for
  positions and one for scores, and should a check file with only one number be refused for
  such a model?" Recommendation: "Yes. It is the same fix that the one-stage models already
  have, and no check file that exists today is affected."
- **Q113 - The size of that limit:** "Should the score limit be the numbers that every other
  score already uses: 0.0001 for the full-precision file and 0.002 for the half-precision
  file?" Recommendation: "Yes. These numbers are 50 to 1000 times smaller than the lowest
  score threshold in use (0.1), so a difference inside them cannot change a decision in
  practice. The body model measures 0.000017 and 0.00077 on the CPU, well inside. I do not
  propose a new number."
- **Q114 - The large difference on TensorRT:** "On TensorRT, the half-precision body model
  gives a few scores that are off by up to 0.106, while the typical difference is 0.0001 and
  the same file on the CPU is off by only 0.00077. Your existing rule for graphics cards (the
  average difference is at most 0.05) lets this pass. Should that rule stay as it is, with
  this recorded as behaviour of TensorRT and not as a fault of the model file?"
  Recommendation: "Yes. The file is healthy; TensorRT is already less exact with the
  full-precision file. A limit on the single worst score was tried before and failed healthy
  files. One caution: 0.106 is larger than the 0.1 wrist threshold, so on TensorRT with half
  precision a wrist score near the threshold could flip. That is for the per-machine certify
  check to show, and the exporter should record the average, which is missing today."
- **Q115 - Store the original scores:** "Should the check file also store the score that the
  original model gives for each point, with the measured difference to the exported file, as
  the one-stage models already do?" Recommendation: "Yes. Without it, the reviewer's check
  never compares these scores with the original at all, and the rule of Q116 has nothing to
  read. It is one small list per test crop."
- **Q116 - A point that only one side drops:** "A score of exactly zero makes a point
  'missing'. When one side drops a point this way and the other keeps it, should the check
  pass only if the other side's score is no larger than the measured score difference, and
  fail otherwise? This is the rule of the one-stage models." Recommendation: "Yes. It lets
  through the harmless case (a score of one hundred-millionth rounded to zero) and still
  catches a file that wrongly zeroes real scores."
- **Q117 - No new format number:** "Should the check file keep format number 2? The released
  branches read number 1, number 2 is already the new number for this round of work, and no
  released program reads 2 yet." Recommendation: "Yes. The same rule was already applied to
  two earlier changes on this branch. Number 3 would mean rewriting eight check files in
  three exporters with no other change."
- **Q118 - Models that are checked only as a chain:** "The MediaPipe hand models are checked
  only through the full chain against MediaPipe, and the body model may go the same way. That
  chain check compares positions, not point scores, so Q115 and Q116 would not apply to such
  a model, and its scores would be compared with the original only in the exporter's own
  test. Should this be left as recorded open work for now?" Recommendation: "Yes. The body
  model never gives a score of zero (it has a floor), so nothing breaks today. Adding scores
  to the chain check needs limits that you set per chain, and it is better designed once the
  body model's check plan is known."

## The measured differences of the one model

The one model with a `score` component is the pose landmark model of MediaPipe-Exporter,
`mediapipe-pose35`. These numbers are numbers of the exporter session, of 2026-12-29
(MediaPipe-Exporter, branch `v2`, commit `303528f`,
[`decisions/evidence/DTT1-score-of-the-body-model.md`](https://github.com/domisjustanumber/MediaPipe-Exporter/blob/303528fab444db9518ea566750f34f7f15806081/decisions/evidence/DTT1-score-of-the-body-model.md)).
This session read the file. It did not repeat a run. The file says that a local script, which
git does not hold, compared the fp16 file with the fp32 file.

- The input is 15 body crops with 35 points: 525 scores. The score has the floor `1e-6` of
  the graph.
- The source is LiteRT with the sigmoid in float64.

| EP | Largest: fp32 to source | Largest: fp16 to source | Largest: fp16 to fp32 | Mean: fp16 to fp32 |
|---|---|---|---|---|
| `cpu` | 0.000017 | 0.00077 | 0.00077 | 0.000046 |
| `cuda` | 0.0053 | 0.0077 | 0.0096 | 0.00049 |
| `trt-rtx` | 0.016 | 0.091 | 0.106 | 0.0022 |
| `directml` | 0.0000069 | 0.064 | 0.064 | 0.0020 |

- The median difference of fp16 to fp32 is at most 0.00011. No score changes its side of 0.1.
- Each mean is below the limit 0.05 of ADR-V59Y: on `trt-rtx` by a factor of 22.
- The `trt-rtx` value is behaviour of the EP. The same fp16 file on `cpu` is 0.00077 from the
  source, and the fp32 file on `trt-rtx` is 0.016 from the source, with no fp16 arithmetic.
- No number of the table is the quantity of the raw check. The raw check compares one file on
  the CPU EP of two systems. That noise is not measured for this model.

## The source of each limit

- The values of `raw_limit`: skellytracker ADR-T41E. A session with no graph optimization and
  one thread, as a stand-in for another CPU, differs from the default session by 0.005 px
  for a box and 0.00001 for a score with fp32, and by 0.63 px and 0.0002 with fp16. "The
  starting values of `raw_limit` are about 10 times these values."
- The export error is a different quantity. `final_limit` holds it, as the measured value with
  no margin (ADR-MJ9R). Example: the fp16 file `n` of a model with packed keypoints of
  Ultralytics-Exporter has `raw_limit` `keypoint_score: 0.002` and `final_limit`
  `keypoint_score: 0.00354` (its branch `v2`, commit `ce4950f`,
  `payloads/yolo26-coco17/parity/parity.yaml`, local (secondary)).
- The thresholds that read a score: 0.1 for the visibility of a wrist in the holistic graph of
  MediaPipe
  ([the score of a point of the MediaPipe pose model](keypoint-score-of-the-mediapipe-pose-model.md));
  `score_min` 0.4 of the pass rule of the EP certification of skellytracker
  (skellytracker ADR-1N9Y item 16, branch `dom/more-models`, commit `9ec53a8f`,
  [`decisions/entries/1N9Y-ep-store-install-and-certification-consolidation.md`](https://github.com/domisjustanumber/skellytracker/blob/9ec53a8fb3bd1e9d9fc542f68a5f0d7a49036e0f/decisions/entries/1N9Y-ep-store-install-and-certification-consolidation.md)
  (secondary)); `min_crop_score: 0.5` of the hand and pose models.

## The parity files of the exporters

Read on 2026-12-29 in local clones (secondary). Each file has `parity_format: 2`.

| Exporter, branch, commit | Parity files | Form of `raw_limit` |
|---|---|---|
| OpenMMLab-Exporter, `dom/more-models`, `67a3a07` | 4: three SimCC models and `yolox-person` | one number for each output |
| Ultralytics-Exporter, `v2`, `ce4950f` | 2: `yolo26` and `yolo26-coco17` | the mapping of a `packed_detections` output |
| MediaPipe-Exporter, `v2`, `303528f` | 2: `mediapipe-hand21` and `mediapipe-palm7`, chain reference | one number for each output |
| Roboflow-Exporter, `main`, `623103f` | none | |

- No sidecar of these exporters but `mediapipe-pose35` has a `score` component, and that
  model has no parity file. Thus no parity file changes, and none becomes invalid.
- `parity_problems` of the changed `tools/parity_check.py` gives no finding for each of the 8
  folders, and none for `model-sidecars/examples/parity/` (one run on 2026-12-29).
- No code of skellytracker reads `raw_limit` or `parity_format` at `9ec53a8f`: its model gate
  is not written.
