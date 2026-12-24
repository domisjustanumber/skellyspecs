# 0N3Y — A replay takes boxes from outside a run when the tap names their source

**Status:** absorbed into [`taps.md#fields`](../../taps.md#fields), [`taps.md#behaviour`](../../taps.md#behaviour), [`taps.md#validation-rules`](../../taps.md#validation-rules), [`taps.md#authoring-guidance`](../../taps.md#authoring-guidance), [`timing.md#fields`](../../timing.md#fields), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user).

## Decision

1. `tap.json` of a `boxes` tap can have the key `external_source`: the name of the source of boxes that
   no run made.
2. A replay of such a tap does not compare `upstream_sha256` and the hashes and the EP of the node items.
   It makes each other check.
3. A node item has the new key `external_source`. It is the name for the replayed node, else null. Thus
   the timing header and each tap downstream show the source.
4. A replay refuses a tap that has a node item with an `external_source`.
5. The numbers of the two schemas stay `1`, because the change only adds keys. This replaces the rejected
   alternative "Boxes from a file as the input of a run" of ADR-1N01.

## Reason

- The user wants to test a pose model such as RTMW in isolation. Two sources of boxes are likely: the
  hand-labelled boxes of COCO, and the fixed person detections that mmpose uses for its published scores.
- Before this change, such a replay needed a `tap.json` that said that the detector made the boxes.
- An older skellytracker refuses such a tap, because it has no `upstream_sha256` that agrees.

## Alternatives rejected

- **A new input form for boxes.** A replay already gives boxes to a pose node. A second form adds code
  with no new result.
- **The key for each port type.** Only boxes are needed. The point order of `keypoints` from another
  source has no check.
- **A warning in place of the key in the node item.** A warning is not in the files that a report reads.
