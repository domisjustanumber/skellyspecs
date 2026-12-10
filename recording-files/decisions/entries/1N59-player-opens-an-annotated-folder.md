# 1N59 — A player can open one folder of annotated videos; dot names are not device pairs

**Status:** absorbed into
[`recording-files/SPEC.md#4-the-take-folder-layout-and-names`](../../SPEC.md#4-the-take-folder-layout-and-names),
[`recording-files/SPEC.md#20-opening-a-folder`](../../SPEC.md#20-opening-a-folder),
[`recording-files/SPEC.md#23-the-reader-result`](../../SPEC.md#23-the-reader-result),
2026-12-10 (commit to main; was accepted, 2026-12-10).

## Decision

1. **Dot names.** A reader ignores each file of the media folder whose name starts with `.` when
   it looks for device pairs (SFF-864). No name of SFF-715 starts with `.`.
2. **A player opens one annotated folder.** A player that its host points at `annotated_videos/`
   or `annotated_videos/run-<N>/` MAY list that one folder (SFF-898). It finds the pairs by
   content, as in the media folder, and it ignores dot names (SFF-852). It does not use `cameras` of
   the manifest (SFF-897). This is an exception to SFF-721 for a player only. Other readers do not
   list such a folder.
3. **Tests.** SFT-761 has a new case: a copy of a camera pair with dot names is in no list of the
   result. The new SFT-774 (external: skellycam, stage 3) checks the player. It has no golden part.

## Reason

- skellycam asked for both changes (skellycam ADR-9FHG rule 6, local branch, not pushed). The user
  accepted both (user, 2026-12-10).
- freemocap writes annotated videos into these folders (ADR-4WBW), and the skellycam player must
  open them. The pairs are found by content, so the player needs no list in the manifest.
- The skellycam writer has a dot-named file in the media folder for a moment when it replaces a
  file. The reader result already leaves out dot names (SFF-885), but SFF-864 did not say so for
  device pairs.
- A permission for a player keeps SFF-721 for each other reader, so no other reader changes.

## Alternatives rejected

- **A duty for each reader to read annotated folders.** Only the player needs it. The reader
  result stays a result of the take folder.
