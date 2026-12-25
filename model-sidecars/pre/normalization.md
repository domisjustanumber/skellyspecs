---
id: pre.normalize
title: Normalization
kind: preprocessor
selectors:
  - input.normalization=none
  - input.normalization=unit_float
  - input.normalization=imagenet
  - input.normalization.mode=custom
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  forward: skellytracker/core/detectors/processing/pre/normalize.py::normalize
external_impl: []
tests:
  - skellytracker/tests/test_image_preprocessing.py
  - skellytracker/tests/sidecar/test_model_validation.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_preprocess.py
vectors: vectors/pre.normalize.yaml
status: {spec: stable, validate: implemented, forward: implemented}
---

# Normalization

## Fields

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `normalization` | string or object | yes | See [Behaviour](#behaviour). It has no default (skellytracker ADR-0QKK). |
| `normalization_by_precision` | object | no | This optional override maps a precision key ([V-common.sizes_and_artifacts-6](../common/sizes-and-artifacts.md#validation-rules)) to a named mode. The values must be mode strings only. They must not be a `custom` object. Declare a `custom` normalization at the top-level `normalization`. |

`normalization` and `normalization_by_precision` are fields of [`input`](../common/input.md#fields).

## Behaviour

`input.normalization` declares how the host transforms resized pixels before `session.run()`. Use a closed enum string, or a `custom` object.

| Mode | Host behavior | Typical use |
|------|---------------|-------------|
| `none` | Pass pixel values (0–255) unchanged, cast to `input.dtype`. Channel order from `input.color_format`. | Graphs that take raw 0–255 pixels: graphs that normalize internally, and models whose upstream does not normalize, for example YOLOX (no `mean` and no `std`) and RTMO (`mean` `[0, 0, 0]` and `std` `[1, 1, 1]`) |
| `unit_float` | `pixel / 255.0` per channel → `[0, 1]`. Channel order from `input.color_format`. | YOLO26, which uses Ultralytics-style float input |
| `imagenet` | `(pixel - mean) / std` on 0–255 pixels, in the channel order of `input.color_format`. Each channel uses the statistics of its color: R uses mean `123.675` / std `58.395`, G `116.28` / `57.12`, B `103.53` / `57.375`. | RTMDet (`bgr`), RTMW and RF-DETR (`rgb`) |
| `custom` | `(pixel * scale - mean) / std` on 0–255 channel values. `mean` and `std` are in the channel order of `input.color_format`. Each key other than `mode` is optional. When a key is absent, its value is `scale: 1`, `mean: [0, 0, 0]` or `std: [1, 1, 1]`. | Rare exports that match no named mode |

**Arithmetic.** Each mode computes in float32. Each constant of a formula (`255`, the `imagenet`
statistics, and `scale`, `mean` and `std` of `custom`) is the float32 value of its decimal. The host
does the operations in the order of the formula
(skellytracker ADR-XXZ8 item 2).

**Cast to `input.dtype`.** Each mode casts its result to the `input.dtype` entry of the selected
precision ([Input](../common/input.md#fields)). The cast is the last step of this section. The
`pixel` of each formula is the value that the resize gives, in `input.resize.compute_dtype`
([Compute dtype](interpolation.md#compute-dtype)). For `method: none`, it is the 8-bit
source pixel. A `float16` input rounds each result to `float16`. A `uint8` input is valid only
with `none` and with an 8-bit resize (`V-pre.normalize-3`), so its cast keeps each value.

The `imagenet` statistics are the ImageNet statistics `0.485/0.456/0.406` and `0.229/0.224/0.225` × 255, in R, G, B order. With `color_format: bgr`, the tensor order is B, G, R, and B uses mean `103.53` / std `57.375`. One mode replaces the modes `imagenet_bgr` and `imagenet_rgb` (skellytracker ADR-90CE).

The host applies normalization after the resize. For `affine_crop`, it applies normalization after the affine warp. For `method: none`, it applies normalization directly on the source image.

`input.color_format` must be present for each mode. It gives the channel order of the tensor. There is no default (skellytracker ADR-90CE).

`custom` has no `color_format` of its own. It uses `input.color_format` (skellytracker ADR-90CE).

**Named mode (preferred):**

```yaml
input:
  color_format: rgb
  normalization: unit_float
```

**Custom mode:**

```yaml
input:
  color_format: rgb              # required; the order of mean and std
  normalization:
    mode: custom
    scale: 0.00392156862745098   # optional; default 1.0
    mean: [0.0, 0.0, 0.0]        # optional; default [0.0, 0.0, 0.0]
    std: [1.0, 1.0, 1.0]         # optional; default [1.0, 1.0, 1.0]
```

**Per-precision overrides:**

```yaml
# For an artifact whose graph takes raw uint8 pixels. A uint8 input needs the resolved
# normalization none and an 8-bit resize (V-pre.normalize-3). The Ultralytics exporter writes
# this override for a precision whose input dtype is uint8. The current YOLO26 exports take
# float32 input, so they need no override.
input:
  dtype: {fp32: float32, fp16: uint8}
  color_format: rgb
  normalization: unit_float
  normalization_by_precision:
    fp16: none
```

The resolution order for a selected precision is: `normalization_by_precision[precision]` → top-level `normalization`. There is no default (skellytracker ADR-0QKK).

The values of `normalization_by_precision` must be named mode strings only. A `custom` normalization must not be a per-precision override. Declare it at the top-level `normalization` instead.

## Validation rules

- [ ] `V-pre.normalize-1` `input.normalization` must be present (skellytracker ADR-0QKK). It must be a valid mode: `none`, `unit_float`, `imagenet` or a `custom` object. A `custom` object must have `mode: custom`. It must hold only the keys `mode`, `scale`, `mean` and `std`. If `mean` or `std` is present, it must be a list of 3 finite numbers. Each number of `std` must be above 0. If `scale` is present, it must be a finite number above 0. `input.color_format` must be present (skellytracker ADR-90CE).
- [ ] `V-pre.normalize-2` The keys of `normalization_by_precision` must be precision keys ([V-common.sizes_and_artifacts-6](../common/sizes-and-artifacts.md#validation-rules)). Its values must be valid mode strings. A value must not be a `custom` object.
- [ ] `V-pre.normalize-3` If the `input.dtype` entry of a precision is `uint8`, the resolved normalization of that precision must be `none`. Then `input.resize.compute_dtype` must be absent or `uint8`. The other modes and a `float32` resize give fractional values, and the cast of a fractional value to `uint8` is not defined ([ADR-XH1J](../decisions/entries/XH1J-normalize-input-dtype.md)).

See also [Input](../common/input.md#validation-rules).

## Implementer guidance

- The OpenMMLab-Exporter host takes BGR frames. Its mode `imagenet_bgr` (`imagenet` with `color_format: bgr`) applies the statistics directly to the BGR canvas. Its mode `imagenet_rgb` (`imagenet` with `color_format: rgb`) flips the channels to RGB first. It computes each mode in float32 and then casts the result to the input dtype: `float32`, `float16` or `uint8`. It refuses `uint8` with a mode other than `none`. It has no `int8`. (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:63`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/7bc72b45137faa4b211d05a38f58812ffae5a109/onnx_runtime/preprocess.py#L63), [`onnx_runtime/preprocess.py:214-305`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/7bc72b45137faa4b211d05a38f58812ffae5a109/onnx_runtime/preprocess.py#L214-L305))
- A BGR mean image `[103.53, 116.28, 123.675]` normalizes to 0 under both ImageNet modes of that host. (OpenMMLab-Exporter [`tests/test_onnx_runtime.py:439-443`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/adb332ce066323cc3d912b1a8250ee9b88eb3548/tests/test_onnx_runtime.py#L439-L443))
- The float32 form of that host gives the upstream RTMW tensor bit for bit. It equals the tensor in 6370 of 6370 crops on each of 6 runs, with RTMW m-256 and x-384. The RTMW parity run also gives a difference of 0 on each person in each size (gate G1b). (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:338`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/onnx_runtime/preprocess.py#L338); OpenMMLab-Exporter [`decisions/scripts/pose_parity_common.py:1015-1020`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/decisions/scripts/pose_parity_common.py#L1015-L1020), mode `host_f32`; OpenMMLab-Exporter [`decisions/scripts/simcc_score_rule_bundle_rerun.py`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/438138208691a522f54320961f058e61b60d54a3/decisions/scripts/simcc_score_rule_bundle_rerun.py) at `438138208691a522f54320961f058e61b60d54a3`, step 4; [OpenMMLab-Exporter ADR-VB67](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/decisions/entries/VB67-simcc-score-rule-bundle-rerun.md); the tensor count of the untracked result file and the G1b result, in the intake row T10 and the parity result of the bundle `model-rtmw-wholebody133@openmmlab-exporter@v2` (secondary))
- That host supports the modes `none`, `unit_float`, `imagenet` and `custom`, and the host names `imagenet_bgr` and `imagenet_rgb` at the top level. It checks the top-level `input.normalization` also when `normalization_by_precision` covers the precision. Its `custom` defaults are `scale: 1`, `mean: [0, 0, 0]` and `std: [1, 1, 1]`. `make_normalizer` takes `compute_dtype`, the value of `input.resize.compute_dtype`. It refuses a `uint8` input with a `compute_dtype` other than `uint8`. (OpenMMLab-Exporter [`onnx_runtime/preprocess.py:142-211`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/7bc72b45137faa4b211d05a38f58812ffae5a109/onnx_runtime/preprocess.py#L142-L211); OpenMMLab-Exporter [`onnx_runtime/preprocess.py:187-216`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/onnx_runtime/preprocess.py#L187-L216) (`resolve_normalization`) and [`onnx_runtime/preprocess.py:219-340`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/onnx_runtime/preprocess.py#L219-L340) (`make_normalizer`); [OpenMMLab-Exporter ADR-HJF1](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/3e326df00726df8110773ed62cf38d02948a71a5/decisions/entries/HJF1-host-adopts-landed-spec-text.md) item 2)
- The Roboflow-Exporter host divides by 255, resizes, and then applies `(x - mean) / std` with mean `(0.485, 0.456, 0.406)` and std `(0.229, 0.224, 0.225)` in RGB order. (Roboflow-Exporter [`onnx_runtime/preprocess.py:18-19`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/preprocess.py#L18-L19), [`onnx_runtime/preprocess.py:74-86`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/preprocess.py#L74-L86))
- This matches `imagenet` with `color_format: rgb` on 0-255 pixels and `compute_dtype: float32`. Mean x 255 is `123.675 / 116.28 / 103.53`, and std x 255 is `58.395 / 57.12 / 57.375`. The bilinear weights sum to 1, so the result differs from that mode only by float32 rounding ([Interpolation implementer guidance](interpolation.md#implementer-guidance)). A test checks the channel means with `rtol=2e-3`. (Roboflow-Exporter [`tests/test_onnx_runtime.py:164-178`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/tests/test_onnx_runtime.py#L164-L178))
- To give the cast of Behaviour, the package code needs these changes. `build_normalization_fn`
  must get the input dtype of the precision (`input_spec.dtype[precision]`). Each mode must cast its
  result to that dtype as the last step. Today each mode returns float32. `preprocess_image` must
  keep the dtype of the normalization. Today it casts the tensor to float32 again. The feed of
  `OnnxSession.run_batched` and the warm-up tensor of `_warmup` are float32 now. A validator of the
  resolved sidecar must check `V-pre.normalize-3`: for each precision with the input dtype `uint8`,
  the resolved mode is `none`, and `input.resize.compute_dtype` is absent or `uint8`. `ResizeSpec`
  has no `compute_dtype` field yet ([ADR-PHJ3](../decisions/entries/PHJ3-resize-compute-dtype.md)).
  `V-pre.normalize-1` gives no default to `normalization`, also with an override. Run the numeric
  cases of the vector file through `build_normalization_fn`, and compare the dtype and the values.
  Add a validator test with the data-only cases of this vector file and of
  [`common.input`](../vectors/common.input.yaml). Add a golden test: one image of the
  `yolox-person` parity set through `preprocess_image` with the sidecar, compared with the host
  tensor. (skellytracker `skellytracker/core/detectors/processing/image_preprocessing.py`
  (`build_normalization_fn`, `preprocess_image`, `resolve_normalization_mode`),
  `skellytracker/core/sidecar/model.py` (`ResizeSpec`) and
  `skellytracker/core/sessions/onnx_session.py` (`OnnxSession.run_batched`, `_warmup`); part 6 of
  [`proposal.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/model-sidecars/proposals/normalize-input-dtype/proposal.md#6-skellytracker-implementation-proposal);
  [ADR-XH1J](../decisions/entries/XH1J-normalize-input-dtype.md)) (implementation stage)
- The package code already gives the `custom` defaults of Behaviour. `CustomNormalization.scale`
  has the default `1.0`. `build_normalization_fn` uses `mode.mean or [0.0, 0.0, 0.0]` and
  `mode.std or [1.0, 1.0, 1.0]`. Thus the defaults need no code change and no validator change.
  The test of the numeric cases of the vector file also runs the two `custom` default cases. No
  golden test covers the defaults, because no model uses `custom`. (skellytracker
  `skellytracker/core/sidecar/model.py` (`CustomNormalization`) and
  `skellytracker/core/detectors/processing/image_preprocessing.py` (`build_normalization_fn`);
  part 6 of
  [`proposal.md`](https://github.com/domisjustanumber/skellyspecs/blob/afc6e6e8a9e79d792b44dbee67241061298ac4e1/model-sidecars/proposals/normalize-custom-defaults/proposal.md#6-skellytracker-implementation-proposal);
  [ADR-1V57](../decisions/entries/1V57-normalize-custom-defaults.md)) (implementation stage)

## Authoring guidance

- The RTMW `PoseDataPreprocessor` has `mean=[123.675, 116.28, 103.53]`, `std=[58.395, 57.12, 57.375]` and `bgr_to_rgb=True`. This maps to `normalization: imagenet` and `color_format: rgb`. The statistics are in RGB order and apply after the flip. (OpenMMLab-Exporter [`mmdeploy-convert/model_cfgs/rtmw-m_8xb1024-270e_cocktail14-256x192.py:58-62`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/491c17b43c0f2011dfd386ab5c6345ef0f850ada/mmdeploy-convert/model_cfgs/rtmw-m_8xb1024-270e_cocktail14-256x192.py#L58-L62); OpenMMLab-Exporter [`rtmw/preprocess.py:9-11`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/rtmw/preprocess.py#L9-L11))
- mmengine `ImgDataPreprocessor` keeps `mean` and `std` as float32 tensors. It casts the input to float32. It computes `(_batch_input - self.mean) / self.std` in float32. (mmengine [`mmengine/model/base_model/data_preprocessor.py:227-230`](https://github.com/open-mmlab/mmengine/blob/02f80e8bdd38f6713e04a872304861b02157905a/mmengine/model/base_model/data_preprocessor.py#L227-L230), [`mmengine/model/base_model/data_preprocessor.py:266`](https://github.com/open-mmlab/mmengine/blob/02f80e8bdd38f6713e04a872304861b02157905a/mmengine/model/base_model/data_preprocessor.py#L266) and [`mmengine/model/base_model/data_preprocessor.py:275`](https://github.com/open-mmlab/mmengine/blob/02f80e8bdd38f6713e04a872304861b02157905a/mmengine/model/base_model/data_preprocessor.py#L275))
- The RTMO `PoseDataPreprocessor` has `mean=[0, 0, 0]`, `std=[1, 1, 1]` and no `bgr_to_rgb` (the default is `False`). This maps to `normalization: none` and `color_format: bgr`. The model takes raw 0-255 BGR. (OpenMMLab-Exporter [`mmdeploy-convert/model_cfgs/rtmo-m_16xb16-600e_body7-640x640.py:417-421`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/6c494a0bcb48acc218b1edd3617b8621b35cc3f4/mmdeploy-convert/model_cfgs/rtmo-m_16xb16-600e_body7-640x640.py#L417-L421); OpenMMLab-Exporter [`tests/test_rtmo.py:80-84`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/tests/test_rtmo.py#L80-L84))
- The RTMDet config has `bgr_to_rgb=False` and mean `(103.53, 116.28, 123.675)`. This maps to `normalization: imagenet` and `color_format: bgr`. The std is `(57.375, 57.12, 58.395)`. The mmdet config is in the exporter image and not in the repo. (OpenMMLab-Exporter [`notes/decisions/0004-channel-order-per-family.md:11-17`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/c955162d91998b94fc52d932ab6623a9f2a89a1f/notes/decisions/0004-channel-order-per-family.md#L11-L17); OpenMMLab-Exporter [`onnx_runtime/preprocess.py:39`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/onnx_runtime/preprocess.py#L39))
- OpenMMLab-Exporter checks the channel order of each family against its configs. (OpenMMLab-Exporter [`tests/test_identities.py:63-90`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/eed3361aa31e02df160c33a18a3db9ba182b5551/tests/test_identities.py#L63-L90))
- RF-DETR uses `IMAGENET_MEAN` and `IMAGENET_STD` in RGB tensor order. This maps to `normalization: imagenet` and `color_format: rgb`. (Roboflow-Exporter [`rf_detr/sidecar.py:248-250`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/b34e351000d325014ec275432082c6a3a9380157/rf_detr/sidecar.py#L248-L250); Roboflow-Exporter [`onnx_runtime/preprocess.py:18-19`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/preprocess.py#L18-L19))
- The Ultralytics predictor flips BGR to RGB and then divides by 255. The validator also divides by 255. This maps to `normalization: unit_float`. (ultralytics 8.4.184 `engine/predictor.py:200-202` and `models/yolo/detect/val.py:109`, installed in the Ultralytics-Exporter `.venv`; Ultralytics-Exporter [`yolo_sidecar.py:383`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L383))
- The `qai_hub_models` input spec of the MediaPipe person detector has `value_range=(0.0, 1.0)` and `ColorFormat.RGB`. This maps to `normalization: unit_float`. The Qualcomm-Exporter sidecar writes `unit_float` and no `color_format`. Its host loads RGB with PIL and divides by 255. Its parity run uses a uniform [0, 1) input. (qai_hub_models 0.64.0 `models/mediapipe_pose/model.py:199-215`, installed in the Qualcomm-Exporter `.venv`; Qualcomm-Exporter [`qai_sidecar.py:139-150`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_sidecar.py#L139-L150) and [`qai_datasets.py:154-166`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_datasets.py#L154-L166); Qualcomm-Exporter [`qai_export.py:136`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/8d8e05a1c210dda5c2a1c4110bd7e4db860844fd/qai_export.py#L136))
- Check the graph for normalization nodes before you choose a mode. The YOLO26 fp32 graph has no scaling in front of the model: the only consumer of the input `images` is `/model.0/conv/Conv`. The host must divide by 255. (Ultralytics-Exporter `exports/detectors/object_detectors/yolo26/yolo26-nano_b1_fp32.onnx`, untracked output)
- The published RF-DETR fp32 artifact is byte-identical to the raw `model.export()` output. It has no normalization nodes. (Roboflow-Exporter [`pipeline/ARTIFACT_CONTRACT.md:9-18`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/pipeline/ARTIFACT_CONTRACT.md#L9-L18); Roboflow-Exporter [`rf_detr/export.py:82-98`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/rf_detr/export.py#L82-L98))
- Older RF-DETR graphs have preprocessing inside the graph. They have the initializers `rfdetr_prep_scale` and `rfdetr_prep_bias` and the metadata `rfdetr_input_contract=float_rgb_nchw_0_255`. They expect raw 0-255 RGB, so host ImageNet normalization would normalize twice. The writer rejects them. (Roboflow-Exporter [`pipeline/artifacts.py:108-114`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/pipeline/artifacts.py#L108-L114); Roboflow-Exporter `exports/detectors/object_detectors/rfdetr/rfdetr-small_b1_fp32.onnx`, untracked output)
- In one checkout (Roboflow-Exporter HEAD c64fd2a32a51e29cdbf9b1b31473c8e441839d07), 22 of the 24 local `.onnx` files were older graphs of this kind. The constants are `scale = 1 / (255 x std)` and `bias = -mean / std` for each channel. For example, the R channel has `0.0171248 = 1 / 58.395` and `-2.1179 = -123.675 / 58.395`. (Roboflow-Exporter `exports/detectors/object_detectors/rfdetr/*.onnx`, untracked output; initializer values checked in the graph)
- The Ultralytics-Exporter writes `normalization_by_precision: {p: none}` only for a precision whose graph input dtype is `uint8` or `int8`. For `uint8`, the override meets `V-pre.normalize-3`. An `int8` graph input has no valid `input.dtype` (`V-common.input-2`). A test uses a `uint8` fixture. No real YOLO26 export triggers it, because every YOLO26 artifact takes float32 input. (Ultralytics-Exporter [`yolo_sidecar.py:391-393`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/yolo_sidecar.py#L391-L393); Ultralytics-Exporter [`tests/test_yolo_sidecar.py:274-284`](https://github.com/domisjustanumber/Ultralytics-Exporter/blob/f52ef687a7a651447ff289d0e40a7856c2b7d50c/tests/test_yolo_sidecar.py#L274-L284); Ultralytics-Exporter `exports/detectors/object_detectors/yolo26/yolo26.yaml:7`, untracked output)
- The rtmlib computation applies the RGB-ordered statistics, mean `(123.675, 116.28, 103.53)` and std `(58.395, 57.12, 57.375)`, to the B, G, R channels of the BGR frame. The RTMPose and RTMW sidecars in skellytracker use it. It is wrong for a model trained on RGB input. For an RTMPose hand model, it moved the keypoints by a median of 1.86, 6.98, 17.15, 3.10 and 12.34 px on five crops. `imagenet` with `color_format: rgb` gave 0.00 px. The RTMW sidecar in skellytracker may have the same defect. It is not measured. See [ADR-0009](../decisions/entries/0009-imagenet-bgr-meaning.md). (the untracked hand models plan of OpenMMLab-Exporter (secondary); the only evidence)
