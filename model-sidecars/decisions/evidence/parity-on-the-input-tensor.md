# Measurements for a parity reference on the input tensor

These numbers are evidence for
[ADR-V2EK](../entries/V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md).

- Source: secondary. A Qualcomm-Exporter session reported them on 2026-12-25 (its entries A3EY,
  YM4T and B7XA, not pushed). The skellyspecs session did not read that repository, and git does
  not track the scripts here.
- The package side was the ONNX file with the reference modules of this repository at 7b89d2e,
  and a port of the gate text by that session. skellytracker did not run.
- The unit px is a pixel of the 256 px model input. The models are the palm detector and the
  hand model of that exporter. Each number comes from one machine with Windows and x86-64.
- Not tested: a processor with AVX-512, an AMD processor, an ARM processor, and the CPU dispatch
  of OpenCV itself.

## The final values

- The detector with the weighted merge, on the 13 parity images: 24 = 24 rows, each value within
  `final_limit` plus the rounding allowance. The limits with fp32 are: box 1.5e-05 px, keypoint
  2.8e-05 px, score 1.2e-06. With fp16, they are: box 0.11 px, keypoint 0.072 px, score 0.0016.
  With float32 rows, the merge function differs by up to 4.2e-05 px, which is above the
  allowance of 3.05e-05 px (reported, no tracked script).
- On 613 images: 955 = 955 rows, and no changed cluster with fp32. On the 13 parity images, no
  cluster changes with fp32 or fp16, on the CPU, CUDA or TensorRT RTX. With fp16 on 613 images
  on the CPU, 20 of 952 pairs have a changed cluster, with a move of up to 3.2 px.
- The top-down model: 27 items on 8 images, 23 present. The largest difference of a point is
  2.6e-04 px. A float32 position has a rounding error of 1.3e-04 px, and a float32 call of the
  upstream map-back 2.1e-04 px.
- The depth limit of the fp32 file is 0.000141144. With 0.00014 in the manifest, the depth
  check fails (reported, no tracked script).

## The first row of a cluster

On 613 images with fp32, the candidate with the largest IoU with the merged row is not the
first row for 365 of 955 rows. The candidate with the nearest score, of those with an IoU above
`nms.iou_threshold`, is the first row for 955 of 955. With stored fp32 rows and fp16
candidates, it is wrong for 14 of 953. No item of the parity files uses this excuse.

## Items with an equal input tensor

| OpenCV | Detector, 13 images | Top-down model, 27 items |
|---|---|---|
| 5.1.0, one thread | 13 | 27 |
| 5.1.0, 28 threads | 13 | 25 |
| 5.1.0, IPP branch AVX2 / SSE4.2 | 13 / 13 | 27 / 26 |
| 5.1.0, IPP off | 13 | 0 |
| 4.13.0 | 13 | 0 |

- With one thread and one wheel (`opencv-contrib-python 5.1.0.95`): 27 of 27 in each of 5
  processes with 10 calls each. With 28 threads, the same two items differ in each of 50 calls,
  in one value of each of the two items, by one grey level.
- When the gate compares the 27 items of OpenCV 4.13.0, each of the 27 fails, with a move of up
  to 1.3 px. Before check 1 compared the crop score of an instance that is not present, 23
  failed. Thus a wider limit is no answer.
- The largest move of a point of the top-down model for one grey level in 1 % of the input
  values is at least 1.3 px: one set of random pixels gave 0.89 px, and a second set gave 1.3
  px. One grey level in 0.01 % of the values of the detector input moves a row by up to 0.02
  px, and each fp32 image with a row then fails.

## The channel order and normalization check

| Model | Inputs | Result | The nearest wrong step | Wrong colour order |
|---|---|---|---|---|
| Detector | A crop of a listed image that needs no resize, after the map `(x + 1) / 2` | 7.6e-06 grey levels on 13 of 13 | Mean and std 128: 0.98 | Up to 250 |
| Top-down model | The crop function of the library with the matrix of the sidecar path, on the pixels that touch no border | 0 on 27 of 27 | Divided by 256: 0.68 | 28 or more |

The limit of 0.01 grey levels is between these values. No run had this limit as a gate before
it. On the full image, the two resizes of the detector differ by up to 7.7 grey levels on
average: such an input cannot show a wrong step. One image of the set is grey.
