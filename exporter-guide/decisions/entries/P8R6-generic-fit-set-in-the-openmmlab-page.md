# P8R6 — The OpenMMLab page names the generic fit set of a score map

**Status:** proposed, 2026-12-25 (skellyspecs session; follows a change of the sidecar spec).

## Decision

[OpenMMLab](../../libraries/openmmlab.md) names the labelled set of the fit as the fit procedure
does: a dataset of the landmark schema of the model, or a mapped dataset. It no longer names only
`COCO_WholeBody`.

## Reason

The fit procedure of the sidecar spec applies to each landmark schema
([ADR-741C](../../../model-sidecars/decisions/entries/741C-score-map-fit-generic-set.md),
`proposed`). The guide still named one schema.

## Before acceptance

- The user must accept or refuse the change.
- This entry follows ADR-741C. If the user refuses that entry, this change goes back.
