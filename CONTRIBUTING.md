# Change a spec

This page gives the steps to change any spec of this repository, for a person and for an agent. The
decision is [ADR-S0TT](decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md).

A correction of a typo or a link needs no issue. Open a PR for it.

## Steps

1. **Open an issue when you find the gap.** Search the open issues and PRs for the section first. If one
   asks for the same change, add your evidence there. If not, use the form
   ["Spec change"](https://github.com/domisjustanumber/skellyspecs/issues/new?template=spec-change.yml).
   One issue is one change that can be accepted alone.
2. **Wait for the label `direction-ok` before you open the PR.** The label says that a PR is worth its
   work. It does not accept the wording. The maintainer adds the label, asks a question, or closes the
   issue with the reason. Continue the work in your own repository while you wait.
3. **Open a PR to `main` from a branch of your fork.** The PR holds the change itself:
   - the text of the spec;
   - a decision entry with the status `proposed`;
   - the row or the heading in the changelog of the spec;
   - the test, the vector or the golden file that shows the change
     ([where each spec keeps them](#rules-of-each-spec));
   - the step for [Rule files](README.md#file-format-versions-normative).

   Run `uv run --group golden --group specs pytest`. It must pass. Write `Closes #<issue>` in the PR text.
   CI waits for the maintainer until you have one merged PR in the repository.
4. **The merge is the acceptance.** Only the maintainer merges.
5. **The programs follow.** A program moves its pin to the merged commit and changes its code in the same
   PR ([Change what the code writes](implementer-guide.md#change-what-the-code-writes)). A model or a
   pipeline that needs the change comes after that.

The label `blocked` marks an issue or a PR that waits for another one. A comment names the other one.

An issue, a PR and a fork are public at once. Look for private data before the first push
([Private data](AGENTS.md#8-private-data)).

## Rules of each spec

| Spec | Read before you write the PR |
|---|---|
| `model-sidecars` | [Submit your work](model-sidecars/model-addition-workflow/submit-your-work.md), also for a new model |
| `tracker-pipelines` | [Pipeline contributions](tracker-pipelines/contributions.md), also for a new pipeline file |
| `recording-files` | [Recording files](recording-files/AGENTS.md) and [the conformance test list](recording-files/conformance.md) |
| `certify-reports` | [Certify reports](certify-reports/AGENTS.md) and [the versioning of the format](certify-reports/report-format.md#8-versioning-of-the-format) |

## Work that the maintainer asks for

These steps are for a contributor. A session that works for the maintainer needs no issue and no PR. It
follows the [git rules](AGENTS.md#6-git-rules).
