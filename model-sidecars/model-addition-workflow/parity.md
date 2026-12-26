# Parity

Parity compares the sidecar path with the upstream library on real images. Phase 1 (step 5) and
phase 2 (part 5) use these rules.

The sidecar path is your host implementation of each section (in an exporter, the host
implementation of the exporter). It does the
preprocessing and the decode exactly as the sidecar declares. Write it from the spec text. In phase 2,
the reference implementation of the proposal replaces the missing spec feature.

- If a section has test vectors, your host implementation must first pass each numeric case of each
  mode that the model uses. [Payload](hand-over.md#payload) gives the `not used` cases.
- If a reference implementation of the section exists, use it or match it.
- If no reference implementation of the section exists, your plan must include the
  reference-implementation step (see
  [Reference implementations](reference-implementations.md#reference-implementations)).

Do these steps:

1. Set the gate of each compared quantity before the run. Record each gate and its source
   (skellytracker ADR-JAA4).
   - Use your own gate or a numeric floor of the upstream. Your own gate is an accuracy gate, for
     example AP, OKS, or a count of outliers above a fraction of the ROI size. A numeric floor is,
     for example, the float32 noise of the upstream computation. Another example is the change that
     the export error of step 3 causes in the quantity.
   - You can also set a gate from a measurement of the sidecar path before the run. This is a
     measured gate. Record the values of the measurement and the factor. Commit the script of the
     measurement, as step 6 says.
   - A measured gate is a pass gate only when both of these are true:
     - you cannot calculate a floor for the quantity, for example because the upstream gives only
       the output of the full chain. Write the reason;
     - a negative control in the same run fails the gate. A negative control is the run with a wrong
       value of the changed quantity, for example the old value of a changed field.
   - Otherwise a measured gate is a control. A control does not prove parity.
   - Each quantity that the intake or the proposal changes must have a pass gate. If you cannot set
     a pass gate yet, write `to run` for that gate. Give the reason.
   - If you replace a gate after a measurement, record the old gate, the measurement and the reason.
   - A gate that you set after the run is not a gate of that run.
   - If the scope changes after the run, the result of that run stays. A new result needs a new run.
     Set its gates before that run.
2. Use the standard parity image set. [`parity-images.yaml`](parity-images.yaml) lists its images
   and the cases of each image ([ADR-Z6JT](../../decisions/entries/Z6JT-standard-parity-image-set.md)).
   - Run each image of the set. Use no other dataset image.
   - For a top-down `keypoint_detector` model, a person of an image is each annotation of the file
     `annotations` of the list with the category `person`, `iscrowd` 0 and a box with a width and
     a height above 1, in the order of the annotation ID.
   - Each branch of each section that the sidecar uses must run on at least one image. Calculate
     the branches from the formulas of the spec. For a resize, the branches are source sizes where
     the scaled size has a fractional part below 0.5, above 0.5 and equal to 0.5, a size with an
     odd pad gap, a portrait image, a landscape image, a downscale and an upscale. For a detector,
     they include an image with no detection and an image with several detections.
   - When no image of the set reaches a branch, make an image from images of the set, with an
     operation of [Manifest](#manifest). Record the reason for each made image.
   - When also no made image reaches the branch, stop. Tell the user the branch. A new image of
     the set needs a decision entry of `skellyspecs`.
   A branch that no real image can reach, for example a score `<= 0`, a tie or a NaN of a decode,
   needs no image. Name the branch and its coverage: the vector cases of the section that your host
   passes, or a committed check that runs crafted inputs through the upstream code and compares your
   host bit for bit
   ([ADR-R6J9](../decisions/entries/R6J9-test-time-steps-and-unreachable-branches.md)).
3. Measure the export error. Give the tensor of the upstream preprocessing to the ONNX file. Compare
   its outputs with the outputs of the upstream model on the same tensor.
4. Compare the preprocessed input. Compare the tensor of the sidecar path with the tensor of the
   upstream preprocessing. Give the maximum absolute difference for each image. Expect 0. If it is
   not 0, find the cause and write it. If the cause is a property of the model or of the upstream
   code, the row of that property is not `exact`. If the cause is outside both (for example two
   different OpenCV versions), remove it, or give its maximum and its cause.
5. Compare each final output of each role of the sidecar. The section of the role defines its final
   outputs (skellytracker ADR-JAA4).
   - the row count of each image;
   - for the `object_detector` role: the boxes, the scores and the classes, with box AP or per-row
     box differences;
   - for the `keypoint_detector` role: the keypoints and the keypoint scores, with OKS or per-point
     differences;
   - for another role: each final output that the section of the role defines.

   Compare an output with coordinates in source-image coordinates, after the unprojection. Compare
   an output without coordinates as the model gives it, for example the score and the label of each
   class. The upstream can give no value for a final output, for example the ROI of a `roi_refiner`.
   Then compare the first later output that the upstream gives. Write which output you compared.

   A model with both roles needs both comparisons. A keypoint metric does not check the boxes.
   Compare each result with the change that the export error of step 3 causes in the same
   quantity. Use the unit of that quantity, for example pixels for a keypoint. The error above that
   change comes from the sidecar path.
6. Commit the parity script in your repo, so that a commit can be cited. A script that is
   only in the local `plans/` folder or only in a bundle is not evidence. Use the folder of your repo for evidence
   scripts.
7. If you cannot run the check, or if you cannot commit the script, write `to run` as the result.
   Give the reason. Describe the script and its gates. You can write the numbers of a run without a
   commit, but they are not evidence.
8. Unless the fields give `batch_forced` or `no_static_reason`, the
   [batch-conversion check](batch-conversion-check.md#batch-conversion-check) of phase 1 (step 1b) is the
   parity check of the generated batch artifacts
   (skellytracker ADR-JAA4). Its tolerance is in the authoring guidance of
   [`common.batch_conversion`](../common/batch-conversion.md#authoring-guidance). Do not make the
   tolerance larger.

If the upstream has no Python API (for example, it runs only in C++), take the reference output from
the upstream runtime itself, for example from a build of the upstream that writes its tensors. Do not
use your own copy of the upstream algorithm as the reference. If you cannot run the upstream, the
result is `to run`.

## A reference on the input tensor

A reference on the input tensor gets the input tensor of the sidecar path in place of the image
([ADR-V2EK](../decisions/entries/V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md)). Use it for a model only when these two conditions are true:

- The preprocessing of the sidecar differs from the preprocessing of the upstream, and the user
  accepted each difference. The intake and the manifest name each accepted difference: each one
  is an [accepted near-miss](phase-1-intake.md#accepted-near-misses) of the intake against the
  parity reference. The manifest lists only the differences from the parity reference. A
  difference from another chain is only in the intake.
- The user accepted this reference for the model. The intake row cites that decision.

Under this heading, the upstream is the library that `upstream` of the manifest names: the
parity reference. The
manifest has `upstream_functions`, `input_environment` and `input_check` ([Manifest](#manifest)).
For that model, the rules below replace three rules above: the tensor of step 3, the comparison
of step 4, and the paragraph on an upstream with no Python API. The upstream values of step 5
come from the upstream functions.

- The upstream model and each upstream function after it get the input tensor of the item: the
  tensor of `inputs`. They do not get the image. In step 3, the ONNX file gets the same tensor.
- An upstream function is code of the upstream, or code of a repository that the upstream loads
  at a fixed commit. The final arrays of one file can come from different upstream functions.
- Code of the exporter is not a reference. A port of an algorithm by the exporter is permitted
  only for a measurement against another chain. Such a measurement is not a part of the result
  of a gate.
- Each step of the parity script before, between and after the upstream functions is code of the
  exporter. The intake lists each step. Only these steps are permitted:
  - the selection of the values that a function takes;
  - a change of the type of a value;
  - the scale of a position to model-input pixels, with the factor of its coordinate space;
  - the map of a position to source pixels;
  - the pairing of the results of two functions that get the same rows: result `i` of the one
    with result `i` of the other. The script stops when the two counts differ;
  - a constant class index, for a model with one class.
- When an upstream function after the model computes in the type of its input, give it float64
  values. The model gets the tensor in its `input.dtype`.
- When an upstream function gives a position in model-input coordinates, the parity script maps
  the position to source pixels with the Inverse of the resize method of the sidecar, in
  float64. The final check then does not check that Inverse or the scale before it: the vector
  cases of the resize method check them.
- Step 4 has two parts: a measurement, and a pass gate.
  - The measurement: give the difference of the tensor of the sidecar path from the tensor of
    the upstream preprocessing, for each image, and its cause. Each cause must be an accepted
    difference. The measurement has no limit, and its result is not `to run`.
  - The pass gate is the channel order and normalization check. It compares the tensor of the
    sidecar path with the tensor of the upstream preprocessing on inputs where no accepted
    difference changes a value. Examples: for an accepted difference of the resize, an image
    that needs no resize; for an accepted difference of the border, the pixels of a crop that
    touch no border. For an accepted difference that is an exact map of each value, for example
    another input range, first apply the inverse of the map to the tensor of the sidecar path.
    The intake gives the inputs and each such map.
  - Give the largest absolute difference in grey levels: the difference of two values of the
    range 0 to 255 of the image. The limit is 0.01 grey levels.
  - One or more inputs of the check must have colour: a grey image does not show a wrong colour
    order. The negative control is the sidecar path with the wrong colour order (step 1).
  - The two sides run in one process, with one build of the image library. This environment can
    differ from `input_environment`.
  - The check reads the normalization and each other value of the sidecar path from the
    sidecar, not from a copy in the script.
  - The check proves the colour order, the normalization and the layout of the tensor, and the
    pad of an input that has one. It compares values, so it does not prove the type of the
    tensor: the SHA-256 of `inputs` covers the type. It does not prove a step that an accepted difference
    changes, for example the filter of the resize or the matrix of a crop: the vector cases of
    the section prove the code of that step.
  - The check needs the upstream library, so the exporter runs it. The intake and `input_check`
    of the manifest record it. The reviewer reads the record.
- The difference of the sidecar path from another full chain, for example the upstream with its
  own preprocessing, is a measurement in the intake. It is not a part of the result of a gate.
- The final check does not check the preprocessing, because the two sides get the same tensor.
  The vector cases of the sections of the preprocessing prove its code, on each machine. The
  SHA-256 of `inputs` proves that the package made the tensor of the parity run. Thus the gate
  gives a `pass` only when each input tensor of the package has that SHA-256
  ([The gate on the reference files](#the-gate-on-the-reference-files), step 3).
- An image library can give another pixel with another version, another accelerated branch or
  another count of threads. Thus the reviewer can check this form of parity only in the
  environment that `input_environment` records, with the ONNX Runtime version of
  `onnx_runtime`. The parity script and the reviewer set one thread before the preprocessing.
  They select the recorded branch before the import of the image library: a later setting has
  no effect and gives no error. For OpenCV, these are `cv2.setNumThreads(1)` and the
  environment variable `OPENCV_IPP`. The value of the variable is the short name of the
  branch, for example `avx2`. It is not the recorded text.

## Reference files

A `model` bundle can hold the folder `parity/`: the output of the parity run, as data. The model
gate of skellytracker compares the package with these files
(skellytracker ADR-T41E).

- `parity/parity.yaml` is the manifest.
- `parity/<size>.<precision>.npz` is the array file of one published size and precision, for
  example `m.fp32.npz`. Write it with `numpy.savez_compressed`. It must be 512 KiB or smaller
  ([ADR-5NVK](../decisions/entries/5NVK-parity-array-file-limit-512-kib.md)). It
  holds only numeric arrays. A reader loads it with `allow_pickle=False`.
- The folder holds no other file. Do not put an image or an ONNX file in it.
- `pack --dry-run` of `tools/intake_bundle.py` checks the manifest keys and each array file.
- Use the images of your parity run. Do not make a second image list.

### Manifest

```yaml
parity_format: 2
exporter: <exporter repo>
commit: <40 hex>                  # the commit of the script
script: <path of the parity script in the exporter repo>
upstream: {library: <name>, version: <version>}
upstream_functions:               # only with a reference on the input tensor
  <final array>: <the upstream function, its repository and its commit or version>
input_environment:                # only with, and required with, upstream_functions
  package: <the package of the image library, with its full version>
  accelerated_branch: <the text of the library for its accelerated branch, or none>
  threads: 1
  system: <the system and the architecture>
input_check:                      # only with, and required with, upstream_functions
  accepted_differences: [<each accepted difference of the preprocessing from the upstream>]
  inputs: <the inputs of the check>
  maximum: <the largest difference, in grey levels>
onnx_runtime: <version>           # the ONNX Runtime of the raw values
seed: <integer>
images:
  - key: <image key>              # a dataset image
    source: coco-val2017
    id: <image ID in the dataset>
    sha256: <64 hex>              # of the bytes of the image file
    stop_gap: true
  - key: <image key>              # a made image
    made: {op: <operation>, from: [<image key or dataset image ID>, ...], <numbers of the operation>}
    pixels_sha256: <64 hex>       # of the bytes of the decoded image: uint8, BGR, (H, W, 3), C order
    stop_gap: true
files:
  - path: <size>.<precision>.npz
    sha256: <64 hex>
    raw_limit: {<output name>: <number>}
    final_limit: {box: <number>, score: <number>}    # `object_detector`
    inputs: {<item key>: <64 hex>}
```

- `parity_format` is the number of the format of the reference files. It increases by one when
  the keys or the arrays of the reference files change, or change their meaning, after a program
  release read the old number
  ([ADR-18SZ](../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md);
  [ADR-5F2Q](../../decisions/entries/5F2Q-the-format-number-of-a-parity-file-is-2.md)).
  A checker refuses each other value. The value 2 holds these changes against 1:
  - the value of `raw_limit` of a `packed_detections` output can be a mapping from the kind of a
    column to its limit
    ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md));
  - the arrays `<image key>__final_row_keypoints` and `<image key>__final_row_keypoint_scores`,
    and the keys `keypoint` and `keypoint_score` of `final_limit` (ADR-5DVQ);
  - only the 100 rows with the highest score for a model with both roles and packed keypoints
    ([ADR-90PV](../decisions/entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md));
  - the optional keys `upstream_functions`, `input_environment` and `input_check`, with final
    values from upstream functions on the input tensor ([ADR-V2EK](../decisions/entries/V2EK-parity-reference-on-the-input-tensor-and-a-top-down-coordinate-model.md));
  - the arrays, the limits and the gate of a top-down model with the `coordinate` decode
    (ADR-V2EK).

  The two last changes do not increase the value: no program release read the value 2
  (ADR-18SZ item 4). A file of the value 2 that has none of them does not change.
- `upstream_functions` is optional. When it is present, the reference is on the input tensor
  ([A reference on the input tensor](#a-reference-on-the-input-tensor)). It has one key for each
  kind of final array of the array files: the part of the array name after `__`, for example
  `final_boxes`. Each value is a string that names the upstream function of these arrays, with
  its repository and its commit or its version. For the class array of a model with one class,
  the value can be `constant: one class`. `upstream` names the library that the parity script
  installs.
- `input_environment` records the environment that gives the input tensors of `inputs`. Each
  image library has these kinds of fact:
  - `package`: the package of the image library of the host preprocessing, with its full
    version. For OpenCV, this is the wheel, for example `opencv-contrib-python 5.1.0.95`:
    `cv2.__version__` gives only `5.1.0`.
  - `accelerated_branch`: the full text that the library gives for its accelerated code, which
    names the branch for the processor. For OpenCV, this is the text of
    `cv2.ipp.getIppVersion()`. It is `none` when the accelerated code is off, and for a library
    or a build with no such code. For OpenCV, the code is off when `cv2.ipp.useIPP()` is false:
    `cv2.ipp.getIppVersion()` gives the same text then.
  - `threads`: the count of threads of the image library. It is 1.
  - `system`: the system and the architecture, for example `Windows, x86-64`.
- `input_check` records the channel order and normalization check
  ([A reference on the input tensor](#a-reference-on-the-input-tensor)). `accepted_differences`
  is a list with one string for each accepted difference. `inputs` is a string that says which
  inputs the check used. `maximum` is the largest difference in grey levels: it must be 0.01 or
  smaller.
- No image goes into a bundle or into git. The manifest names each image. The reviewer gets a
  dataset image from its local copy of the dataset, and it makes a made image.
- A dataset image of the manifest must be an image of [`parity-images.yaml`](parity-images.yaml),
  with the `id` and the `sha256` of that list. Each image of `from` of a made image must be an
  image of that list. `pack --dry-run` of `tools/intake_bundle.py` checks this rule.
- `stop_gap: true` marks an image that is not a frame of a freemocap recording. The standard set
  is a stop-gap. A set of frames that freemocap records replaces it as a new version of
  `parity-images.yaml`. Then a new model PR gives the new images. The format does not change.
- A made image has one of these operations. Each resize is `cv2.resize` with `INTER_AREA`.
  - `flat`, with `size: [w, h]` and `value`: each value of the image is `value`.
  - `crop`, with `box: [x1, y1, x2, y2]`: the rows `y1` to `y2 - 1` and the columns `x1` to
    `x2 - 1` of the one image of `from`.
  - `resize`, with `size: [w, h]`: the one image of `from`, resized to `size`.
  - `hconcat`, with `height`: each image of `from`, resized to the height `height` and the width
    `round(w * height / h)`, side by side in the order of `from`.
  - `vconcat`, with `width`: each image of `from`, resized to the width `width` and the height
    `round(h * width / w)`, one below the other in the order of `from`.
- An item is one image of a model whose `role` includes `object_detector`, or one person of a
  top-down `keypoint_detector` model. The key of a person is `<image key>_<name>`. For a top-down
  model with the `coordinate` decode, an item is one ROI of one image, with a key of the same
  form ([Array files](#array-files)). `inputs` lists the
  items in the order of the run. Each value is the SHA-256 of the bytes of the input tensor of the
  item: the tensor of your host preprocessing, in the `input.dtype` of the precision, with no batch
  axis, in C order. Each item of `inputs`, and no other key, has each array of its form in the
  array file: the gate does not look at an image that `inputs` does not list.
- `raw_limit` gives, for each output, the largest permitted difference of a raw value. Use 0.05
  for a box output in pixels and 0.0001 for a score output with fp32. Use 1.0 and 0.002 with fp16.
  Use 0.01 for a SimCC output. For a `keypoint_coordinates` output, use the value of a box
  output in pixels, divided by the factor that changes `keypoint.decode.coordinate_space` to
  model-input pixels: 1 for `pixel`, the larger side of the model input for `normalized_01`, and
  half of that side for `normalized_11`. Use the value of a score output for an output with the
  semantic `crop_score` or `binary_class` (ADR-V2EK). Write a different value only with a
  measurement, and give the measurement in the intake.
- For a `packed_detections` output, the value of `raw_limit` can be a mapping from the kind of a
  column to its limit: `{box: <number>, score: <number>, keypoint: <number>,
  keypoint_score: <number>}`. `box` is the four box columns. `score` is the column of
  `object.decode.score_field`. `keypoint` is each `x` and `y` column of a packed keypoint, and
  `keypoint_score` is each `score` column of a packed keypoint. The mapping has one key for each
  kind that the output has. Use the box values above for `box` and `keypoint`, and the score
  values above for `score` and `keypoint_score`. A column of no kind uses the smallest limit of
  the mapping. One number is also valid: it is then the limit of each column of the output
  ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
- `final_limit` of an `object_detector` gives the export error of step 3 for this size and
  precision, measured in the final quantity: `box` in model-input pixels and `score`. Run the
  upstream decode on the ONNX outputs of the upstream tensors, and compare the result with the
  upstream final values. An export error of the raw outputs does not show a change of the row that
  the NMS keeps. `final_limit` is the measured value, with no margin
  ([ADR-MJ9R](../decisions/entries/MJ9R-final-limit-in-the-final-quantity.md)).
  Do not add the rounding allowance of [the gate](#the-gate-on-the-reference-files) to it.
  The measured `score` includes each row that the export error moves across `min_score`: only
  one side keeps such a row. To measure it, compare its score with the score of the same row of
  the other side before the score threshold ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
  `final_limit` of a `keypoint_detector` is
  `{bins: 1, outlier_fraction: 0.15}`, unless your parity run set a different measured gate with
  its negative controls.
- `final_limit` of a model with both roles and packed keypoints has `box` and `score`, as an
  `object_detector` has. It also has `keypoint`: the export error of the keypoint coordinates in
  model-input pixels, measured as `box` is. It has `keypoint_score`, measured as `score` is, only
  when the array file has the keypoint scores. The `final_limit` of a `keypoint_detector` does
  not apply to this model ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)).
- `final_limit` of a top-down model with the `coordinate` decode has `keypoint`: the export
  error of `x` and `y` in model-input pixels, over the items whose instance is present on the
  two sides. It has `depth` only with `keypoint.geometry: 3d`: the export error of `z`, in
  `keypoint.decode.depth_unit`. It has `crop_score` and `binary_class` only when the sidecar has
  the output: the export error of that value over each item. Each one is the measured value,
  with no margin (ADR-MJ9R). `bins` and `outlier_fraction` do not apply to this model (ADR-V2EK).
- Do not round a value of `final_limit` down. Write each digit of the measured value, or round
  the value up: a limit below the measured value fails the file that gave it.

### Array files

The raw values come from the ONNX file of the size and the precision, on the CPU EP of ONNX
Runtime, with the input tensor of `inputs`. The final values come from the upstream library on the
same image. With `upstream_functions`, they come from the upstream functions on the input tensor
of the item ([A reference on the input tensor](#a-reference-on-the-input-tensor)). `<output name>` is a name of `outputs[].name` of the sidecar. The values of `seed` come
from `numpy.random.default_rng(seed)`.

For each image of an `object_detector` model:

| Array | Content |
|---|---|
| `<image key>__raw_rows` | int32. The 100 rows with the highest score, then 200 other rows chosen with `seed`. With 300 rows or fewer, each row. For a model with both roles and packed keypoints: only the 100 rows with the highest score, also when the output has 300 rows or fewer, and each row when it has 100 rows or fewer. Rows with the same score go in the order of their index, the lower index first ([ADR-90PV](../decisions/entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md)). |
| `<image key>__raw_<output name>` | The values of the output at these rows. |
| `<image key>__final_boxes` | float32, (K, 4). The boxes of the upstream library, `xyxy`, in source pixels, with the `min_score` of the sidecar. |
| `<image key>__final_scores`, `<image key>__final_classes` | float32 and int32, (K). |

For each image of a model with both roles and packed keypoints, the arrays of an
`object_detector` model and these arrays ([ADR-5DVQ](../decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md)):

| Array | Content |
|---|---|
| `<image key>__final_row_keypoints` | float32, (K, P, 2). The keypoints of the upstream library for the K rows of `<image key>__final_boxes`, in the order of these rows. Each row has `x` and `y` of its P points, in source pixels, in the order of `keypoint.point_names`. The values are the final values of the upstream library, after its clamp when it has one. A point that the upstream library does not give is NaN. |
| `<image key>__final_row_keypoint_scores` | float32, (K, P). The score of each keypoint. The file has this array only when the keypoints have a score source ([Decoded keypoints](../post/keypoint/schema.md#decoded-keypoints)). |

The raw keypoint values are columns of the `packed_detections` output. The array
`<image key>__raw_<output name>` of that output holds them, with no other array. A model with a
packed `z` needs a proposal for its arrays.

For each person of a top-down `keypoint_detector` model with SimCC outputs:

| Array | Content |
|---|---|
| `<person key>__box` | float32, (4). The input box, `xyxy`, in source pixels. |
| `<person key>__peak_bin_<output name>` | int32, (K). The first bin with the largest value, for each keypoint. |
| `<person key>__peak_value_<output name>` | float32, (K). The value at that bin. |
| `<person key>__final_keypoints`, `<person key>__final_scores` | float32, (K, 2) in source pixels and (K). The output of the upstream library. |

And one time for each SimCC output of the file:

| Array | Content |
|---|---|
| `sample_index_<output name>` | int64. Indices chosen with `seed` into the output of all persons, stacked in the order of `inputs` and flattened in C order. The outputs share 4096 indices equally. |
| `sample_value_<output name>` | float32. The values at these indices. |

For each item of a top-down `keypoint_detector` model with the `coordinate` decode (ADR-V2EK):

| Array | Content |
|---|---|
| `<item key>__roi` | float64, (5). The ROI `(c_x, c_y, w, h, rotation)` that the crop gets, before `crop_policy`: source pixels, and radians ([Affine crop](../pre/resize-affine-crop.md#behaviour)). It replaces `<person key>__box`, which has no rotation. |
| `<item key>__raw_<output name>` | float32. Each value of the output for the item, with no batch axis. An output with one value for each crop gives an array with no axis. |
| `<item key>__final_keypoints` | float64, (P, 2). `x` and `y` of the upstream, in source pixels, in the order of `keypoint.point_names`. |
| `<item key>__final_depth` | float32, (P). Only with `keypoint.geometry: 3d`. `z` of each point as the upstream model gives it, before each conversion. |
| `<item key>__final_crop_score`, `<item key>__final_binary_class` | float32, no axis. Only when the sidecar has the output. The value of the upstream model, with no threshold. |

- A file of this form has `upstream_functions`.
- The author gives the ROIs of the items: the output of an instance source on the images of the
  set, for example a detector and the box rule of its pipeline. The intake names the source and
  its version. A stored ROI is data. The gate does not run the instance source.
- `__roi` and `__final_keypoints` are float64. A float32 rotation changes the crop. A float32
  position in source pixels has a rounding error above the rounding allowance of the gate. Call
  the upstream function that maps a position to source pixels with float64 values. The float32
  arrays of the other forms do not change.
- The file holds no decision on a crop score, a class or a depth: it holds the value of the
  upstream model. The gate applies the rule of the sidecar to the two sides
  ([Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class);
  [Depth](../post/keypoint/schema.md#depth)). Thus the final arrays also have values for an item
  whose instance is not present.
- There is no array of keypoint scores: a `keypoint_coordinates` output has no score source.

A model of another role or with another output form needs a proposal for its arrays.

### The gate on the reference files

The reviewer does these steps in skellytracker for each array file. The package runs on the CPU EP.

The gate gives each array file one of three results. This file uses only these three words for
the result of the gate. A check of an item, a row or a keypoint passes or fails, as the steps
say.

- `fail`: one or more checks of the steps fail.
- `no result`: no check fails, and the reviewer compared no item, or it did not make each
  comparison that a `pass` needs (step 3). `no result` is not a `pass`.
- `pass`: each other case.

The acceptance gate of a model PR needs a `pass` for each array file
([Phase 3](phase-3-skellytracker.md)).

1. Get each image. A dataset image must have the `sha256` of the manifest. A made image must have
   the `pixels_sha256` of the manifest. Another OpenCV build can give other pixels for a resize.
   The reviewer reports such an image as "image not reproduced" and does not use it. The result
   is `fail` when the reviewer can use fewer than half of the images. For a file with
   `upstream_functions`, this share does not apply: step 3 gives the result.
2. For each item, compare the SHA-256 of the input tensor of the package with `inputs`.
   - Equal: each raw value of the package must be within `raw_limit` of the stored value. For a
     peak, the value of the package at the stored bin must be within `raw_limit` of the stored
     value.
   - Not equal: the reviewer reports "raw check not run: input differs" for the item. No check
     fails by this. A crop of two OpenCV builds can differ.
3. Compare the final output of the package with the final values, for each item.
   - A file with `upstream_functions` (ADR-V2EK): this step compares an item only when step 2
     found its input tensor equal. A small change of the input tensor moves a final value by
     more than its limit, so a comparison on another tensor proves nothing. The result is the
     first of these that applies:
     1. `no result`, when the ONNX Runtime of the reviewer does not have the version
        `onnx_runtime` of the manifest. The reviewer then compares nothing: the raw check
        permits a larger difference than the final check, and another build of ONNX Runtime
        can give a difference between the two limits. No measurement of that difference exists.
     2. `fail`, when a check of a compared item fails. The items that are not compared do not
        change this result.
     3. `no result`, when an image of the manifest is not reproduced, when an item has another
        input tensor, or when the reviewer compared no item. The reviewer reports each such
        image and each such item with its key.
     4. `pass`: the reviewer compared each item of each image of the manifest, and no check
        failed.

     With `no result`, run the gate again in the environment of `input_environment` and with
     the ONNX Runtime of `onnx_runtime`
     ([A reference on the input tensor](#a-reference-on-the-input-tensor)).

     A `pass` of such a file does not prove two kinds of value. The first kind is each step of
     the preprocessing that an accepted difference changes, and the values of that step, for
     example the filter of a resize, the border mode and the matrix of a crop: the vector
     cases of the section prove the code of the step, and its values are the decision of the
     user. The second kind is each argument of an upstream function that is a value of the
     sidecar, for example `nms.iou_threshold`, `nms.score_threshold` and `min_score`: the
     exporter gives that value to the function, so the two sides have it from one source. The
     intake gives the upstream source of each such value.
   - Rounding allowance: the upstream library computes a final coordinate in float32, and the
     package computes it in float64 ([Precision](../pre/interpolation.md#precision)). Thus the
     check of a coordinate permits one float32 step at the model input size more than the
     limit. The rounding allowance is `spacing(float32(max(T_w, T_h)))` in model-input pixels:
     the distance from the larger side of the model input to the next float32 number. It is
     `2^-15` (0.000030517578125) for a larger side from 256 to 511, `2^-14` (0.00006103515625)
     from 512 to 1023, and `2^-13` (0.0001220703125) from 1024 to 2047. It is a fixed value: it
     is not a field of `parity.yaml`, and it is not a part of `final_limit`. A score has no
     rounding allowance ([ADR-2XB7](../decisions/entries/2XB7-rounding-allowance-of-the-final-check.md)).
   - `object_detector`: pair each stored row with the package row of the same class that has the
     largest IoU. Each box coordinate must be within `box` plus the rounding allowance, times the
     resize scale of the image,
     and each score within `score`. A row that only one side keeps passes in two cases: its score
     is within `score` of `min_score` or of `nms.score_threshold`; or its IoU with a kept box can
     be on the other side of `nms.iou_threshold` when each coordinate of the two boxes moves by at
     most `box`. Apart from the rounding allowance, there is no other margin.
     With `nms.method: weighted`, the rows of the two sides are the rows after the merge. The
     IoU of the second case is then that of two first rows of clusters before the merge,
     because the merge reads these boxes: the first row of the cluster of the row that one side
     keeps, and the first row of another cluster. The reviewer takes them from the candidates
     of the package. For a row that only the stored side keeps, look at the candidates of the
     package whose IoU with that row is above `nms.iou_threshold`. The first row is the one of
     them whose score is nearest to the stored score: the merge keeps the score of its first
     row. The candidate with the largest IoU is not always the first row. Example with the
     threshold 0.3: the candidates `[0, 0, 10, 10]`, `[2, 0, 12, 10]` and `[4, 0, 14, 10]` with
     the scores 0.9, 0.85 and 0.85 are one cluster. Its row is `[1.961538, 0, 11.961538, 10]`
     with the score 0.9. The second candidate has the largest IoU with that row, and the first
     candidate is the first row. A pair has no other allowance when a candidate is in its
     cluster on one side only: each value must be in its limit (ADR-V2EK).
   - A model with both roles and packed keypoints: do the `object_detector` check. Then compare
     the keypoints of each pair of a stored row and a package row. First apply the missing rule
     of [Decoded keypoints](../post/keypoint/schema.md#decoded-keypoints) to the stored
     keypoints, with the score `1.0` when the file has no score array. A keypoint that is missing
     on the two sides passes. A keypoint that is missing on one side passes only when the score
     of the other side is `keypoint_score` or smaller: the export error can move such a score to
     `0`. With no score array, a keypoint that is missing on one side fails. Each coordinate of
     each other keypoint must be within `keypoint` plus the rounding allowance, times the resize
     scale of the image, and its
     score within `keypoint_score`. The keypoints of a row that only one side keeps are not
     compared: the `object_detector` check decides that row.
   - `keypoint_detector`: compare the bin index of the two sides on each axis of the SimCC
     output, as integers. The package has the bin index of its decode
     ([SimCC decode](../post/keypoint/decode-simcc.md#behaviour)). A stored final value is in
     source pixels: apply the exact inverse of the unprojection of the person and of the
     coordinate rule of the SimCC decode, in float64, and round the result to the nearest
     index. A result that is more than 0.01 from an integer is not a bin of the output: the
     check of that item fails. A keypoint is an outlier when the two indices differ by more than `bins` on an axis,
     or when only one side gives it. Thus a float rounding does not make an outlier of a
     difference of exactly `bins` ([ADR-DF79](../decisions/entries/DF79-the-keypoint-gate-compares-whole-bins.md)). The median over the persons of the fraction of outliers must be `outlier_fraction` or
     smaller. There is no rule for the largest distance: one changed bin inside the export error
     can move a keypoint far.
   - A top-down `keypoint_detector` with the `coordinate` decode (ADR-V2EK): each compared item
     must pass each of these checks. There is no median and no fraction of outliers.
     1. Crop score. The crop score of the package must be within `crop_score` of
        `__final_crop_score`. The stored result is the result of the crop score rule of
        [Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class)
        on `__final_crop_score`: present or not present. The package must give the instance
        with the stored result: for an instance that is not present, each keypoint of the
        package is a missing keypoint. Exception: when `__final_crop_score` is within
        `crop_score` of `keypoint.decode.min_crop_score`, each of the two results of the
        package passes. With no crop score output, each instance is present.
     2. Class. The value of the package must be within `binary_class` of
        `__final_binary_class`. For an instance that is present on the two sides, the class
        that the package gives must be the result of the class rule of that heading on
        `__final_binary_class`. Exception: when `__final_binary_class` is within
        `binary_class` of `0.5`, each of the two classes passes.

        `decision_passes` of `tools/parity_check.py` is the rule of the decisions of checks 1
        and 2.
     3. `x` and `y`, when the instance is present on the two sides. The exception of check 1
        is the only case where an instance is present on one side only: the gate then does
        not do checks 3 and 4 for the item. A point that is missing on
        one side only fails. Map the positions of the two sides to model-input pixels with the
        exact inverse of the unprojection of the item, in float64: for `affine_crop`, this is
        the warp matrix `M` of the item. Each difference of `x` and of `y` must be within
        `keypoint` plus the rounding allowance. The comparison is in model-input pixels,
        because an ROI can have a rotation: a limit for each axis of the source image is then
        wrong.
     4. Depth, when the instance is present on the two sides. Apply the conversion of
        [Depth](../post/keypoint/schema.md#depth) to `__final_depth`, in float64. Each
        difference from `z` of the package must be within `depth`. A depth has no rounding
        allowance.

     The gate takes `keypoint.decode.min_crop_score`, the names of `keypoint.binary_class` and
     `keypoint.decode.depth_unit` from the sidecar. Thus checks 1, 2 and 4 prove that the
     package applies the rules of the sidecar, and that the export error changes no value by
     more than its limit. They do not prove these three values of the sidecar. The intake
     gives the source of each of these values, and
     [Crop score and binary class](../post/keypoint/schema.md#crop-score-and-binary-class)
     says how the author finds the class names.
4. The reference files do not check a GPU EP. `certify` compares each GPU EP with the CPU run of
   the package, with the thresholds of the EP catalog. The exporter compares each fp16 file with
   its fp32 file on a GPU EP before the hand-over
   ([Opset and GPU placement](validation-and-publishing.md#opset-and-gpu-placement)).

The model PR puts `parity/` in `skellytracker/tests/sidecar/fixtures/parity/<model_id>/` of the
skellytracker repository, with no change ([Submit a model](submit-your-work.md#submit-a-model)).
