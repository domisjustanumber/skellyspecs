# NHS9 — Workflow change: an upper limit for the export error of a model file

**Status:** absorbed into [`parity.md#the-comparison-with-the-original`](../../model-addition-workflow/parity.md#the-comparison-with-the-original), [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), 2027-01-01 (absorb at landing; PR: pending). It was accepted on 2027-01-01 (user: the answers of [Reason](#reason); PR: pending). The user confirmed item 1, 0.05 px, 1 px, the 95 % point, the use of the drift for fp16, and that the fixed limit comes first and the drift only above it. A session wrote the rest. To confirm: 0.001, 0.01, the factor 2, the one thread of the drift run, the images of item 3, and items 4 and 5.

## Decision

The headings of the status hold the text.

1. The export error of a file gets an upper limit. This is a second check.
   [ADR-MJ9R](MJ9R-final-limit-in-the-final-quantity.md) does not change: `final_limit` is the
   measured export error, with no margin, and the package must agree with it.
2. fp32: each value of `final_limit` is within 0.05 px and 0.001.
3. fp16: the fp32 file passes, and the 95 % point of each kind of value is within 1.0 px and 0.01.
   A kind that is above its limit must be within two times the drift of the upstream model in
   float16. Each other kind keeps its limit. Only the dataset images count, because the author
   chooses the made images.
4. The limits of [ADR-V59Y](V59Y-limits-of-the-comparison-of-fp16-with-fp32-on-a-gpu-ep.md), against
   the upstream model in float32, are the line for a clear difference. They apply over the dataset
   images and also over all images: an accepted step can change the made images only.
5. The author and the reviewer use the same thread count.

## Reason

- The user, 2027-01-01: "Okay, so point 2, I agree, the half precision, like judge a model how much
  it drifts rather than a fixed value."
- The question: "Are you happy for half precision to start with the fixed limit, and only measure
  drift when a model goes over it?" The answer: "Q171 yes".
- The user, on the purpose: "to make sure that the exported model is not wildly different from the
  original model, and people are aware of any deviations that happen."
- The user, on an earlier text that made `final_limit` a record: "I want to make sure we're not
  allowing a significantly looser skellytracker function just to avoid updating the spec." Then the
  question: "Are you happy to keep your December 8 rule for SkellyTracker exactly as it is, and add
  the new check for the converted file?" The text directly before the answer said: "An FP32 file
  must be within 0.05 of a pixel of the original. FP16 is less precise, so 95% of its points must be
  within 1 pixel. If they aren't, we use what you agreed earlier: compare with how much the original
  model itself drifts in FP16." The answer: "Yes, two checks".
- With ADR-MJ9R alone, damage in the ONNX file sets its own limit, and the file passes.
- fp16 uses the 95 % point. In a good file, single values move far: the NMS has two candidates with
  almost the same score, and takes the other one.
- The drift is a numeric floor of the upstream, which step 1 of Parity permits as a gate.

## Consequences

- A session chose 0.001, 0.01 and the factor 2 after it saw the results of YOLO26 and YOLOX. The
  files of RF-DETR and LibreYOLO26 were measured after that. Their largest values were known before.
  The results show that the numbers do not stop these good files. They do not show that the numbers
  stop a bad file.
- One file uses the factor 2, and no damaged file was judged with it. Nothing shows that 2 is small
  enough.
- With fewer than 20 detections in the dataset images, one detection of one side only fails the
  file. YOLOX nano has 14, and it has no such detection.
- If a good new model fails, measure first. Then change the number for all models.
- This comparison does not find an overflow on few inputs. Each fp16 file still needs the overflow
  test ([ADR-D5SZ](D5SZ-overflow-test-of-an-fp16-file-before-the-hand-over.md)).
- `parity_format` stays 2. Each manifest and each array file stays valid.

## Evidence

[The measurement](../evidence/export-error-of-four-model-families.md), 2027-01-01, CPU EP:

- The file against the original. fp32: 0.021 px and 0.00038 or less. fp16: 29 of 30 files pass by
  the fixed limits, with 95 % points of 0.922 px and 0.0098 or less. RF-DETR small passes by the
  drift of its score: 0.0153, with a limit of 0.0318 to 0.0532.
- skellytracker against `final_limit`, RF-DETR and LibreYOLO26, with the accepted steps: 26 of 28
  files pass. Two files fail by 0.00000003 in one row score. The cause is the reference script: it
  calculates the class score back from two float32 powers. With the class score itself, the two
  files pass. Thus [Array files](../../model-addition-workflow/parity.md#array-files) says to take each
  value directly.

## Alternatives rejected

- `final_limit` as a record, and the limits of items 2 and 3 for the package too: a fault of the
  package of up to 0.05 px then passes.
- A limit for the largest value of an fp16 file: one other choice of the NMS fails a good file
  (YOLOX s and m).
