# 1YZ5 — The resolved export of a pipeline loads again, and a number is finite

**Status:** absorbed into [`file.md#behaviour`](../../file.md#behaviour), [`graph.md#validation-rules`](../../graph.md#validation-rules), [`redetect_trigger.md#fields`](../../nodes/redetect_trigger.md#fields), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user: the owner approved the change of the review of 2026-12-23).

## Decision

1. A host loads the resolved form of a pipeline. The resolved form of a config that was loaded from a resolved
   form is that same form.
2. A param that does not apply is absent from the resolved form. It is not null.
3. Each check of `fitness_checks` has its own params model with its real defaults:
   `MinKeypointScoreCheck`, `KeypointsWithinBboxRatioCheck`, `BboxAreaCollapseCheck` and
   `BoxMissingCheck`. The field `check` is the discriminator. A null value of a field is refused.
4. The rule `V-node.redetect_trigger-1` is removed, because an item cannot hold a field of another
   check. `V-pipeline.graph-7` refuses such a field.
5. `mediapipe_tasks` keeps one params model. Its dump leaves out `size` when the variant is not `body`.
   The rule `V-node.mediapipe_tasks-2` stays.
6. Each number of a config must be finite. NaN and infinity are errors (`V-pipeline.graph-7`).

Items 1, 3 and 6 are the change that the review describes. Item 4 is a choice of the session that landed the
change, as [ADR-HB6X](HB6X-param-forms-of-the-glue-nodes.md) did for the filter groups. Item 5 keeps
the top-level `properties` of `params_schema`, which the pipeline editor of freemocap reads.

## Reason

- The resolved form of 5 of the 7 example pipelines did not load. The dump wrote `threshold: null` in
  each other check, and `size: heavy` for each MediaPipe variant. The rules of these two nodes refused
  a field that is present, also with its default.
- The old model gave the defaults of a check only in a text, so a list of the params could not show
  them.
- `keypoint_margin: .nan` loaded, and each comparison with it was then false.

## Consequences

- `pipeline.schema.json` changes: `fitness_checks.items` is a `oneOf` of four models with the
  discriminator `check`.
- `pipeline_sha256` and `upstream_sha256` change for a pipeline with a fitness check, or with a
  `mediapipe_tasks` node of a variant that is not `body`. A tap recorded before this change does not match such a pipeline.

## Alternatives rejected

- **The load accepts a foreign field with its default.** A person who writes `size` for a hand model
  then gets no error.
- **One params model for each MediaPipe variant.** The union has no top-level `properties`.
