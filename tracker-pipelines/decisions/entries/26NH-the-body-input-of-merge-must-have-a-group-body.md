# 26NH — The input `body` of `merge` must have a group `body`

**Status:** absorbed into [`merge.md#fields`](../../nodes/merge.md#fields), [`merge.md#validation-rules`](../../nodes/merge.md#validation-rules), 2026-12-23 (absorb at landing). It was accepted on 2026-12-23 (user: the owner approved the change of the review of 2026-12-23).

## Decision

1. The connected `body` of a `merge` node must have a group `body`. The new rule is
   `V-node.merge-10`. The host checks it at load.

## Reason

- With a hand model or a face model on `body`, the load gave no error. Behaviour step 2 then filled
  the group `body` of the output with missing points on each frame, and the points of the model were
  not in the output when the layout did not name their group.

## Consequences

- An implementation needs the new load check. A pipeline file that breaks the rule was not useful.

## Alternatives rejected

- **A warning.** No pipeline needs a `merge` with no body points: `first_of` and the parts cover the
  other uses.
