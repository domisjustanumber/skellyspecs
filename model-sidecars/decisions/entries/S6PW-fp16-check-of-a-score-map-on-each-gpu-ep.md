# S6PW — Spec change: the fp16 check of a score map must pass on each GPU EP that the host offers

**Status:** accepted, 2026-12-26 (user: item 1; a session chose items 2 to 4, which are to confirm).

## Decision

- Section: `post.keypoint.score_map`, the heading
  [Fit procedure](../../post/keypoint/score-map.md#fit-procedure), steps 9 and 11.

1. The user answered "Q55, yes." to this question: "Q55: Must an fp16 file's score check pass on
   every GPU path the tracker offers?" Thus the writer does step 9 on each GPU EP that the host
   offers. A size must meet the two limits on each EP: the worst EP result counts. The writer
   records the two values of each EP in row K12 of the intake.
2. To confirm: on one EP, the comparison uses the fp32 artifact and the fp16 artifact on that
   EP.
3. To confirm: when the writer cannot run an EP, the step has no result for that EP. No result
   is not a pass. The intake gives `to run` with the reason for that EP, as the rule for a GPU
   EP that an exporter cannot run
   ([Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement)).
   Known cases: `directml` and `coreml`.
4. To confirm: the recipe name stays `score-map-fit-v1`.

## Reason

- The text of step 9 named no EP. A writer could do the step on one EP, and the result on
  another EP can differ (Evidence).
- Item 2: the limits of
  [ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md) also compare the two
  files on the same EP.
- Item 4: `fit.recipe` names the procedure that makes the numbers of a map. Steps 1 to 8 make
  them, and they do not change. Step 9 only decides if a map is published, so a map that passes
  has the same numbers as before.
  [ADR-741C](741C-score-map-fit-generic-set.md) kept the name for the same reason. The version
  of the format tells the two texts apart: a program release wrote `2.0.0-alpha.1`, and this
  change is in `2.0.0-alpha.2`, which no program release wrote
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md),
  items 3 and 4).

## Consequences

- A `simcc` size needs a map. Thus the writer does not publish a size with an fp16 file that
  fails on one EP.
- A sidecar does not tell on which EPs the check ran. Only the intake tells it.
- A `to run` result of an EP does not stop the hand-over.

## Evidence

- An OpenMMLab-Exporter session reported the 99th percentile of three RTMPose fp16 sizes on
  `cuda`: 0.0287, 0.0414 and 0.0203, each above the limit 0.02. The same three sizes passed on
  `trt-rtx`. This session did not read that repository, and git does not track the scripts
  here (secondary).

## Alternatives rejected

- A new recipe name `score-map-fit-v2`: no number of a map changes (Reason).
- A key of `fit` that lists the EPs of the check: it changes the format, and no reader of a
  sidecar uses it now.
- A second pair for an EP or for a precision: the fit procedure has one pair for a size.

## Open work

- The user confirms items 2 to 4
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
- No record shows that the fp16 files of the example `rtmw-wholebody133` passed step 9 on each
  GPU EP. Its exporter runs the step again.
