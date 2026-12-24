# SF95 — Frames with no detection, and the board detection mode

**Status:** proposed, 2026-12-24 (the user decided items 1 to 5; the text waits for gate 1).

## Decision

1. In `OVERLAY_2D`, the points of a tracker stage that did not run on a frame have `x`, `y` and
   `visibility` null on that frame, in each kind of run. A stage that ran and did not detect a point
   writes `visibility` 0, as before (SFF-909).
2. The format gets no new column and no flag for this difference.
3. A frame on which a writer looked for a board, and did not yet know which board is in view, is a
   frame on which the tracker stage of the board did not run (SFF-909).
4. The `effective_settings` of the processing stage `observations` can hold `board_detection`. The
   spec gives only its member `mode`: `in_view` or `every_frame`. A writer can add other members, for
   example the times of its search rule. Settings with no `board_detection` mean `every_frame`
   (SFF-910).
5. A reader refuses no file and gives no warning because of these (SFF-911).
6. The change needs no new pre-release number. It is an internal draft change (SFF-710).

## Reason

- skellytracker gets a board tracker that detects a calibration board only while a board is in view
  (skellytracker ADR-C7BT). A posthoc run then has frames on which no board detection ran. Row rule 7
  has the form for such a frame only for a realtime run.
- A later run can then detect the board on the frames that an earlier run did not check. For that,
  the file must tell such a frame from a frame with no board.
- Item 4: the mode tells a reader why frames have no detection. The times of the search rule can
  change their form with the tracker, so they are not part of the format.

## Consequences

- Each file from before this change has no `board_detection`: each frame was checked.
- The row check of the conformance tests accepts the three null values today, in each kind of run. It
  does not change.
- freemocap writes the difference only after it pins the commit of gate 2.

## Alternatives rejected

- **`detector_ran` for the board.** It is a component of `BOXES_2D`, and a stage with no box leaves it
  null. The board would need a box channel that has no other use.
- **A new column for each row.** One fact for each frame and stage does not need a value in each row.
- **The times of the search rule as members of the spec.** See item 4 of the Reason.

## Open work

- Gate 1: the user reviews SFF-909, SFF-910, SFF-911 and SFT-782. Gate 2 then changes SFF-831, row
  rule 7 and the row `effective_settings`, writes the runnable test and its stage row, adds the line
  of the changelog and removes the draft form.
