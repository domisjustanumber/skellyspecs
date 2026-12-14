# S0TT — Spec changes and models come as GitHub issues and PRs

**Status:** accepted, 2026-12-14 (user: "yes, make the fork workflow the first stage", and yes to the
build of it in this repository). It stays accepted: the model addition workflow and the exporter guide are
not absorb documents.

## Decision

1. **Issues and PRs replace the hand-over folder.** A spec change starts as an issue and lands with a PR to
   `domisjustanumber/skellyspecs`. A model lands with a PR to `domisjustanumber/skellytracker`. No new
   bundle goes to `intakes/`.
   [Submit your work](../../model-sidecars/model-addition-workflow/submit-your-work.md) gives the steps.
2. **The issue comes first.** The contributor opens it when it finds the gap. One issue is one contract
   unit. The label `direction-ok` says that a PR is worth its work. It does not accept the wording.
3. **The PR holds the change itself**: the text, the changelog row, the reference module, the vectors, the
   changed examples and the entry with the status `proposed`. The merge is the acceptance. The last commit
   before the merge sets `accepted`.
4. **The bundle is a local draft.** Its layout and its fields file stay, because `fill` and
   `pack --dry-run` read them. `list`, `verify`, `record` and the real `pack` are for the old bundles only.
5. **Clones only for the checks and the PRs.** A contributor makes a clone of each repository for the local
   checks and the PRs. Reading the spec and building an exporter need none.
6. **No section owner.** Each contributor can change each section. The issue search prevents two changes
   for one gap.
7. **The intake goes in the model PR.** A model becomes a reference example only when it covers something
   that no other example covers.
8. **Safety.** The code of a contributor runs in CI only on a machine that GitHub hosts, with no secret and
   a read-only token. The maintainer reads the diff first, and then approves the run. The maintainer runs the
   code on a developer system only after
   [Patch review](../../model-sidecars/model-addition-workflow/hand-over.md#patch-review).
9. **Landed.** A spec change is landed when its commit is on `main` of `skellyspecs`. The pin of
   skellytracker follows and does not change the state. A model is landed when its PR is merged.
10. **The old records stay.** The folders in `model-sidecars/proposals/` do not change.

This entry supersedes these entries of the sidecar log:

- [ADR-2QFX](../../model-sidecars/decisions/entries/2QFX-a-new-version-of-a-landed-model-bundle.md).
  [Pack a version](../../model-sidecars/model-addition-workflow/hand-over.md#pack-a-version) keeps its rule
  on the `@` in the name of a fields file.
- [ADR-K9X5](../../model-sidecars/decisions/entries/K9X5-landed-means-the-spec-commit-on-main.md). Item 9
  keeps its rule.

It also replaces these parts. Each other rule of their entries stays:

- item 6 of [ADR-7MDK](7MDK-exporters-read-and-install-from-github.md);
- in [ADR-71ZK](71ZK-step-split-between-skellyspecs-and-skellytracker.md), the hand-over folder of item 1,
  the bundle steps of items 3 and 4, and the record in item 5.

## Reason

- A bundle needed a folder on the computer of the maintainer. Another person could not give one.
- The user asked for a workflow in which a developer works from forks, builds an exporter, and then opens
  PRs and issues. It needs no new service, so it is the first stage.
- A PR has the review, the history and the state that the responses and the bundle versions copied.

## Evidence

- `tools/tests/test_intake_bundle.py`, `test_each_contributor_can_change_a_section_that_another_one_changed`:
  it failed before the owner check left `tools/intake_bundle.py`, and it passes after.
- Read on 2026-12-14 from the GitHub API: the two repositories have no Actions secret, no runner of their
  own and a default token with read permission. No workflow uses `pull_request_target`. The approval policy
  for a fork is `first_time_contributors`.

## Consequences

- Item 8 needs the approval policy "all outside contributors" in the two repositories. The user sets it.
- The workflows of skellytracker run only for a PR to `main` or `development`. A model PR to the branch
  `dom/sidecars-pipelines-jpegs` starts no CI until skellytracker changes the filter.
- CI does not check a model: it loads no ONNX file and runs no parity. The maintainer checks these by hand.
- skellytracker needs its own entry. This one changes the process of its ADR-ZXD7, ADR-AD33 item 1 and
  ADR-6J8E item 2.

## Alternatives rejected

- **The full intake with CI checks of each model first.** It needs more work before the first contributor
  can send a PR. It is a later stage.
- **An issue that holds the full proposal, with no PR.** The maintainer would then write each change.
- **Labels for the sections.** An outside contributor cannot set a label. A search for the section ID finds
  the issue.

## Open work

[open-work.md](../open-work.md)
