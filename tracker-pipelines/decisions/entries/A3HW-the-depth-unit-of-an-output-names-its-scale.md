# A3HW — Spec change: the-depth-unit-of-an-output-names-its-scale

**Status:** absorbed into [`outputs.md#fields`](../../outputs.md#fields), [`mediapipe_tasks.md#behaviour`](../../nodes/mediapipe_tasks.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, and again on 2026-12-26, when the sidecar value `input_pixel` went. The same answer accepted the depth rule of the sidecar spec ([ADR-VW9V](../../../model-sidecars/decisions/entries/VW9V-depth-of-a-keypoint-in-pixels.md)).

## Decision

- Sections: `pipeline.outputs` and `node.mediapipe_tasks`.
- Depends on: the depth rule of the sidecar spec
  ([ADR-VW9V](../../../model-sidecars/decisions/entries/VW9V-depth-of-a-keypoint-in-pixels.md),
  `proposed`). If the user refuses that entry, this change goes back.
- Change: the text on the `depth_unit` of an output.
  1. [Fields](../../outputs.md#fields): the `depth_unit` of an output is a value of the sidecar
     field, with the meaning of the sidecar spec. The row does not copy the list of the values.
  2. The row says that `pixel` is a pixel of the source image.
  3. [Node: MediaPipe Tasks](../../nodes/mediapipe_tasks.md#behaviour): the node gives `pixel`.
     An `onnx_model` node whose sidecar has `depth_unit: pixel` gives the same unit.
  4. No key, no value of a node and no `V-` rule changes. No vector changes.
- Version: the pipeline spec stays `2.0.0-alpha.3`, because no program release wrote it.

## Reason

- One label has one scale. With the depth rule of ADR-VW9V, a `pixel` depth of an
  `onnx_model` node and of a `mediapipe_tasks` node are in source-image pixels. A consumer
  reads the label and needs no crop width.
- The form of this entry of 2026-12-25 gave an output the second value `input_pixel`. The
  sidecar spec no longer has that value.

## Consequences

- skellytracker, to do: an `onnx_model` output has the `depth_unit` of its sidecar, and no
  output has `input_pixel`.

## Alternatives rejected

- One label with a sentence on the scale of each node: a consumer reads the label.
