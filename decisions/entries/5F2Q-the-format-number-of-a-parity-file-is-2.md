# 5F2Q — The format number of a parity file is 2

**Status:** accepted, 2026-12-25 (user: "any deviation from that needs a new version number, wherever it may be"; the coordinating session applied these words to the parity file, and a session chose the text of item 2).

## Decision

The text is in
[Manifest](../../model-sidecars/model-addition-workflow/parity.md#manifest).

1. `parity_format` of `parity.yaml` is 2. The one increase holds the two changes of the branch
   `dom/more-models`: the parity arrays and limits of a model with both roles
   ([ADR-5DVQ](../../model-sidecars/decisions/entries/5DVQ-parity-arrays-for-the-keypoints-of-a-one-stage-model.md))
   and its 100 rows
   ([ADR-90PV](../../model-sidecars/decisions/entries/90PV-parity-rows-of-a-model-with-packed-keypoints.md)).
2. The number increases by one when the keys or the arrays of the reference files change, or
   change their meaning, after a program release read the old number. A checker refuses each
   other value.
3. `tools/parity_check.py` accepts only 2, and its message names the value.
   `tools/make_parity_sample.py` and the example `parity.yaml` have 2.
4. `formats.toml` does not get this format.

## Reason

- The state of the sidecars and pipelines branches counts as a program release, and each
  deviation from it needs a new version number
  ([ADR-18SZ](18SZ-the-sidecars-and-pipelines-branches-count-as-a-program-release.md)). That
  state reads the value 1.
- The number had no rule. Item 2 is the rule of a pre-release of the other formats, for a
  number with one part.

## Consequences

- An exporter with an open bundle writes `parity_format: 2`.
- skellytracker, to do: its model gate reads 2.

## Alternatives rejected

- An entry of `formats.toml` with a SemVer value: a second system for one integer.
