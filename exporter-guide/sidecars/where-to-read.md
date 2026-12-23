# Where to read the spec

These steps apply in an exporter repo. Do them before each sidecar task. To read and to
build, you need no local copy of `skellyspecs` or skellytracker ([ADR-7MDK](../../decisions/entries/7MDK-exporters-read-and-install-from-github.md)).

| Repository | Branch | Use |
|---|---|---|
| [`skellyspecs`](https://github.com/domisjustanumber/skellyspecs) | `main` | Read the spec, this guide, the workflow, the templates and the skills. |
| [skellytracker](https://github.com/domisjustanumber/skellytracker) | `dom/sidecars-pipelines-jpegs` ([The branch](../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-branch)) | Install the package. Read the package code. |

1. **The skellytracker commit.** Use the commit of your pass
   ([Run the skellytracker tools](README.md#run-the-skellytracker-tools)). Before your first pass,
   take the newest commit of the branch:
   `git ls-remote https://github.com/domisjustanumber/skellytracker refs/heads/dom/sidecars-pipelines-jpegs`.
2. **The `skellyspecs` commit.** skellytracker pins it. It is the `commit` of `[tool.skellyspecs]` in
   `https://raw.githubusercontent.com/domisjustanumber/skellytracker/<skellytracker commit>/pyproject.toml`.
   Before you read another commit, do the comparison of "One pin for a pass" in
   [Run the skellytracker tools](README.md#run-the-skellytracker-tools).
3. **Read at the commit.** Do not read the spec at a branch. A branch moves during your work. The
   page of a file is `https://github.com/domisjustanumber/skellyspecs/blob/<commit>/<path>`.
   The relative links resolve there. The plain text of a file is
   `https://raw.githubusercontent.com/domisjustanumber/skellyspecs/<commit>/<path>`. The addresses of
   skellytracker have the same form.
4. Write the two commits in the header of the intake or the proposal
   ([The commit of the spec text](../../model-sidecars/model-addition-workflow/reading-the-spec.md#the-commit-of-the-spec-text)).

**Stop** and ask the user when an address or a commit does not exist. Do not use a local copy in its
place. A change of one of the two repositories is a PR
([Submit your work](../../model-sidecars/model-addition-workflow/submit-your-work.md)).

## Files, path bases and links

Moved to
[model-addition-workflow/reading-the-spec.md](../../model-sidecars/model-addition-workflow/reading-the-spec.md#read-the-spec).
That file gives the files to read, the path bases, the decision entries, the section IDs, the
vectors, the reference examples and the links to the spec. It applies to each contributor.
