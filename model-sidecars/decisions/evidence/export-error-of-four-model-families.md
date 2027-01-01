# The export error of four model families

These facts are evidence for [ADR-NHS9](../entries/NHS9-an-upper-limit-for-the-export-error.md) and
[ADR-Z8BV](../entries/Z8BV-who-accepts-a-known-difference-and-what-the-gate-does-with-it.md).
The measurement is of 2027-01-01, on the CPU EP. Positions are in model-input pixels.

## The file against the original

fp32: the largest value of all files of the row. The limits are 0.05 px and 0.001.

| Files | Largest position | Largest score |
|---|---|---|
| YOLO26 detect and pose, 10 files (secondary: the intakes) | 0.0013 px | 0.00009 |
| YOLOX, 6 files (secondary: the intake) | 0.0006 px | 0.0000005 |
| RF-DETR nano, small, medium, large | 0.0010, 0.0003, 0.0211, 0.0001 px | 0.000035, 0.000007, 0.00038, 0.000003 |
| LibreYOLO26 detect and pose, 10 files, with the accepted scale | 0.004 px | 0.00002 |

fp16: the 95 % points over the 13 dataset images. The limits are 1.0 px and 0.01.

| Files | Box | Keypoint | Row score | Keypoint score | Detections of one side only |
|---|---|---|---|---|---|
| YOLO26 detect, 5 files | 0.24 to 0.31 px | | 0.0025 to 0.0057 | | 1 of 90 in m, 1 of 96 in l |
| YOLO26 pose, 5 files | 0.20 to 0.36 px | 0.22 to 0.24 px | 0.0008 to 0.0045 | 0.0009 or less | 1 of 28 in x |
| YOLOX, 6 files | 0.21 to 0.54 px | | 0.0002 or less | | 0 |
| RF-DETR nano | 0.22 px | | 0.0032 | | 0 of 58 |
| RF-DETR small | 0.32 px | | **0.0153** | | 0 of 66 |
| RF-DETR medium | 0.27 px | | 0.0071 | | 0 of 69 |
| RF-DETR large | 0.46 px | | 0.0084 | | 1 of 72 |
| LibreYOLO26 detect n | 0.922 px | | 0.0090 | | 2 of 90 |
| LibreYOLO26 detect s, m, l, xl | 0.11 to 0.20 px | | 0.0030 to 0.0098 | | 1 of 97 in l |
| LibreYOLO26 pose, 5 files | 0.08 to 0.50 px | 0.06 to 0.24 px | 0.0009 to 0.0028 | 0.0010 to 0.0024 | 0 |

- For YOLO26 and YOLOX, the fp32 file stands for the original, and a pair needs an IoU above 0.5.
  The positions are those of the model output, before the unprojection and the clamp.
- For RF-DETR and LibreYOLO26, the positions are the final values, after the unprojection and the
  clamp, changed to model-input pixels. `final_limit` has the same definition.
- No file is a clear difference, with the accepted steps in the file, over the dataset images and also
  over all images. The largest share is 1 of 28 detections (YOLO26 pose x fp16), and 1 of 46 over all
  images.
- One box of YOLOX s differs by 2.4 px. One box of YOLOX m differs by 2.8 px, in a made image.

## The drift of RF-DETR small and the thread count

The drift is rfdetr in its own float16 mode against rfdetr in float32. Each value is the 95 % point.

| Threads | Drift, score | Drift, box | The fp16 file, score | The limit, two times the drift |
|---|---|---|---|---|
| 1 | 0.0224 | 1.79 px | 0.0246 | 0.0448 |
| 3 | 0.0159 | 0.38 px | 0.0153 | 0.0318 |
| 10 | 0.0159 | 0.38 px | 0.0153 | 0.0318 |
| 14 | 0.0266 | 0.50 px | 0.0153 | 0.0532 |

The box of the file is 0.34 px or less. It passes by the fixed limit, so its drift is not used.

## skellytracker against `final_limit`

The reference has the accepted steps: the input tensor for RF-DETR, and the scale for LibreYOLO26.
RF-DETR has 8 files, and 8 pass. LibreYOLO26 has 20 files, and 18 pass. Two files fail in one row
score:

| File | Measured | Limit | Limit with the class score itself |
|---|---|---|---|
| LibreYOLO26 pose n fp32 | 0.0000025630 | 0.0000025332 | 0.0000025630 |
| LibreYOLO26 pose xl fp16 | 0.0012480021 | 0.0012479723 | 0.0012480021 |

