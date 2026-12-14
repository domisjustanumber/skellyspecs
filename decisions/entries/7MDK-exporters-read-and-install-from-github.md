# 7MDK — An exporter reads the specs and installs skellytracker from GitHub

**Status:** accepted, 2026-12-14 (user: "The exporter should not be referencing local checkouts, the
instructions should be linking to GH repos"). It stays accepted: the exporter guide and the model
addition workflow are not absorb documents.

## Decision

1. **No local copy.** The instructions for an exporter name no local folder of `skellyspecs`, of
   skellytracker or of the kit. An exporter repository can be in any folder.
2. **Read on GitHub.** An exporter reads the guide, the spec, the workflow, the templates and the skills
   in `domisjustanumber/skellyspecs`, at one commit.
   [Where to read the spec](../../exporter-guide/sidecars/where-to-read.md#where-to-read-the-spec)
   gives the commits and the addresses. A page here links to another page with a relative link,
   which resolves on GitHub. A text that an exporter copies gives the address of the repository.
3. **Install from GitHub.** Until the 2.0.0 pre-release, the dependency on skellytracker is a uv git
   source of `domisjustanumber/skellytracker` with a full commit SHA in `rev`, never a branch.
4. **One pin for a pass.** At the start of phase 2, the exporter records one skellytracker commit and one
   `skellyspecs` commit, in its progress file and in a decision entry. The `skellyspecs` commit is the
   `commit` of `[skellyspecs_pin]` in `kit.toml` of skellytracker at that commit. The exporter can read
   another `skellyspecs` commit only when no file of `model-sidecars/` differs between the two. Each
   record of the pass gives the two commits.
   [Run the skellytracker tools](../../exporter-guide/sidecars/README.md#run-the-skellytracker-tools)
   gives the steps.
5. **The hash tool.** `tools/sidecar_refs.py` runs from its GitHub address at the `skellyspecs` commit.
6. **The exception.** The hand-over commands `list`, `fill`, `pack` and `batch` still need a local folder
   of the two repositories. The text names the folders `<skellyspecs>` and `<skellytracker>`, with no
   fixed location, and the exporter asks the user before the first such command. An intake with GitHub
   issues and PRs will replace these commands. Its plan needs its own decision.

This entry supersedes
[ADR-7JSR](../../exporter-guide/decisions/entries/7JSR-one-pin-of-each-checkout-for-a-pass.md): item 4
restates the rules that stay. It also replaces these parts, and each other rule of their entries stays:

- item 9 of [ADR-71ZK](71ZK-step-split-between-skellyspecs-and-skellytracker.md), the places of the two
  checkouts. The branches of that item stay: an exporter takes its commits from them;
- the reinstall of skellytracker in item 1 of
  [ADR-8EAB](../../exporter-guide/decisions/entries/8EAB-corrections-of-the-guide-from-a-review.md);
- the header field "skellyspecs folder that you read" in item 2 of
  [ADR-TS5F](TS5F-two-commit-fields-skellyspecs-and-skellytracker.md). The two templates have only the
  two commits.

## Reason

- The pages gave the folders `../freemocap/skellyspecs` and `../freemocap/skellytracker`. The two
  repositories moved to another folder, so step 2 of phase 1 stopped each new exporter.
- A commit on GitHub cannot change. A checkout moved during the first test run, and one bundle then cited
  two package states ([ADR-7JSR](../../exporter-guide/decisions/entries/7JSR-one-pin-of-each-checkout-for-a-pass.md)).
- Another person can follow the instructions with no folder of the maintainer.

## Evidence

Trials of 2026-12-14 on Windows, with uv:

- A project with the git source at skellytracker `a305e0808642ba3aa1757dc7d8578f153e087af3`: `uv lock`
  found 33 packages, `uv sync` installed them, and `import skellytracker` and the import of
  `model_batch_convert` passed. The installed package has `skellytracker/AGENTS.md`. `uv.lock` gives the
  full commit.
- `uv run --no-project --with pyyaml==6.0.3 <raw address>/tools/sidecar_refs.py --check` passed on the reference example
  `rtmw-wholebody133`, at `skellyspecs` 3e7b6cc.
- `batch` refuses an environment that is not the `.venv` of a skellytracker folder. `intakes/` is in the
  `.gitignore` of skellytracker. So item 6 stays until a new intake exists.

## Consequences

- A commit of skellytracker or `skellyspecs` that is not pushed is of no use to an exporter.
- This change edits files of `model-sidecars/`. By item 4, an exporter reads the new text in a pass only
  after skellytracker moves its pin to a commit that has it.

## Alternatives rejected

- **Name the checkouts, and record their place one time in each exporter.** The user ruled against each
  reference to a local checkout.

## Open work

[open-work.md](../open-work.md)
