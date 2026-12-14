# T2EZ — This repository takes kit 1.0.0-alpha.0: skills in .agents/skills/ and 19 skipped units

**Status:** accepted, 2026-12-14 (user, in the session of this repository). It stays accepted: the list
of skipped units has no absorb document.

## Decision

This entry changes items 1 and 2 of [ADR-P8EE](P8EE-two-way-kit-sync.md). The other items of P8EE do
not change.

1. **Kit.** The kit is version 1.0.0-alpha.0, commit `2fb52f517e259cf760f337da675a4a651a2b66e3`. Its
   folder is `repo-kit/`.
2. **Skills.** The skills are in `.agents/skills/`. Git does not track `.claude/`.
   [Section 2](../../AGENTS.md#2-skills) of `AGENTS.md` gives the rules.
3. **Skipped units.** `[sync] skip` of `kit.toml` holds 19 units:
   - the five units of the other-systems rule and the two units of the certify tree rule, because
     this repository has no certify self-test;
   - the six units of the UI style system, because it has no UI;
   - six units of the versions and releases, because it has no version of its own
     ([ADR-35EN](35EN-skellyspecs-has-no-version-of-its-own.md)): `AGENTS.md#versions`,
     `towncrier.toml`, `tools/tests/test_release.py`, `.github/workflows/versions.yml` and the skills `add-change-note` and
     `release-version`.
4. **`tools/release.py` stays.** The hook block `local-hooks` runs its `check`. The check passes in a
   repository with no bumpver config. Its test needs `towncrier.toml`, so this repository skips the
   test. The CI of the kit runs it.
5. **Normative documents.** The value `NORMATIVE_DOCS` also names `certify-reports/report-format.md`
   and `certify-reports/failure-text.md`. [ADR-6V2R](6V2R-certify-report-format-in-skellyspecs.md)
   item 8 left this change for the kit.

## Reason

- The old `tools/kit_sync.py` does not find the new kit folder, and its `check` still passes. So this
  repository got no later change of the kit.
- The user approved each group of skipped units and the two normative documents.

## Alternatives rejected

- **Skip `tools/release.py` too.** The block `local-hooks` then calls a file that is not here, and
  each commit fails.

## Open work

See [open-work.md](../open-work.md).
