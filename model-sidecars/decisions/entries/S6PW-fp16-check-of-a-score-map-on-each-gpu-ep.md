# S6PW — Spec change: the fp16 check of a score map must pass on each deciding GPU EP of the host

**Status:** absorbed into [`score-map.md#fit-procedure`](../../post/keypoint/score-map.md#fit-procedure), [`validation-and-publishing.md#opset-and-gpu-placement`](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement), [`model-intake.md#batch-conversion-check`](../../templates/model-intake.md#batch-conversion-check), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: item 1; a session chose items 2 to 5; item 5 narrows item 1). On 2026-12-26 the user accepted items 2 to 5 (user: "Otherwise yes to R1-6", to the question "R1 - How we check that an fp16 file is good enough. You set the limits. The sessions chose how the comparison is counted, and two further rules: an fp16 file fails if it gives unusable numbers for any input that works in fp32, and only results on CUDA, TensorRT and Core ML can fail a file. DirectML results are only recorded, because they depend too much on the graphics card. Do you accept that?"; the question lists items 2 to 5 of this entry; PR: pending). [open-work.md](../open-work.md) holds the open fact.

## Decision

- Section: `post.keypoint.score_map`, the heading
  [Fit procedure](../../post/keypoint/score-map.md#fit-procedure), steps 9 and 11.

1. The user answered "Q55, yes." to this question: "Q55: Must an fp16 file's score check pass on
   every GPU path the tracker offers?" Thus the writer does step 9 on the GPU EPs of the host. A
   size must meet the two limits on each of them: the worst result counts. The writer records the
   two values of each EP in row K12 of the intake. Item 5 tells which GPU EPs count.
2. To confirm: on one EP, the comparison uses the fp32 artifact and the fp16 artifact on that
   EP.
3. To confirm: when the writer cannot run a deciding EP, the step has no result for that EP. No
   result is not a pass. The intake gives `to run` with the reason for that EP, as the rule for a
   GPU EP that an exporter cannot run
   ([Opset and GPU placement](../../model-addition-workflow/validation-and-publishing.md#opset-and-gpu-placement)).
   Known case: `coreml`, when the writer has no Mac.
4. To confirm: the recipe name stays `score-map-fit-v1`.
5. To confirm: the host names some of its GPU EPs as deciding EPs. Only a result on a deciding EP
   can stop a map. A result on another GPU EP is a record. The writer gives it with the EP, the
   model of the GPU, the version of its driver, and the versions of ONNX Runtime and of the EP.
   It is valid for that GPU only, and it stops no map. For skellytracker, the deciding EPs are
   `cuda`, `trt-rtx` and `coreml`, and a result on `directml` is a record: the
   [model intake](../../templates/model-intake.md#batch-conversion-check) holds this list. The
   user did not answer the question of this item. The user said on 2026-12-26, before the
   question: "just saying DirectML is good or bad isn't going to really work, because it depends
   on what hardware is underneath DirectML." and "DirectML testing is only going to be for some
   very specific scenarios." The text of step 9 follows this item. If the user refuses it, the
   text returns to each GPU EP that the host offers.

## Reason

- The text of step 9 named no EP. A writer could do the step on one EP, and the result on
  another EP can differ (Evidence).
- Item 2: the limits of
  [ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md) also compare the two
  files on the same EP. Step 9 uses only the points that have a score in the two files. Thus it
  does not find an fp16 output that is not finite:
  [ADR-A1C0](A1C0-deciding-eps-and-lost-inputs-of-the-comparison-of-fp16-with-fp32.md) adds a
  check for that.
- Item 4: `fit.recipe` names the procedure that makes the numbers of a map. Steps 1 to 8 make
  them, and they do not change. Step 9 only decides if a map is published, so a map that passes
  has the same numbers as before.
  [ADR-741C](741C-score-map-fit-generic-set.md) kept the name for the same reason. The version
  of the format tells the two texts apart: a program release wrote `2.0.0-alpha.1`, and this
  change is in `2.0.0-alpha.2`, which no program release wrote
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md),
  items 3 and 4).
- Item 5: one EP can run on the GPUs of more than one maker. Its result changes with the GPU and
  the driver, so one result does not tell that the EP passes or fails (Evidence).

## Consequences

- A `simcc` size needs a map. Thus the writer does not publish a size with an fp16 file that
  fails on one deciding EP.
- A size can have a map and be above a limit on a GPU EP that is not a deciding EP. The host
  decides which precision it uses there
  ([ADR-ZDT1](../../../tracker-pipelines/decisions/entries/ZDT1-the-host-chooses-the-precision-of-a-node-with-no-precision.md)).
- A sidecar does not tell on which EPs the check ran. Only the intake tells it.
- A `to run` result of a deciding EP does not stop the hand-over.

## Evidence

This session read OpenMMLab-Exporter ADR-CQ20, ADR-G0WY and ADR-A3GM at the commit
`bc7edf3fcdbe6529b4610165d45c625762593f60` of its branch `dom/more-models`, which is not its
default branch. It did not run their scripts (secondary).

- Three RTMPose fp16 sizes had the 99th percentile 0.0287, 0.0414 and 0.0203 on `cuda`, each
  above the limit 0.02, and passed on `trt-rtx`. With one more node in float32, they have
  0.0078, 0.013 and 0.0095 on `cuda` (ADR-CQ20).
- Each of the 19 sizes of three families passes step 9 on `cuda` and on `trt-rtx`. On `directml`
  with an NVIDIA GeForce RTX 3070 and the driver 610.88, 5 of the 19 sizes are above 0.02
  (0.0203 to 0.0291). `coreml` is to run: no Mac was available (ADR-G0WY).
- On `directml` with an Intel UHD Graphics 770, the fp32 file of one size is also wrong: it
  loses 62 of 102 persons (ADR-A3GM).

## Alternatives rejected

- Each GPU EP that the host offers decides (the first text of item 1): a result on one GPU does
  not hold for another GPU of the same EP (item 5).
- A new recipe name `score-map-fit-v2`: no number of a map changes (Reason).
- A key of `fit` that lists the EPs of the check: it changes the format, and no reader of a
  sidecar uses it now.
- A second pair for an EP or for a precision: the fit procedure has one pair for a size.

## Open work

- The user confirms items 2 to 5
  ([Points that wait for the user](../open-work.md#points-that-wait-for-the-user)).
- No size has a result on `coreml`.
