# Z80X — Spec change: the output `keypoints`, and models of one subject with no boxes

**Status:** proposed, 2026-12-27 (a session for DeepLabCut-Exporter; the user agreed to the design).

## Decision

1. The `outputs` block has the new key `keypoints`. It delivers each `keypoints` port with the point
   names, the groups and the edges of the port. It does not make the canonical form.
2. A `bottom_up` keypoint model with no boxes is a one-subject model. It is an instance source with one
   row. The row is present when the node ran, and its `instance_score` is 1.0.
3. The node type stays `onnx_model`. The role of the sidecar already refuses a `boxes` wire for such
   a model (`V-node.onnx_model-2`).

## Reason

- A pipeline for an animal has no key today: `wholebody` needs a group `body` and gives human names,
  and `hands` needs a sided port.
- One general key serves each subject. A key for each kind of animal does not.
- The value 1.0 is the rule of `mediapipe_tasks`, which also has no instance score. A mean of the point
  scores is not an option: the instance score is not a function of the point scores.

## Consequences

- A pipeline with a one-subject model always reports its subject. A consumer must read the point scores to
  know if the subject is in the image.
- FreeMoCap must read the key `keypoints` before it can record such a pipeline.

## Alternatives rejected

- **A group `body` in the schema of the mouse.** The key `wholebody` then accepts the port, but a
  consumer of `wholebody` expects human points.
- **`keypoints` as a list of ports.** No planned pipeline needs two.
