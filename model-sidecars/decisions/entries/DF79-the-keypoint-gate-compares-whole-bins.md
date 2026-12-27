# DF79 — Workflow change: the keypoint gate compares whole bins

**Status:** absorbed into [`parity.md#the-gate-on-the-reference-files`](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files), 2026-12-26 (user; PR: pending). It was accepted on 2026-12-25 (user: the question of the whole bins; a session chose the float64 inverse and the rounding of item 2). On 2026-12-26 the user accepted the float64 inverse, the rounding, and the failure of a result that is more than 0.01 from an integer, which [ADR-2GS8](2GS8-texts-of-three-workflow-entries-until-the-user-decides.md) added (user: "Otherwise yes to R1-6", to the question "R2 - How a model proves it matches the original. This covers how small differences are recorded, how the proof files are laid out, and the two-part hand test you've already seen, written so it works for any chain of models. One wording fix is still needed: the text covers a wrong setting that won't load, but not one that loads and is then refused when it runs. Do you accept these, with that fix?"; the question lists this entry and ADR-2GS8; PR: pending). [open-work.md](../open-work.md) holds the request of an exporter.

## Decision

The text is in
[The gate on the reference files](../../model-addition-workflow/parity.md#the-gate-on-the-reference-files).

1. The final check of a `keypoint_detector` compares the bin index of the two sides on each
   axis of the SimCC output, as integers.
2. The package has the bin index of its decode. A stored final value is in source pixels: the
   reviewer applies the exact inverse of the unprojection of the person and of the coordinate
   rule of the SimCC decode, in float64, and rounds the result to the nearest index.
3. A keypoint is an outlier when the two indices differ by more than `bins` on an axis, or when
   only one side gives it.
4. `final_limit` of a `keypoint_detector` and the rule on the median of the fraction of
   outliers do not change.
5. No tool of `tools/` changes: no tool applies this gate.

## Reason

- The old text compared a distance in the model-input space of the person. A value that goes
  to source pixels and back is not exact in float. A difference of exactly `bins` then became
  an outlier.

## Evidence

- Secondary, from a trial of an OpenMMLab-Exporter session, which is not committed there yet:
  through source pixels and back, a difference of exactly 1 bin becomes up to 1.004. With the
  float comparison 9 of 14 files fail, and with whole bins 0 of 14 fail. A run with wrong crops
  and a run with swapped colours still fail: the fraction of outliers is 0.29 or more.

## Consequences

- skellytracker, to do: the integer comparison in its model gate.
- An exporter that checks its own files with this gate uses the same comparison.

## Alternatives rejected

- A small float margin on the distance: a second number with no measurement, and a difference
  of `bins` plus the margin has the same problem.
