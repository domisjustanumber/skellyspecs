# 1T1X — Spec change: flag-when-count-below

**Status:** absorbed into [`flag_when.md#fields`](../../nodes/flag_when.md#fields), [`flag_when.md#behaviour`](../../nodes/flag_when.md#behaviour), [`flag_when.md#validation-rules`](../../nodes/flag_when.md#validation-rules), [`file.md#behaviour`](../../file.md#behaviour), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-26 (user: "Otherwise yes to R1-6", to the question "R4 - New pipeline building blocks. These are generic now too: […] Do you accept these?", whose table has the row "Run a step only when fewer than a set number of things are tracked"; the question lists this entry; PR: pending). A session wrote the entry on 2026-12-25, and it replaced the user of the entry on 2026-12-26: the hand landmarker of MediaPipe 1.2.2 has the same test.

## Decision

- Section: `node.flag_when`.
- Change: the node can test the number of present rows.
  1. New value `count_below` of `mode`: the test passes when `value` has fewer than `count`
     present rows. A padding row does not count. An empty `value` has no row.
  2. New param `count`: an integer, 1 or more, with no default value. `set_params` cannot
     change it.
  3. `V-node.flag_when-1` also says: the mode `count_below` needs `count`, and the other modes
     have none.
  4. The resolved form of a `flag_when` node has `count` only with the mode `count_below`
     ([File](../../file.md#behaviour) item 8). Thus the `pipeline_sha256` of a file with a
     `flag_when` node of another mode does not change. The first text of this item wrote
     `count: null` for each node, which changed that hash.
  5. Vectors: five cases. The reference module and the reference config have the rule.
- Target spec version: `2.0.0`. The value stays `"2.0.0-alpha.3"`
  ([ADR-18SZ](../../../decisions/entries/18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)).

## Reason

- A pipeline that tracks two or more instances runs its detector only while it tracks fewer
  instances than its maximum, as the hand landmarker of MediaPipe 1.2.2 does. `is_empty` passes
  only with no instance, so a second instance is never found while the first one stays.
- `count_below` with `count: 1` is `is_empty`. The mode `is_empty` stays.

## Evidence

- The hand landmarker of MediaPipe 1.2.2 runs the palm detector, in its stream mode, when the
  list of the hand rectangles of the previous frame has fewer items than its number of hands.
  The test is `input.size() >= min_size_`
  ([`collection_has_min_size_calculator.h:79-81`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/calculators/util/collection_has_min_size_calculator.h#L79-L81)),
  and a true result closes the gate of the detector
  ([`hand_landmarker_graph.cc:273-286`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L273-L286),
  [`:297-304`](https://github.com/google-ai-edge/mediapipe/blob/2c2d4a7454d6358e0d6f0b54e254d231fe4cc78f/mediapipe/tasks/cc/vision/hand_landmarker/hand_landmarker_graph.cc#L297-L304)).
- No MediaPipe run exists. The vector cases come from the section text.

## Consequences

- skellytracker, to do: the mode and the param in its node.
- A stored resolved form of a file with a `flag_when` node of another mode keeps its
  `pipeline_sha256`, so a record tap of such a file replays.

## Alternatives rejected

- A mode with `>=` (the test of the upstream calculator), connected through an inverted flag:
  the input `run_if` has no inverted form.
- `count` with the default 1: the mode would then repeat `is_empty` with no visible value.
