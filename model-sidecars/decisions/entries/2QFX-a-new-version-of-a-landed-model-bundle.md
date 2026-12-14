# 2QFX — A new version of a landed `model` bundle is `submitted` again

**Status:** superseded by [S0TT](../../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md), 2026-12-14 (commit to `main`; was accepted, 2026-12-08 (user: rulings of the first test run of the exporter guide)).

## Decision

1. A `model` bundle that is `landed`, with a current version newer than the `answers_version` of
   its latest response, is `submitted` again. This is the rule of skellytracker ADR-P8Q0 for a
   `closed` model bundle, now also for a `landed` one
   ([States](../../model-addition-workflow/hand-over.md#states)).
2. Thus `list` does not mark such a bundle `(can delete)`, and `verify` runs the `spec_commit` and
   version-heading checks on it.
3. A `proposal` bundle does not change: its state follows its entry status.
4. The fields file of `pack` has no `@` in its file name
   ([Pack a version](../../model-addition-workflow/hand-over.md#pack-a-version)).

## Reason

- Item 1: in the first test run of the exporter guide, the re-export of two landed models packed
  `model-yolox-person@openmmlab-exporter` v5 and `model-rtmw-wholebody133@openmmlab-exporter` v7.
  `list` gave "landed (new version) (can delete)". The user can then delete a version that no
  session read. `verify` also skipped two checks on v6 and v8 (found by the `skellyspecs` session
  of the spec work). The skipped checks passed when run by hand.
- Item 4: the session quoted its batch command in the intake. The scan of `pack` read
  `model-<id>@openmmlab-exporter.fields.json` as an email address and refused the pack. The scan
  is a trust boundary, and `tools/check_private_data.py` is a kit file, so the scan does not
  change.

## Evidence

- `tools/tests/test_intake_bundle.py`,
  `test_a_new_version_of_a_landed_model_bundle_is_submitted_again`: it failed before the change of
  `bundles()` in `tools/intake_bundle.py` and passes after it.

## Alternatives rejected

- **Only remove `(can delete)` for a bundle marked `(new version)`.** `verify` then still skips
  its checks.
- **Skip a bundle-ID file name in the scan.** A real email address whose local part starts with
  `model-` must still fail the scan.
