# SD6Q — The partial name of an annotated file drops the suffix of the final name

**Status:** absorbed into
[`recording-files/SPEC.md#182-annotated-videos`](../../SPEC.md#182-annotated-videos),
2026-12-09 (commit to main; was accepted, 2026-12-09).

## Decision

1. The partial files of SFF-852 are `.<stem>.partial.mkv` and `.<stem>.partial.csv`. `<stem>` is
   the final file name without its suffix `.mkv` or `.csv`. For
   `<rec>.<camera_label>.annotated.mkv`, the partial file is
   `.<rec>.<camera_label>.annotated.partial.mkv`.
2. The rule does not change in other parts. This entry removes a second reading of "file name" in
   [ADR-4WBW](4WBW-annotated-videos-in-mjpeg-mkv.md) item 6.

## Reason

- The text "`.<file name>.partial.mkv`" also reads as `.<rec>.<camera_label>.annotated.mkv.partial.mkv`.
  Two writers can then use two names.
- The shorter name is the name that the freemocap writer already uses (user, 2026-12-09, after a
  question of the freemocap session).
- A reader ignores each name that starts with `.`, so readers do not change.
