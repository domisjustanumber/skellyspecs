---
id: post.unprojection
title: Unprojection
kind: postprocessor
selectors: [role=object_detector, role=keypoint_detector]
implemented_by:
  validate: skellytracker/core/model_spec/rules/__init__.py::check_sidecar
  decode: skellytracker/core/detectors/processing/post/unprojection.py::unproject_points
external_impl:
  - OpenMMLab-Exporter: onnx_runtime/unprojection.py::unproject_points
  - OpenMMLab-Exporter: onnx_runtime/unprojection.py::unproject_boxes
tests:
  - skellytracker/tests/test_object_detection_decode.py
  - skellytracker/tests/sidecar/test_rtmpose_body_sidecar.py
  - skellytracker/tests/model_spec/test_model_validation.py
  - skellytracker/tests/processing/test_postprocess.py
vectors: vectors/post.unprojection.yaml
status: {spec: stable, validate: implemented, decode: implemented}
---

# Unprojection

## Behaviour

Decoded box and keypoint coordinates are always in the input image of the model, with a **top-left origin**. In this origin, `x` grows to the right and `y` grows down. The host unprojects the coordinates to the source image. A sidecar cannot override the origin. The pixel centres follow the resize method ([Pixel centres](../pre/interpolation.md#pixel-centres)). For `letterbox` and `stretch`, `x = 0` is the left edge of pixel 0. For `fit` and `affine_crop`, `x = 0` is the centre of pixel 0. No step of the unprojection adds or removes a `0.5` offset. The source coordinates keep the convention of the method. The host does not convert a box between the two conventions, also when an `affine_crop` model gets the box of a detector.

The host first converts the decoded coordinates to **model-input pixels**. The value of `box_space` or `coordinate_space` sets the conversion. Packed keypoints use `box_space` ([`packed_keypoints`](keypoint/bottom-up.md#packed_keypoints-bottom-up-packed-rows); skellytracker ADR-90CE):

- `normalized_01`: the host multiplies `x` by the model input width and `y` by the model input height.
- `normalized_11`: the host maps `[-1, 1]` to `[0, width]` for the horizontal axis and to `[0, height]` for the vertical axis.

Then the host maps the coordinates back to the source image. This list gives the mapping for each resize method:

- `letterbox`: [Letterbox resize](../pre/resize-letterbox.md#inverse)
- `stretch`: [Stretch resize](../pre/resize-stretch.md#inverse)
- `fit`: [Fit resize](../pre/resize-fit.md#inverse)
- `none`: [No resize](../pre/resize-none.md#inverse)
- `affine_crop`: [Affine crop](../pre/resize-affine-crop.md#inverse)

The two steps change `x` and `y`. [Depth](keypoint/schema.md#depth) gives what they do to `z` of a keypoint.

## Implementer guidance

- The reference decoder of OpenMMLab-Exporter applies the exact letterbox inverse.
  - It computes `(x - left) * (src_w / new_w)` and `(y - top) * (src_h / new_h)` with the rounded `new_w` and `new_h`. Then it clips to `[0, src_w]` and `[0, src_h]` when `clamp_boxes` is true. (OpenMMLab-Exporter [`onnx_runtime/decode_nms.py:161-173`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d2e68d27d2da0a4f22ddd19449df5601dcac87cc/onnx_runtime/decode_nms.py#L161-L173))
  - Test 1: a 640x480 source letterboxed to 320x240 at `top_left` scales the boxes by 2 and clamps them. The box `[300, 200, 400, 300]` gives `[600, 400, 640, 480]`. (OpenMMLab-Exporter [`tests/test_decode_nms.py:86-91`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d2e68d27d2da0a4f22ddd19449df5601dcac87cc/tests/test_decode_nms.py#L86-L91))
  - Test 2: a 200x100 source with `left` 0, `top` 16 and the new size 64x32 maps the box `(10, 26, 30, 46)` to `(31.25, 31.25, 93.75, 93.75)`. (OpenMMLab-Exporter [`tests/test_decode_nms.py:94-98`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d2e68d27d2da0a4f22ddd19449df5601dcac87cc/tests/test_decode_nms.py#L94-L98))
- Ultralytics `scale_boxes` and `scale_coords` (the path with `ratio_pad=None`) invert the letterbox as `(x - pad) / gain`.
  - The gain is `new / src` for each axis, from the rounded new size. The pad is `round((T - new) / 2 - 0.1)`. Then `scale_boxes` clips the boxes to the source image. This is the letterbox inverse of the spec with `clamp_boxes`. (`ultralytics` 8.4.184 `utils/ops.py:151-170, 648-664`, installed in the Ultralytics-Exporter `.venv`, not in git)
  - `scale_coords` clips the keypoints to the source image after the pad and the gain: `x` to `[0, w]` and `y` to `[0, h]` (`clip_coords`). `clamp_boxes` does not clamp a keypoint. For the keypoints, `scale_coords` is the letterbox inverse of the spec with `keypoint.decode.clamp_keypoints: true` ([Decoded keypoints](keypoint/schema.md#decoded-keypoints)). (ultralytics [`ultralytics/models/yolo/pose/predict.py:62-64`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/models/yolo/pose/predict.py#L62-L64), [`ultralytics/utils/ops.py:839-845`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L839-L845), [`ultralytics/utils/ops.py:322-326`](https://github.com/ultralytics/ultralytics/blob/f6f72e65c430e546eda64f0ba02f9ebfeca89905/ultralytics/utils/ops.py#L322-L326))
- Roboflow-Exporter unprojects the RF-DETR boxes in one step.
  - It converts the normalized `cxcywh` boxes to `xyxy`. It multiplies them by `[w, h, w, h]` of the original image and clips them to `[0, scale]`. Then it derives `xywh` from the clipped corners. (Roboflow-Exporter [`rf_detr/coco_format.py:130-137`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/16852ca3f7e63e61fda1086ecf07491dc788581a/rf_detr/coco_format.py#L130-L137))
  - For `stretch`, this equals the two steps of the spec (`normalized_01` times the target size, then times `src / target`), because the target size cancels. A test maps the box `[0.5, 0.5, 1, 1]` on a 100x100 image to `[0, 0, 100, 100]`. (Roboflow-Exporter [`tests/test_onnx_runtime.py:203-216`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/16852ca3f7e63e61fda1086ecf07491dc788581a/tests/test_onnx_runtime.py#L203-L216))
  - The decoder takes the original size as `(width, height)`, but `target_size` is `[height, width]`. The tests use only the square size 100x100, so a swapped tuple would pass them. The accuracy run passes `(image.width, image.height)`. (Roboflow-Exporter [`onnx_runtime/convert_rf_detr_coco.py:127-149`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/convert_rf_detr_coco.py#L127-L149), [`onnx_runtime/convert_rf_detr_coco.py:168`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/convert_rf_detr_coco.py#L168), [`onnx_runtime/convert_rf_detr_coco.py:177`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/onnx_runtime/convert_rf_detr_coco.py#L177) and [`tests/test_onnx_runtime.py:208`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/tests/test_onnx_runtime.py#L208), [`tests/test_onnx_runtime.py:225`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/tests/test_onnx_runtime.py#L225), [`tests/test_onnx_runtime.py:238`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/d0559b9c95a9ba9922045e2bc5aeae9fb596a6b1/tests/test_onnx_runtime.py#L238); Roboflow-Exporter [`pipeline/accuracy.py:190`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/4ae67c0f99a45a81a0e788e6abbda82db7811e32/pipeline/accuracy.py#L190))
  - skellytracker inverts `stretch` from the target size and the source size. (skellytracker `skellytracker/core/detectors/processing/pre/resize_stretch.py` (`inverse_points`))
- OpenMMLab-Exporter, Roboflow-Exporter and Ultralytics clamp the boxes to the source image with the bounds of the spec, `[0, W]` and `[0, H]` ([Selection behaviour](object/decode.md#selection-behaviour); skellytracker ADR-17KN).
  - OpenMMLab-Exporter clips to `[0, src_w]` and `[0, src_h]`. (OpenMMLab-Exporter [`onnx_runtime/decode_nms.py:169-171`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/d2e68d27d2da0a4f22ddd19449df5601dcac87cc/onnx_runtime/decode_nms.py#L169-L171))
  - Roboflow-Exporter clips to `[0, scale]` of the original image. (Roboflow-Exporter [`rf_detr/coco_format.py:133`](https://github.com/domisjustanumber/Roboflow-Exporter/blob/16852ca3f7e63e61fda1086ecf07491dc788581a/rf_detr/coco_format.py#L133))
  - Ultralytics clips to the source image after the inverse (`clip_boxes`). (`ultralytics` 8.4.184 `utils/ops.py:151-170`, installed, not in git)
- Decoded coordinates can fall outside the model canvas. The host clamps the boxes after the unprojection when `clamp_boxes` is `true`, and the keypoints when `keypoint.decode.clamp_keypoints` is `true` ([Selection behaviour](object/decode.md#selection-behaviour); [Decoded keypoints](keypoint/schema.md#decoded-keypoints)).
  - YOLO26 boxes and keypoints are in pixels of the 640 canvas. The head multiplies the box coordinates by the strides. The keypoints are `(xy + anchor) * stride`. (`ultralytics` 8.4.184 `nn/modules/head.py:226, 772-777`, installed, not in git)
- Qualcomm-Exporter unprojects with `x_src = (x - pad_x) / scale`.
  - The scale is `min(T_w / src_w, T_h / src_h)` without rounding. The pad is `(T - n) // 2`. This mirrors `denormalize_coordinates` of `qai_hub_models`, which also cuts the result to an integer. The letterbox inverse of the spec uses the rounded size. (Qualcomm-Exporter [`qai_datasets.py:152-181`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/qai_datasets.py#L152-L181); `qai_hub_models` 0.64.0 `utils/image_processing.py:499-538`, installed, not in git)
  - Example: a 427x640 source in a 128x128 canvas gives `n_w = 85`, `left = 21` and a content right edge at canvas x 106. The Qualcomm-Exporter formula gives 425. The spec formula gives 427. (hand calculation)
  - The Qualcomm-Exporter test (100x50 into 64x64, exact sizes 64x32, pad `(0, 16)`) cannot tell the two formulas apart. (Qualcomm-Exporter [`tests/test_qai_datasets.py:55-64`](https://github.com/domisjustanumber/Qualcomm-Exporter/blob/4ca45868431b67350c3c7ed900d5b3ff9f409905/tests/test_qai_datasets.py#L55-L64))
- The OpenMMLab-Exporter host has the Inverse of each resize method of the spec, for points and for boxes. (OpenMMLab-Exporter [`onnx_runtime/unprojection.py:55`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/dd8a72d9730aea0cfff088da7f7b034f6d4717d2/onnx_runtime/unprojection.py#L55), [`onnx_runtime/unprojection.py:250-262`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/dd8a72d9730aea0cfff088da7f7b034f6d4717d2/onnx_runtime/unprojection.py#L250-L262))
  - Its `NmsDecoder` takes each `box_format` and each `box_space` of the spec. (OpenMMLab-Exporter [`onnx_runtime/decode_nms.py:77-78`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/dd8a72d9730aea0cfff088da7f7b034f6d4717d2/onnx_runtime/decode_nms.py#L77-L78), [`onnx_runtime/decode_nms.py:157-188`](https://github.com/domisjustanumber/OpenMMLab-Exporter/blob/dd8a72d9730aea0cfff088da7f7b034f6d4717d2/onnx_runtime/decode_nms.py#L157-L188))
- The plans for the MediaPipe hand crops use a rotated crop with `cv2.getAffineTransform`, and they invert it with `cv2.invertAffineTransform(M)`.
  - The spec supports this crop: the ROI of `affine_crop` has a rotation, and the [Inverse](../pre/resize-affine-crop.md#inverse) applies the inverse of `M`. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))
  - The plan lists a round-trip test (crop, then inverse, below 1e-3 px). MediaPipe-Exporter has only the plan and no code, so the test does not exist yet. (the untracked hand pipeline plan of MediaPipe-Exporter (secondary))

## Authoring guidance

No exporter evidence yet.
