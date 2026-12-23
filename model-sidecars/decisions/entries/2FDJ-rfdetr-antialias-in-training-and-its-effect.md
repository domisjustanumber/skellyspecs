# 2FDJ — RF-DETR: training very probably used an antialiased resize; the effect on AP is small

**Status:** evidence, 2026-12-23 (user: record the measurement and change no rule).

## Decision

1. The spec gets no antialiased resize. The RF-DETR sidecars keep `method: stretch`,
   `interpolation: linear` and `compute_dtype: float32`. `predict()` of rfdetr 1.13.2 also uses no
   antialias by default
   ([`detr.py:3334`](https://github.com/roboflow/rf-detr/blob/0a3c21b362e0655b3b89d5bce66e74a264a317f5/src/rfdetr/detr.py#L3334)).
2. Examine this again when a model needs it: a fine-tuned checkpoint, photos much larger than
   1080p, or a need for the last 0.4 AP of the nano size.

## Reason

- The gain of an antialiased resize is at most 0.37 AP on COCO, and it becomes smaller with the
  model size.
- On 1080p video frames, there is no measurable change in the persons that the model finds.

## Evidence

### The resize of the training

This is an inference. The training code that Roboflow used is not public, and no checkpoint names its resize.

- The server of Roboflow gives 2025-07-22 as the file date of the nano, small and medium checkpoints, and
  2026-01-22 as the date of the large checkpoint (`Last-Modified`, read on 2026-12-23).
- The training code got Albumentations, which resizes with no antialias, on 2026-02-18
  ([`f4a4e05`](https://github.com/roboflow/rf-detr/commit/f4a4e05ba8412d4204d0488b0e8f5cc298b0dee3)). Each file is older.
- The public code before that date resizes a PIL image with `F.resize`, which always antialiases
  ([1.2.0, `transforms.py:234`](https://github.com/roboflow/rf-detr/blob/bec32f711b25f865379d698ec7ab47f2db56376b/rfdetr/datasets/transforms.py#L234);
  [1.4.0, `transforms.py:238`](https://github.com/roboflow/rf-detr/blob/48062d9374294fd58f7a2ad9ee8e183c182f4953/rfdetr/datasets/transforms.py#L238)).
- The args in the nano, small and medium checkpoints hold keys that the public code does not have, for example
  `finetune_from_nas`. So another version of the code made them. The large checkpoint holds no args.
- With antialias, the measured AP of nano and small agrees with the published AP. With no antialias,
  it is lower.
- Against this: a contributor of rf-detr says that the training of the published checkpoints used
  Albumentations
  ([rf-detr issue 1203](https://github.com/roboflow/rf-detr/issues/1203#issuecomment-4961267376)). The dates above contradict this.

### COCO

COCO val2017, 5000 images, AP at IoU 0.50 to 0.95. "Off" is the resize of the spec. "On" is the triangle
filter of PIL and of torchvision `antialias=True`. The range is a paired bootstrap over the images (200
resamples, 95 %). The published values are from the README of rfdetr 1.13.2 [@rfdetrReadme].

| Size | Side | Off | On | Change | 95 % range | Published | Person AP, off to on |
|---|---|---|---|---|---|---|---|
| nano | 384 | 48.03 | 48.41 | +0.37 | 0.23 to 0.50 | 48.4 | 55.57 to 55.83 |
| small | 512 | 52.80 | 52.98 | +0.18 | 0.07 to 0.33 | 53.0 | 61.21 to 61.32 |
| medium | 576 | 54.64 | 54.75 | +0.11 | 0.04 to 0.23 | 54.7 | 62.93 to 62.99 |
| large | 704 | 56.57 | 56.58 | +0.01 | -0.02 to 0.05 | 56.5 | 65.15 to 65.16 |

- The large size is not a test of the filter. At 704 pixels, each COCO image becomes larger, so the filter then
  changes only the rounding.
- `interpolation: area` gives nano 48.24. This is about half of the gain.

### 1080p frames

- 3DPW: 1753 frames, 29 sequences, 2293 labelled persons. The recall at score 0.5 changed by -0.09 (nano), 0.00 (small),
  -0.13 (medium) and -0.13 (large) points. Each 95 % range contains 0 (2000 resamples over the sequences).
- The FreeMoCap sample: 3 videos of 222 frames. For each size, each video has the same number of frames with a person
  at score 0.5 or more, off and on.

### Method

- Scripts, in [`2fdj_rfdetr_antialias/`](../scripts/2fdj_rfdetr_antialias/): `infer.py` and `score.py` (COCO),
  `hires.py` with `look.py` (1080p), `check_resize.py` (the filters) and `ckpt_meta.py` (the args). The
  docstring of each script gives its command.
- Models: `rfdetr-<size>_b6_fp32.onnx` of Roboflow-Exporter. The hashes start with `10a06d6b` (nano), `98e451c2` (small),
  `678631de` (medium) and `35c71140` (large).
- Tools: ONNX Runtime 1.30.0 with the `trt-rtx` provider on a GeForce RTX 3070, OpenCV 5.1.0 and
  faster-coco-eval 1.8.0. One run for each size and filter.
- `check_resize.py`, on 10 images at the sides 384 and 704: the two filters differ from torchvision 0.29.1 by at most 0.011 on
  the scale 0 to 255.
- The runs used an earlier form of the scripts, with fixed output folders. The tracked `score.py` gives the same
  numbers from the stored detections of nano, and it made the range of large. The tracked `infer.py` ran on 60 images on the CPU: the boxes agree with the
  stored ones, with a median difference of 0.01 pixels. The tracked `hires.py` did not run after its paths changed.
- Not tested: photos larger than 1080p, fine-tuned checkpoints and fp16 files.
