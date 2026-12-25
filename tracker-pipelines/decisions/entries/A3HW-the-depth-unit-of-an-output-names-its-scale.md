# A3HW — Spec change: the-depth-unit-of-an-output-names-its-scale

**Status:** proposed, 2026-12-25 (skellyspecs session, after a review; no issue).

## Decision

- Sections: `pipeline.outputs` and `node.mediapipe_tasks`.
- Depends on: the depth unit `input_pixel` of the sidecar spec
  ([ADR-VW9V](../../../model-sidecars/decisions/entries/VW9V-depth-of-a-keypoint-in-pixels.md),
  `proposed`). If the user refuses that entry, this change goes back.
- Change: the text on the `depth_unit` of an output.
  1. [Fields](../../outputs.md#fields): the `depth_unit` of an output is a value of the sidecar
     field, with the meaning of the sidecar spec. The row does not copy the list of the values.
  2. The row says that `pixel` is a pixel of the source image, and that `input_pixel` is a
     pixel of the input of the model that gave `z`. An output does not hold the size of that
     input or of the crop.
  3. [Node: MediaPipe Tasks](../../nodes/mediapipe_tasks.md#behaviour): the node gives `pixel`.
     The text no longer says that the sidecar spec describes this `z` for a landmark model.
  4. No key, no value of a node and no `V-` rule changes. No vector changes.
- Target spec version: `2.0.0`.

## Reason

- After ADR-VW9V, the one label `pixel` had two scales: model-input pixels for an `onnx_model`
  node, and source-image pixels for a `mediapipe_tasks` node. A consumer that reads source
  pixels for a crop of 100 px and a model input of 256 px has a `z` that is 2.56 times too
  large, and the output holds no crop width to correct it.

## Consequences

- skellytracker, to do: an `onnx_model` output has the `depth_unit` of its sidecar.
- A consumer cannot convert an `input_pixel` depth to the scale of the source image.

## Alternatives rejected

- One label with a sentence on the scale of each node: a consumer reads the label.
- A conversion in the node: it is not the graph of the measured weights (ADR-VW9V).

## Before acceptance

- The user must accept or refuse the change.
