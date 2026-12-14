# K7FR — The guide uses the layout of kit 1.0.0, and an exporter skips four groups of kit units

**Status:** accepted, 2026-12-14 (user: "update the exporter guide to the new kit layout", and "The exporter should
not be referencing local checkouts"; an agent wrote the skip proposal). It stays accepted: the guide is not an absorb document.

## Decision

This entry adds to [ADR-Z9SG](Z9SG-phase-1-and-the-kit-from-the-first-test-run.md). Item 2 replaces
item 2 of it, and the words "the kit checkout" of its item 1. Each other rule of it stays.

1. **Layout.** The guide describes the kit with the folder `repo-kit/` (kit version 1.0.0-alpha.0 or
   later) and the skills in `.agents/skills/`. It does not describe an older kit.
2. **From GitHub.** The exporter takes the kit from GitHub, at the kit commit, and needs no local
   copy of the kit repository. [Step 5](../../phases/phase-1-bootstrap.md#steps) gives the commands.
   `repo-kit/module` goes into `research/` before `repo-kit/research`.
3. **Skipped units.** [Skipped units](../../scaffold/kit-values.md#skipped-units) proposes that an
   exporter skips the units for other systems, the certify tree rule, the UI style, and the versions
   and releases. The user approves the list in step 4 of each run. The agent removes the skipped
   units before the first pull.
4. **Pull.** `url` in `[sync]` of `kit.toml` names the repository that has the kit. Each pull names
   the kit commit.

## Reason

- Item 1: kit 1.0.0 moved its folder and its skills.
- Item 2: the `tar` of Windows has no option that keeps a file that is already there. With this
  order, no option is necessary.
- Item 3: the copy brings the files of all units, also of the skipped ones. Their placeholders then
  stay, and gate 1 fails. `tools/release.py` refuses a repository that is not in the freemocap
  organization.
- Item 4: the default `url` is freemocap/project, which has no kit. A pull with no commit takes the
  default branch, not the approved commit.

## Evidence

- A trial of the kit part of steps 5 to 7 on 2026-12-14, on Windows, in an empty repository with kit
  commit `a297c201c935527c6920b44edcd7bd6a0ca64a0d` and the four groups skipped. The pull took 64
  units, and the placeholder search found nothing. `pytest tools/tests` gave 326 passed and 4
  skipped. Each other check of the kit procedure that the trial ran passed, also the commit hooks.
- That trial copied the files from a local checkout. A second trial on the same day used only GitHub,
  with the commands of step 5. `diff -r` found no difference between the 76 files of the two
  copies, with GNU tar and with the `tar` of Windows. The pull with `url` and the kit commit then
  took all 82 units, with no unit skipped.
- The trial did not install skellytracker, and it did not run the pre-push hook.
- OpenMMLab-Exporter skips the units for other systems with kit `2b1119b`.

## Alternatives rejected

- **Take all units.** An agent then needs values for a self-test and a UI that an exporter does not
  have.
