# T52S — A contributor can check a sidecar with the `model_spec` loader of skellytracker

**Status:** accepted, 2026-12-08 (user).

## Decision

1. A contributor can run `load_sidecar` of `skellytracker/core/model_spec/loader.py`, with
   `check_sidecar` of `skellytracker/core/model_spec/rules.py`, to check a sidecar. The contributor
   runs it at one skellytracker commit, and writes that commit as the "skellytracker commit of the
   package" ([ADR-TS5F](../../../decisions/entries/TS5F-two-commit-fields-skellyspecs-and-skellytracker.md))
   and in the column "How checked" of the checklist.
2. These functions do not check each rule. `implemented_by` and `status` in the front matter of
   each section give the package checks. The contributor walks each other rule by hand, or with the
   checks of the exporter.
3. The old loader `skellytracker/core/sidecar/` stays forbidden for a check. It rejects
   `schema_version: "2.0.0"`.

The text is in [Validation](../../model-addition-workflow/validation-and-publishing.md#validation)
and in the validation checklist of
[`model-intake.md`](../../templates/model-intake.md#validation-checklist).

## Reason

- The first test run of the exporter guide found the gap (gap 22 of
  [exporter-guide/decisions/open-work.md](../../../exporter-guide/decisions/open-work.md)). The
  template named only the old loader. "Validation" forbade each skellytracker `load_sidecar`. The
  new loader implements `"2.0.0"` (`IMPLEMENTED_SCHEMA_VERSIONS` of
  `skellytracker/core/model_spec/versioning.py`), so the reason of the ban does not apply to it.
- The commit of item 1 makes the check repeatable. The package changes in the implementation stage.

## Alternatives rejected

- **Keep the ban, and walk each rule by hand.** A package check that already exists and loads
  2.0.0 then stays unused, and a check by hand misses more.
