# 3TM0 — Spec change: smooth-keypoints-nan-box-size-and-depth-units-of-the-input

**Status:** absorbed into [`smooth_keypoints.md#behaviour`](../../nodes/smooth_keypoints.md#behaviour), [`smooth_keypoints.md#validation-rules`](../../nodes/smooth_keypoints.md#validation-rules), 2026-12-29 (absorb at landing; PR: pending). It was accepted on 2026-12-29 (session, from a review of the host code of [ADR-Z1QA](Z1QA-smooth-keypoints-speed-options-and-depth.md); PR: pending). A session wrote the entry on 2026-12-29. The user did not see the two items. They correct item 3 and the depth unit of item 8 of ADR-Z1QA, which the user did not confirm ([open-work.md](../open-work.md)).

## Decision

- Sections: `node.smooth_keypoints`.
- Change: two corrections of [ADR-Z1QA](Z1QA-smooth-keypoints-speed-options-and-depth.md). Each
  other rule of that entry stays.
  1. Item 3 of ADR-Z1QA has a fourth case. With `filter.speed_unit: box`, a row also has no box
     size when its row of `boxes` is present and `size` is NaN. `size` is NaN when the `w` or the
     `h` of the box is NaN. For a `detected` point with an estimate, the output is then the
     input, and `est` and `d` keep their values.
  2. `V-node.smooth_keypoints-6` of item 8 reads: with `filter_z: true`, the input has the
     `geometry` `3d`, and each depth unit of the z of the input is `pixel`. The z of a point has
     the depth unit of the inference node that gave it. A glue node that copies a z does not
     change its unit.
  3. The reference module has item 1. The vector file has one new case: a present row with a
     NaN box size. The 35 cases of before keep their results.
- Version: the pipeline spec stays `2.0.0-alpha.3`.

## Reason

- Item 1: a present row with a NaN size was none of the three cases of ADR-Z1QA. The four lines
  of step 7 then gave NaN for the output, for `est` and for `d`. `d` kept the NaN, so each
  second output of the point was NaN until a reset.
- Item 1: a box with a NaN size has no size, as a row that is not present. The padding row of
  `boxes` has NaN values.
- Item 2: the pipeline spec gives a depth unit to an output, not to a group. `merge` and
  `assign_keypoints` copy the z of a point of a second input into a group of the first input.
  The rule of ADR-Z1QA had no reading for such a group.
- Item 2: the reason of the rule is the unit of each z that the filter reads, because the params
  are in pixels.

## Consequences

- skellytracker already reads a NaN size as no box size. It must check
  `V-node.smooth_keypoints-6` from each depth unit that the input can hold.
- The `depth_unit` of the output schema is one value ([Outputs](../../outputs.md#fields)). The
  spec does not say what it is for an output whose z has two depth units. This entry does not
  decide that.

## Evidence

- The reference module of before this change gives NaN at 2000 ms and at 4000 ms for the new
  case `speed-unit-box-present-row-with-a-nan-box-size-gives-its-input`
  (`reference/node_smooth_keypoints.py`, `step_point`).
- The new case has the frames and the params of the case
  `speed-unit-box-row-with-no-box-size-gives-its-input`, and its expected values are those of
  that case. The script of ADR-Z1QA computed them from the Behaviour text, with no import of
  the reference module
  ([The options of `smooth_keypoints`](../evidence/smooth-keypoints-options.md)).
  `tools/make_vectors.py land` compared them with the reference module of this change, one
  time on 2026-12-29: `land: no problems`.
- The node sections say that `merge` and `assign_keypoints` copy the z of a point
  ([Merge](../../nodes/merge.md#behaviour) steps 4 and 6;
  [Assign keypoints](../../nodes/assign_keypoints.md#behaviour) steps 4 and 6). No node section
  changes the unit of a z.

## Alternatives rejected

- Refuse a present box with a NaN size at run: the node refuses no value of an input port at
  run, and NaN is the padding value of a box.
- Keep "each group of the input": no text of the spec gives a group a depth unit.
