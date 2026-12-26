# 59Y4 — The sidecar of the palm detector gives the model values from -1 to 1

**Status:** superseded by [30ZA](30ZA-no-sidecar-for-the-hand-models-of-2020.md), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: "Q41-42 yes, 46 yes", to the question of item 1, which was question 42; a session chose item 2; item 2 is to confirm). No absorb document states item 1: it is a value of one sidecar, and that sidecar is not an example yet.

## Decision

1. On 2026-12-25 the user answered yes to this question: "Should the palm detector's sidecar
   feed the model values from -1 to 1, as the 2020 graph does, even though Qualcomm's library
   feeds 0 to 1?" The sidecar of the palm detector of the hand graph of MediaPipe of 2020 thus
   declares a normalization that gives the model input values from -1 to 1.
2. The sidecar format does not change. The range is the
   [normalization](../../pre/normalization.md#behaviour) of that one sidecar. No rule and no
   field are new.

## Reason

- The user decided that the hand models follow the graph of 2020
  ([open work](../open-work.md)). The model of that graph gets values from -1 to 1.
- The decision did not have an entry: the open work held it, and its commit named an entry on
  another subject.

## Consequences

- A parity run of this sidecar against the application of Qualcomm AI Hub Models must give
  that application the same input range. If not, the two sides get different tensors.
- The exporter that writes the sidecar chooses the normalization mode and its values. This
  entry does not give them.

## Evidence

- The palm graph converts the image with the default of its converter, and its comment gives
  the range
  ([`multi_hand_detection_cpu.pbtxt:34-40`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/graphs/hand_tracking/subgraphs/multi_hand_detection_cpu.pbtxt#L34-L40)).
  The default `zero_center = true` is the range from -1 to 1
  ([`tflite_converter_calculator.proto:25-29`](https://github.com/google-ai-edge/mediapipe/blob/b133b0f2004c831c2be004291d3fcf7a378a48f4/mediapipe/calculators/tflite/tflite_converter_calculator.proto#L25-L29)).
- The range from 0 to 1 of the application of Qualcomm AI Hub Models is from the question.
  This session did not read that library.

## Open work

[open-work.md](../open-work.md)