- Without the accepted step, a position of LibreYOLO26 in fp32 differs by up to 0.499 px. The step
  changes 4 of the 19 images.
- The input tensors of RF-DETR differ from those of rfdetr by 0.0091 (nano), 0.00004 (small), 0.0133
  (medium) and 0.0104 (large) at most. This is the difference of the two normalized tensors, times
  `255 * std`. The result of rfdetr in float32 on the two tensors then differs by 0.00098 px and
  0.000045 (nano), 0.00057 px and 0.000040 (small), 0.01765 px and 0.00037 (medium), and 0.03711 px
  and 0.00016 (large) at most. The number of detections is equal.
- The sigmoid of numpy differs from that of torch by up to 0.00000012. In the 8 files of RF-DETR,
  the row with the largest error has no such difference. Another image can have it. The script
  `strict_sigmoid.py` gives this number.

## The run

- One run with 3 threads for each model, with 4 models at the same time. RF-DETR small also ran with
  1, 10 and 14 threads. A second run of skellytracker with 10 threads gave the same bits.
- RF-DETR: 14 images. LibreYOLO26: 19 images. The batch is 3.
- rfdetr 1.13.2 with torch 2.14.1. libreyolo 1.10.0 with torch 2.15.0+cpu. ONNX Runtime 1.30.0
  (Windows ML build), numpy 2.5.5, Python 3.13.18, a Core i7-14700K.
- Commits. Roboflow-Exporter `406ccac4d424a1588cce48d3b50f1535f989f0fd` with skellytracker
  `3ea8e4f575a64abd9d4c769ff0b3d662fc8e0a7d`. LibreYOLO-Exporter
  `6af0ebafe8954d7b550ceff09a7a9a723321848f` with skellytracker
  `92e6a912b92791816b3ad8866fca8845c273f91f`. The manifests of the stored
  arrays give Ultralytics-Exporter `8bc2524aee3abbcca311ebd91c45db0182b5ef85` for YOLO26, and
  OpenMMLab-Exporter `8e5ad17a0fb7d08522ccf041682b7b01d2dd06f3` for YOLOX.
- Not measured: a GPU, the drift of LibreYOLO26 other than the size n, and a damaged file.

The scripts are in [`scripts/nhs9_export_error/`](../scripts/nhs9_export_error/values.py). They
write beside themselves: copy the folder to a place outside git first. `ROBOFLOW_EXPORTER` and
`LIBREYOLO_EXPORTER` name the clones, and `THREADS` gives the thread count. `OUT` is the folder
`full` beside the scripts for the first table, and `strict` for the last one.

| Step | Environment | Command |
|---|---|---|
| RF-DETR, the original | `export_env` of the clone | `python -m roboflow_exporter.parity.reference rfdetr SIZE --images COCO --list parity-images.yaml --weights WEIGHTS --out OUT` |
| RF-DETR, the files and the drift | `.venv`, then `export_env` | `rf_files.py SIZE OUT`, then `rf_drift.py SIZE OUT` |
| LibreYOLO26, the original and the files | `export-env`, then `.venv` | `libre_reference.py FAMILY SIZE OUT [half]`, then `libre_files.py FAMILY SIZE OUT [drift]` |
| The 95 % points | numpy | `rank_measured.py OUT`, and `rank_payloads.py [all]` for YOLO26 and YOLOX |
| skellytracker, RF-DETR | `.venv`, `export_env`, `.venv` | `strict_rf_onnx.py SIZE OUT author`, `strict_rf_upstream.py SIZE OUT`, `strict_rf_onnx.py SIZE OUT reviewer` |
| skellytracker, LibreYOLO26 | `.venv`, `export-env`, `.venv` | `strict_ly_onnx.py FAMILY SIZE OUT author`, `strict_ly_upstream.py FAMILY SIZE OUT`, `strict_ly_onnx.py FAMILY SIZE OUT reviewer` |
| The last table | numpy | `strict_check.py strict strict group [exact]` |
| The sigmoid | `export_env` of RF-DETR | `strict_sigmoid.py` |
| The accepted steps and the clear difference | numpy | `clear_difference.py` |

After the run, a session replaced the private paths of the scripts with these variables. It ran
`values.py`, `rank_measured.py`, `rank_payloads.py`, `strict_check.py` and `strict_sigmoid.py` again on
the stored arrays, with the same results. It then left the made images out of the two `rank_` scripts
and added `clear_difference.py`. It did not run the other scripts again.
