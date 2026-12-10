# Z89M — The v1 camera-file rules get new IDs when they move to main

**Status:** accepted, 2026-12-10 (user; answer Q2 of the merge of the branch of the v1 rules).

## Decision

1. The branch of the v1 camera-file rules (head 782f577) moves to `main` by a merge.
2. Its draft requirements SFF-896 to SFF-903 are now SFF-899 to SFF-906: SFF-896 is SFF-899, and
   each next ID is 3 higher. Its draft tests SFT-774 to SFT-778 are now SFT-775 to SFT-779: each ID
   is 1 higher.
3. The IDs SFF-896, SFF-897 and SFF-898 and SFT-774 on `main` keep their meaning. They are the
   rules of the annotated videos
   ([ADR-4WBW](../../recording-files/decisions/entries/4WBW-annotated-videos-in-mjpeg-mkv.md),
   [ADR-1N59](../../recording-files/decisions/entries/1N59-player-opens-an-annotated-folder.md)).
4. The normative documents of `recording-files/` use the new IDs. The decided entries of the branch
   and their index rows keep the old IDs as written, for example
   [ADR-91PB](../../recording-files/decisions/entries/91PB-choices-for-the-v1-camera-file-rules.md),
   [ADR-3XYN](../../recording-files/decisions/entries/3XYN-v1-camera-file-rules-move-to-recording-files.md),
   [ADR-X7QP](../../recording-files/decisions/entries/X7QP-gate-1-approval-of-the-v1-camera-file-rules.md),
   [ADR-46NQ](46NQ-old-recordings-play-as-they-are-no-upgrade-converter.md) and
   [ADR-9SJA](9SJA-answer-q918-gate-1-wording-skellysync-reads-old-formats-lf-rule-place.md). In
   those entries, an old ID means the new ID of item 2.

## Reason

- `main` gave SFF-896 to SFF-898 and SFT-774 to the annotated videos after the branch was written.
  The branch reserved its draft IDs, but that rule was only on the branch.
- The IDs on `main` are published, and freemocap and skellycam use them. The IDs of the branch were
  not on `main`, so they can change. The rule "Do not reuse or renumber an ID" applies to `main`.
- skellycam pins fd41818 of the branch. It changes its citations of the branch IDs when it moves
  its pin to `main`.

## Alternatives rejected

- **Renumber the annotated-video rules.** Their IDs are on `main` and in use.
