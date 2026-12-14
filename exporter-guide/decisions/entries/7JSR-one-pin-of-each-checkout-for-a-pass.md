# 7JSR — One pin of each checkout for a pass

**Status:** superseded by [7MDK](../../../decisions/entries/7MDK-exporters-read-and-install-from-github.md), 2026-12-14 (commit to `main`; was accepted, 2026-12-08 (user: rulings of the first test run, confirmed in the `skellyspecs` session on 2026-12-08)).

## Decision

The rule is in [Run the skellytracker tools](../../sidecars/README.md#run-the-skellytracker-tools).

1. At the start of phase 2, the exporter records one skellytracker commit and one `skellyspecs`
   commit, in its progress file and in a decision entry.
2. The `skellyspecs` commit is the `commit` of `[skellyspecs_pin]` in the `kit.toml` of the
   skellytracker checkout. When the `skellyspecs` checkout is at another commit, no file of
   `model-sidecars/` may differ between the two commits. The intake says so. Else the exporter
   stops and asks the user.
3. The exporter then runs `uv sync --reinstall-package skellytracker`.
4. Before each parity run, each run of its writer code and each `batch` run, the two checkouts are
   at the recorded commits, with no uncommitted file. Else the exporter stops and asks the user.
5. Each record of the pass gives these two commits.

## Reason

- During one pass, the skellytracker checkout moved twice (d6da1085, 133b220a, 68c30652), and for
  some minutes it had uncommitted package edits. The writer, input B, the score-map fit and parity
  ran on a build of d6da1085. The `batch` command ran in the live checkout. One bundle then cited
  two package states, and a `batch` run could meet uncommitted code.
- The contributor cited `skellyspecs` 0901233b. skellytracker pinned 99f50cb9, one commit behind.
  The commit between changed only `tracker-pipelines/`. No page said which commit to cite.
- The guide had the open item "The pin of the spec text": no rule said how an exporter pins a
  `skellyspecs` commit. This entry closes it.

## Evidence

- OpenMMLab-Exporter, rebuild pass of 2026-12-08: the agent compared the 368 installed `.py` files
  with `git show d6da1085:<path>` (all equal), cited d6da1085 for the host runs, and ran the batch
  check again on a clean 68c30652.

## Alternatives rejected

- **A worktree of skellytracker at the pinned commit.** The exporter then writes in the
  skellytracker repository.
- **Cite the commit of the checkout as it is** (the rule before). It can change during a pass.
