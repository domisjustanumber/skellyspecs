# Q230 — The hand side label follows the image

**Status:** absorbed into [`mediapipe_tasks.md#behaviour`](../../nodes/mediapipe_tasks.md#behaviour), 2026-12-02 (absorb at landing; PR: pending). It was accepted on 2026-12-02 (user).

## Decision

1. [Node: MediaPipe Tasks](../../nodes/mediapipe_tasks.md#behaviour) states what the side label of
   the variant `hand` means: the label follows the anatomy as the image shows it. On an image that
   is not mirrored, it is the side of the subject. On a mirrored image, it is the opposite side.
2. The text gives the two measured results of this entry.
3. The node does not change the label. This rule stays.

## Reason

The text of [ADR-A562](A562-hand-side-associate-hands-output.md) said that MediaPipe gives the
label for the hand of the subject in a mirrored image, and that the side was not verified for an
image that is not mirrored. The first sentence came from an open-work item, and no measurement was
behind it. The measurement of this entry shows the opposite.

## Evidence

Script: [`q230_hand_side_against_body.py`](../scripts/q230_hand_side_against_body.py). It compares
the `side` of each hand row with the nearer wrist of the body model of MediaPipe, on single
frames, in the running mode `image`, with no vote. The contributor of ADR-A562 ran it on
2026-12-02, one run for each form, in the environment of skellytracker at commit
`eb762419d2e99fa1b25403e622f5fefc69e57560`: Windows 11, CPU, Python 3.13.18, mediapipe 1.2.2,
opencv 5.1.0, numpy 2.5.5, the models `hand_landmarker.task` (float16, version 1) and
`pose_landmarker_heavy`. The node maps `Left` to 0 and `Right` to 1, with no swap. The commands:
`uv run --no-sync python -B <script>` and the same with `--flip`.

Frames: the 30 packaged test frames of skellytracker, and each 6th frame of the 3 cameras of the
public freemocap sample recording (222 frames each).

| Frames | Source | Same | Opposite | Unclear |
|---|---|---|---|---|
| Not mirrored | packaged | 49 | 0 | 0 |
| Not mirrored | Cam1 | 27 | 5 | 2 |
| Not mirrored | Cam2 | 49 | 4 | 2 |
| Not mirrored | Cam3 | 41 | 3 | 0 |
| Not mirrored | total | 166 | 12 | 4 |
| Mirrored left to right | packaged | 57 | 0 | 0 |
| Mirrored left to right | Cam1 | 28 | 4 | 3 |
| Mirrored left to right | Cam2 | 48 | 2 | 0 |
| Mirrored left to right | Cam3 | 42 | 2 | 0 |
| Mirrored left to right | total | 175 | 8 | 3 |

The body model names a wrist by the anatomy as the image shows it. The hand label agrees with it
in the two forms. Thus a mirrored image gives the opposite of the true side of the subject.

Limits: the reference is the body model of MediaPipe, not a person. One recording, one person.
The session of this repository did not run the script: it needs the skellytracker package.

## Open work

[open-work.md](../open-work.md)
