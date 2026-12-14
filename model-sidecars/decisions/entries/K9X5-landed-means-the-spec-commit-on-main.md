# K9X5 — `landed` means the spec commit on `main` of skellyspecs

**Status:** superseded by [S0TT](../../../decisions/entries/S0TT-spec-changes-and-models-come-as-issues-and-prs.md), 2026-12-14 (commit to `main`; was accepted, 2026-12-02 (user)).

## Decision

1. The response state `landed` means that the spec commit is on the branch `main` of `skellyspecs`.
   [States](../../model-addition-workflow/hand-over.md#states) states the rule.
2. The response gives the subject of that commit.
3. The pin and the package commit of skellytracker follow. They do not change the state. The
   response can name the subject of that second commit when it exists.

## Reason

The spec text, the vectors and the records are in this repository. A landing has two commits, and
the spec commit is the first
([ADR-71ZK](../../../decisions/entries/71ZK-step-split-between-skellyspecs-and-skellytracker.md)
item 5). The old text named the working branch of skellytracker, which holds no spec text now. A
contributor needs the spec commit to make a sidecar again. The state must not wait for the package
work of a different repository.

## Alternatives rejected

- `landed` only after the pin of skellytracker moves. Refused: the state of a spec change would
  then depend on the work of a different repository.
